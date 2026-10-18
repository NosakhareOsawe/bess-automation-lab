# ==============================================================================
# BESS ADVANCED MULTI-NODE DATA FUSION — v2.2
# Nosakhare Osawe — Ytterby Lab, October 2026
#
# Changes from v2.0:
#   - Auto-stop: detects EBC-A20 status 0x00 (standby) after active test
#     and exits cleanly, printing a summary and closing the CSV.
#   - Cycle type logged in CSV filename and metadata header block.
#   - Temperature thread: replaced blocking readline() with non-blocking
#     in_waiting + manual buffer splitting. Fixes None temperature readings.
#   - Status decoded to human-readable string in every CSV row.
#
# Changes from v2.1:
#   - SoC calculation fixed: uses EBC hardware capacity counter, not Coulomb
#     counting from Python start. Captures initial_capacity_mah at first active
#     packet so mid-run Python restarts give correct SoC.
#   - Added Avg_Temp_C column (average of T1 and T2).
#   - Auto-start charge command when TEST_TYPE == "CHARGE".
#   - Fixed START_CHARGE_CMD and STATUS_CC_CHARGE from live byte capture.
# ==============================================================================
import time
import csv
import serial
import serial.tools.list_ports
import threading
from datetime import datetime

# ==============================================================================
# USER-CONFIGURABLE PARAMETERS — update before each test
# ==============================================================================
TEST_TYPE           = "CHARGE"   # "DISCHARGE" or "CHARGE"
PRESET_AMBIENT_TEMP = 23.7          # Current room temperature in °C
NOMINAL_CAPACITY_AH = 5.00          # 2S2P Samsung INR18650-25R nominal capacity

EBC_PORT_PATH        = "/dev/cu.usbserial-14320"
TEMP_SENSORS_PORT    = "/dev/cu.usbserial-143140"

STATUS_STANDBY    = 0x00
STATUS_CC_CHARGE  = 0x0c
STATUS_CV_CHARGE  = 0x02
STATUS_DISCHARGE  = 0x0a
STATUS_FIRMWARE   = 0x64

STATUS_LABELS = {
    STATUS_STANDBY:   "Standby",
    STATUS_CC_CHARGE: "CC_Charge",
    STATUS_CV_CHARGE: "CV_Charge",
    STATUS_DISCHARGE: "CC_Discharge",
    STATUS_FIRMWARE:  "Firmware_Broadcast",
}

CONNECT_CMD         = bytes([0xfa, 0x05, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x05, 0xf8])
STOP_CMD            = bytes([0xfa, 0x02, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x02, 0xf8])
START_DISCHARGE_CMD = bytes([0xfa, 0x01, 0x00, 0xc8, 0x02, 0x14, 0x00, 0x00, 0xdf, 0xf8])
START_CHARGE_CMD    = bytes([0xfa, 0x21, 0x00, 0x32, 0x03, 0x78, 0x00, 0x01, 0x69, 0xf8])

latest_t1 = None
latest_t2 = None
temp_lock = threading.Lock()

def temperature_thread(ser):
    global latest_t1, latest_t2
    buffer = ""
    while True:
        try:
            if ser.in_waiting > 0:
                chunk = ser.read(ser.in_waiting).decode('utf-8', errors='ignore')
                buffer += chunk
                lines = buffer.split('\n')
                buffer = lines[-1]
                for line in lines[:-1]:
                    line = line.strip()
                    if "T1:" in line and "T2:" in line:
                        parts = {}
                        for item in line.split(","):
                            if ":" in item:
                                k, v = item.split(":", 1)
                                parts[k.strip()] = v.strip()
                        try:
                            t1_raw = parts.get("T1")
                            t2_raw = parts.get("T2")
                            t1 = float(t1_raw) if t1_raw not in [None, "N/A"] else None
                            t2 = float(t2_raw) if t2_raw not in [None, "N/A"] else None
                            with temp_lock:
                                latest_t1 = t1
                                latest_t2 = t2
                        except (ValueError, AttributeError):
                            pass
        except Exception:
            pass
        time.sleep(0.05)


def extract_ebc_packet(buffer):
    while len(buffer) >= 19:
        start = buffer.find(0xfa)
        if start == -1:
            return None, bytearray()
        if start > 0:
            buffer = buffer[start:]
        if len(buffer) < 19:
            break
        if buffer[18] == 0xf8:
            packet = bytes(buffer[:19])
            buffer = buffer[19:]
            return packet, buffer
        else:
            buffer = buffer[1:]
    return None, buffer


