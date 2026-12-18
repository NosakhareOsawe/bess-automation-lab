# Lab Power Distribution & Metering

## Overview

The lab power system is built around a single SDM120 energy meter that monitors
total AC power consumption for all operational equipment. The design mirrors the
PDU-level metering used in real data centre racks — one measurement point covering
all downstream loads, with the ability to isolate individual loads for targeted
experiments.

---

## Enclosure Photo

![Power enclosure — front view](docs/Power-Distribution-Photo.jpeg
)

*CAMWAY IP67 enclosure (300×200×160mm, ABS/transparent lid): Moxa EDS-G509-T (left), terminal blocks, Mean Well MDR-60-24, SDM120 meter, ABB S201-B6 MCB (right)*

---

## Enclosure

**Housing:** CAMWAY IP67, 300×200×160mm, ABS plastic with transparent lid, DIN rail mounted internally

## Enclosure Contents (left to right as installed)

| Component              | Description                                      |
|------------------------|--------------------------------------------------|
| Moxa EDS-G509-T        | 9-port managed Ethernet switch, 24V DC powered   |
| Terminal block rail    | AC distribution and 24V DC distribution          |
| Mean Well MDR-60-24    | DIN rail PSU, 230V AC in → 24V DC 2.5A out (60W), feeds Moxa and one spare output |
| MCB (Breaker)          | ABB S201-B6, 6A, B-curve, single pole            |
| SDM120 Meter           | Single-phase energy meter, RS485 Modbus RTU      |
| USB-to-RS485 adapter   | Green terminal connector to SDM120 RS485 port; USB to Robustel |

---

## Terminal Block Labelling Convention

Terminal blocks are labelled to distinguish live from neutral conductors:

| Label type    | Numbering  | Conductor |
|---------------|------------|-----------|
| Live (L)      | Odd numbers  (1, 3, 5, 7…) | Brown / red |
| Neutral (N)   | Even numbers (2, 4, 6, 8…) | Blue        |

This convention follows standard IEC practice for panel wiring — each circuit
occupies a pair of adjacent terminals (e.g. T1 = live, T2 = neutral for circuit 1;
T3 = live, T4 = neutral for circuit 2). Makes it immediately clear at a glance
which terminals are live without having to trace wire colours.

---

## Revision History

### Previous Wiring (Before November 2026)

```
230V AC Mains Input
        │
    [Breaker]
        │
 [AC/DC Converter]       ← converter came directly after the breaker
   230V in → 24V DC
        │
  [Terminal Blocks]      ← only 24V DC distributed from here
        │
  [Equipment on 24V DC]
```

The AC/DC converter was the first load after the breaker. All downstream
distribution was 24V DC via terminal blocks. No AC power metering was in place.
Equipment with their own AC PSUs (MS-01, MacBook, etc.) were not on this circuit.

---

### Current Wiring (November 2026 onwards)

```
Mains L ──→ [MCB ABB S201-B6 6A] ──→ [SDM120 L-in / L-out] ──→ Terminal Blocks (L odd: L1, L3, L5…)
Mains N ──────────────────────────→ [SDM120 N-in / N-out] ──→ Terminal Blocks (N even: N2, N4, N6…)
        │
   ┌────┴────────────────────────────────────────┐
   │                                             │
[AC/DC Converter]                      [7-way Extension Box]
230V in → 24V DC out                            │
   │                         ┌──────────────────┼──────────────────┐
[24V DC Rail]             [Pi 5]           [Robustel R4000]   [EBC-A20]
   │                      [MacBook]           [MS-01]         [+ spares]
[Moxa Switch]
(1 of 2× DC outputs)
```

**What changed:**
- SDM120 meter inserted between breaker and terminal blocks — now measures all downstream loads
- Terminal blocks promoted to AC distribution point (230V), not just 24V DC
- 7-way extension box added as metered AC outlet for equipment with built-in PSUs
- Moxa switch remains on 24V DC from the converter, but that converter is now also downstream of the meter — so Moxa is included in total lab power readings

**Net result:** One meter reads the entire lab — Moxa (via DC converter) and all
extension box equipment (Pi, MacBook, Robustel, MS-01, EBC-A20) in a single figure.

---

## SDM120 Modbus Connection

The SDM120 RS485 port is connected to a **USB-to-RS485 adapter**, which is plugged
into the **Robustel R4000 router**. This means:

- Modbus RTU polling of the SDM120 runs **from the Robustel**, not from a PC or Pi directly
- The Robustel can forward meter data over the network (MQTT, HTTP, or serial tunnel depending on configuration)
- Any device on the LAN can reach the meter data via the Robustel — Pi, MS-01, or MacBook

```
POWER PATH (230V AC flows through SDM120):
  [Breaker] → [SDM120 L-in / L-out] → [Terminal Blocks] → loads
                     ↑
              current measured here (in-line on live conductor)

DATA PATH (RS485 Modbus RTU — separate from power):
  [SDM120 RS485 terminals]
          │
   [USB-to-RS485 adapter]
          │
   [Robustel R4000 USB port]  ← Modbus RTU master lives here
          │
      [LAN / Wi-Fi]
          │
    [Pi / MS-01 / MacBook]    ← poll meter data over network
```

