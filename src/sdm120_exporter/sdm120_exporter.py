import struct
import time
from prometheus_client import Gauge, start_http_server
from pymodbus.client import ModbusSerialClient

PORT = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5ACC025720-if00"

VOLTAGE = Gauge("lab_ac_voltage_volts", "SDM120 line-to-neutral voltage in Volts")
CURRENT = Gauge("lab_ac_current_amps", "SDM120 total lab current in Amps")
POWER = Gauge("lab_ac_power_watts", "SDM120 active power in Watts")
PF = Gauge("lab_ac_power_factor", "SDM120 power factor")
ENERGY = Gauge("lab_ac_energy_kwh_total", "SDM120 cumulative active energy in kWh")

client = ModbusSerialClient(
    port=PORT,
    baudrate=9600,
    bytesize=8,
    parity="N",
    stopbits=1,
    timeout=2,
)

def read_float(addr):
    res = client.read_input_registers(address=addr, count=2, device_id=1)
    if res.isError():
        return None
    packed = struct.unpack(">f", struct.pack(">HH", res.registers[0], res.registers[1]))[0]
    return round(packed, 3)

if __name__ == "__main__":
    start_http_server(9101)
    print("SDM120 Prometheus exporter listening on :9101", flush=True)
    while True:
        if client.connect():
            v = read_float(0x0000)
            a = read_float(0x0006)
            w = read_float(0x000C)
            pf = read_float(0x001E)
            kwh = read_float(0x0046)
            if v is not None: VOLTAGE.set(v)
            if a is not None: CURRENT.set(a)
            if w is not None: POWER.set(w)
            if pf is not None: PF.set(pf)
            if kwh is not None: ENERGY.set(kwh)
        time.sleep(5)