def decode_ebc_packet(raw):
    if len(raw) < 19 or raw[0] != 0xfa or raw[18] != 0xf8:
        return None
    status   = raw[1]
    current  = ((raw[2] << 8) | raw[3]) * 10 / 1000.0
    voltage  = ((raw[4] << 8) | raw[5]) / 1000.0
    capacity = (raw[6] << 8) | raw[7]
    raw_hex  = raw.hex()
    return status, voltage, current, capacity, raw_hex


def main():
    global latest_t1, latest_t2

    print(f"[+] BESS Fusion v2.2 — {TEST_TYPE} test", flush=True)
    print(f"[+] Ambient: {PRESET_AMBIENT_TEMP}°C  |  Nominal: {NOMINAL_CAPACITY_AH}Ah", flush=True)

    try:
        ebc_serial = serial.Serial(
            port=EBC_PORT_PATH, baudrate=9600,
            bytesize=serial.EIGHTBITS, parity=serial.PARITY_ODD,
            stopbits=serial.STOPBITS_ONE, timeout=2
        )
        print(f"[+] EBC-A20 connected: {EBC_PORT_PATH}", flush=True)
    except Exception as e:
        print(f"[-] EBC-A20 port failed: {e}", flush=True)
        return

    try:
        temp_serial = serial.Serial(
            port=TEMP_SENSORS_PORT, baudrate=115200,
            bytesize=serial.EIGHTBITS, parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE, timeout=1
        )
        print(f"[+] ESP32 temperature connected: {TEMP_SENSORS_PORT}", flush=True)
        t = threading.Thread(target=temperature_thread, args=(temp_serial,), daemon=True)
        t.start()
    except Exception as e:
        print(f"[!] ESP32 not available ({e}) — temperature will log as None", flush=True)
        temp_serial = None

    print("[+] Sending connect command to EBC-A20...", flush=True)
    ebc_serial.write(CONNECT_CMD)
    time.sleep(0.5)

    if TEST_TYPE == "CHARGE":
        print("[+] Sending CC Charge 0.5A / 8.4V upper voltage...", flush=True)
        ebc_serial.write(START_CHARGE_CMD)
        time.sleep(0.5)

    ts = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"data/bess_{TEST_TYPE.lower()}_{ts}.csv"

    ACTIVE_STATUS = STATUS_DISCHARGE if TEST_TYPE == "DISCHARGE" else STATUS_CC_CHARGE

    cumulative_ah        = 0.0
    last_ts              = datetime.now()
    test_started         = False
    consecutive_standby  = 0
    initial_capacity_mah = None

    ebc_buffer = bytearray()

    with open(filename, mode="w", newline="") as csv_file:
        csv_file.write(f"# BESS Lab — {TEST_TYPE} cycle\n")
        csv_file.write(f"# Start time  : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        csv_file.write(f"# Test type   : {TEST_TYPE}\n")
        csv_file.write(f"# Nominal Ah  : {NOMINAL_CAPACITY_AH}\n")
        csv_file.write(f"# Ambient °C  : {PRESET_AMBIENT_TEMP}\n")
        csv_file.write(f"# EBC port    : {EBC_PORT_PATH}\n")
        csv_file.write(f"# Temp port   : {TEMP_SENSORS_PORT}\n")
        csv_file.write("#\n")

        headers = [
            "Timestamp", "Test_Type", "Status_Label", "Status_Byte",
            "Voltage_V", "Current_A", "Power_W", "Capacity_mAh",
            "Cell1_Temp_C", "Cell2_Temp_C", "Avg_Temp_C",
            "ΔT1_Ambient", "ΔT2_Ambient", "ΔT1_T2",
            "Cumulative_Ah", "SoC_Pct", "Raw_Hex"
        ]
        writer = csv.DictWriter(csv_file, fieldnames=headers)
        writer.writeheader()

        print(f"[+] Logging to: {filename}", flush=True)
        print("=" * 72, flush=True)
        print(f" {'BESS':^68}", flush=True)
        print(f" {TEST_TYPE + ' TEST ACTIVE':^68}", flush=True)
        print("=" * 72, flush=True)

        try:
            while True:
                if ebc_serial.in_waiting > 0:
                    ebc_buffer.extend(ebc_serial.read(ebc_serial.in_waiting))

                packet, ebc_buffer = extract_ebc_packet(ebc_buffer)
                if packet is None:
                    time.sleep(0.05)
                    continue

                decoded = decode_ebc_packet(packet)
                if decoded is None:
                    continue

                status, voltage, current, capacity_mah, raw_hex = decoded

                if status == STATUS_FIRMWARE:
                    continue

                status_label = STATUS_LABELS.get(status, f"Unknown_0x{status:02x}")
                now          = datetime.now()
                timestamp    = now.strftime("%Y-%m-%d %H:%M:%S")

                if status == ACTIVE_STATUS and not test_started:
                    test_started         = True
                    last_ts              = now
                    initial_capacity_mah = capacity_mah
                    print(f"[+] {TEST_TYPE} test detected active — logging started.", flush=True)
                    print(f"[+] SoC anchor: initial_capacity_mah = {initial_capacity_mah} mAh", flush=True)

                if test_started and status == STATUS_STANDBY:
                    consecutive_standby += 1
                    if consecutive_standby >= 3:
                        print(f"\n[+] {TEST_TYPE} COMPLETE — EBC status returned to Standby.", flush=True)
                        print(f"[+] Final capacity: {capacity_mah} mAh", flush=True)
                        print(f"[+] Final voltage : {voltage:.3f} V", flush=True)
                        print(f"[+] Cumulative Ah : {cumulative_ah:.4f} Ah", flush=True)
                        csv_file.write(f"# END TIME: {timestamp}\n")
                        csv_file.write(f"# FINAL CAPACITY mAh: {capacity_mah}\n")
                        csv_file.write(f"# FINAL VOLTAGE V: {voltage:.3f}\n")
                        csv_file.write(f"# CUMULATIVE Ah: {cumulative_ah:.4f}\n")
                        break
                else:
                    consecutive_standby = 0

                dt = (now - last_ts).total_seconds()
                last_ts = now
                if test_started and current > 0.0:
                    cumulative_ah += current * dt / 3600.0

                if initial_capacity_mah is not None:
                    ah_extracted = (capacity_mah - initial_capacity_mah) / 1000.0
                    if TEST_TYPE == "DISCHARGE":
                        soc = max(0.0, (1.0 - ah_extracted / NOMINAL_CAPACITY_AH) * 100.0)
                    else:
                        soc = min(100.0, (ah_extracted / NOMINAL_CAPACITY_AH) * 100.0)
                else:
                    soc = 100.0 if TEST_TYPE == "DISCHARGE" else 0.0

                with temp_lock:
                    t1 = latest_t1
                    t2 = latest_t2

                power    = voltage * current
                dt1_amb  = round(t1 - PRESET_AMBIENT_TEMP, 2) if t1 is not None else None
                dt2_amb  = round(t2 - PRESET_AMBIENT_TEMP, 2) if t2 is not None else None
                dt1_t2   = round(t1 - t2, 2) if (t1 is not None and t2 is not None) else None
                avg_temp = round((t1 + t2) / 2, 2) if (t1 is not None and t2 is not None) else None

                temp_str = f"T1:{t1:.1f}°C T2:{t2:.1f}°C" if t1 is not None else "T1:None T2:None"
                delta_str = f"ΔT1:{dt1_amb} ΔT2:{dt2_amb} ΔT1-T2:{dt1_t2}" if dt1_amb is not None else ""
                print(
                    f"[{timestamp}] {status_label:<12} | "
                    f"V:{voltage:.3f}V | I:{current:.3f}A | P:{power:.2f}W | "
                    f"Cap:{capacity_mah}mAh | {temp_str} | {delta_str} | "
                    f"Ah:{cumulative_ah:.4f} | SoC:{int(round(soc, 0))}%",
                    flush=True
                )

                writer.writerow({
                    "Timestamp":        timestamp,
                    "Test_Type":        TEST_TYPE,
                    "Status_Label":     status_label,
                    "Status_Byte":      f"0x{status:02x}",
                    "Voltage_V":        round(voltage, 3),
                    "Current_A":        round(current, 3),
                    "Power_W":          round(power, 2),
                    "Capacity_mAh":     capacity_mah,
                    "Cell1_Temp_C":     round(t1, 2) if t1 is not None else "",
                    "Cell2_Temp_C":     round(t2, 2) if t2 is not None else "",
                    "Avg_Temp_C":       avg_temp if avg_temp is not None else "",
                    "ΔT1_Ambient":      dt1_amb if dt1_amb is not None else "",
                    "ΔT2_Ambient":      dt2_amb if dt2_amb is not None else "",
                    "ΔT1_T2":           dt1_t2 if dt1_t2 is not None else "",
                    "Cumulative_Ah":    round(cumulative_ah, 5),
                    "SoC_Pct":          int(round(soc, 0)),
                    "Raw_Hex":          raw_hex,
                })
                csv_file.flush()

        except KeyboardInterrupt:
            print(f"\n[+] Interrupted by user. Closing {filename}.", flush=True)
        finally:
            ebc_serial.close()
            if temp_serial:
                temp_serial.close()
            print("[+] Ports closed.", flush=True)
            print(f"[+] Data saved to: {filename}", flush=True)


if __name__ == "__main__":
    main()