---

## What the SDM120 Measures

| Metric       | Description                                      |
|--------------|--------------------------------------------------|
| Voltage (V)  | AC line voltage at the lab supply point          |
| Current (A)  | Total current drawn by all connected equipment   |
| Power (W)    | Real (active) power — actual energy consumed     |
| Power Factor | Efficiency of power use across all loads         |
| Energy (kWh) | Cumulative energy — useful for cost tracking     |

---

## Equipment on the Metered Circuit

| Equipment         | Connection Path                     | Nominal Load          |
|-------------------|-------------------------------------|-----------------------|
| Minisforum MS-01  | Extension box (230V AC)             | ~65W idle, ~135W load |
| Raspberry Pi 5    | Extension box (230V AC)             | ~5–10W                |
| MacBook           | Extension box (230V AC)             | ~30–90W               |
| Robustel R4000    | Extension box (230V AC)             | ~12W                  |
| EBC-A20 Cycler    | Extension box (230V AC)             | ~15–20W               |
| Moxa EDS-G509-T   | Mean Well MDR-60-24 → 24V DC rail   | ~8W                   |

**Total estimated load:** ~135–335W depending on MS-01 workload

> **Network note:** The Robustel R3000-3P is the lab's WAN gateway. Network topology (three tiers):
> - **Tier 1 — Home:** Tele2 Sagemcom router at `192.168.0.1` (home network, 192.168.0.x subnet)
> - **Tier 2 — Isolation:** Jensen Scadanevia AL-593000 router at `192.168.38.1` — WAN on Tele2 LAN, LAN feeds Robustel WAN port (192.168.38.x subnet)
> - **Tier 3 — Lab:** Robustel R3000-3P — WAN: `192.168.38.100` (DHCP from Jensen), LAN: `192.168.1.1` → Moxa EDS-G509-T → all lab equipment (192.168.1.x subnet)
>
> The Jensen router provides double-NAT isolation: lab devices cannot be reached directly from the home network. The Robustel must remain powered for lab internet access and for SDM120 Modbus data to be reachable over the network.

> Note: load figures above are estimates. Actual measured values to be recorded
> once SDM120 Modbus polling is operational.

---

## Isolation Strategy for Server-Only Experiments

The SDM120 is designed to measure whole-lab power by default.
For experiments that require MS-01-only power readings (e.g. measuring GPU or
NVMe power draw under load), isolate as follows:

1. Move all non-server equipment (Pi, MacBook, Robustel, EBC-A20) to a separate
   mains outlet **not** on the SDM120 circuit
2. Leave MS-01 as the only load on the metered extension box
3. SDM120 now reads MS-01 power consumption exclusively

This allows load characterisation experiments:
- Idle vs full CPU load
- NVMe sequential write power draw
- Proxmox VM spin-up transient current

---

## Why This Architecture

| Design Choice                        | Reason                                                                 |
|--------------------------------------|------------------------------------------------------------------------|
| SDM120 at top of circuit             | Single measurement point covers all downstream loads — same approach as rack PDU metering in production DCs |
| Terminal blocks as AC distribution   | Clean separation between metered input and distributed outputs; easy to reconfigure loads |
| Odd/even terminal labelling          | Live and neutral instantly identifiable without tracing wire colours — IEC standard practice |
| AC/DC converter downstream of meter  | Moxa switch power draw included in total — nothing hidden from the meter |
| Extension box for AC equipment       | Standard AC power for equipment that ships with its own PSU            |
| SDM120 RS485 → Robustel USB          | Leverages existing always-on router as Modbus master; meter data available to any LAN device |

---

## SDM120 Modbus RTU Parameters

| Parameter    | Value         |
|--------------|---------------|
| Baud rate    | 9600          |
| Data bits    | 8             |
| Parity       | None          |
| Stop bits    | 1             |
| Slave ID     | 1 (default)   |

Key registers (input registers, function code 04, 32-bit IEEE 754 float):

| Register (hex) | Measurement         | Unit |
|----------------|---------------------|------|
| 0x0000         | Voltage             | V    |
| 0x0006         | Current             | A    |
| 0x000C         | Active Power        | W    |
| 0x001E         | Power Factor        | —    |
| 0x0046         | Total Active Energy | kWh  |

---

## Future Work

- [ ] Configure Robustel serial port for Modbus RTU pass-through or MQTT publish
- [ ] Python script: poll SDM120 via Robustel → print live V, A, W readings
- [ ] Prometheus exporter: SDM120 metrics → Grafana dashboard
- [ ] Alert: total lab power exceeds 300W threshold
- [ ] Record actual measured idle and load values for each equipment row above
- [ ] Experiment: MS-01 isolated load profiling under Proxmox VM workloads
- [ ] Log energy (kWh) over 30 days for monthly cost estimate
