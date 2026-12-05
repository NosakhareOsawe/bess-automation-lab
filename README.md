# My BESS Learning & Automation Home Bench

This is a personal home laboratory repository I am building to sharpen my skills in Battery Energy Storage Systems (BESS), Industrial Protocols, and Systems Engineering.

The goal is to use real industrial hardware and spare components to learn how to write code, handle hardware data flows, and troubleshoot real-world communication problems.

## Repository Structure

- **docs/** - Engineering documentation, schematics, and infrastructure notes
    - [Bill of Materials](./BOM.md)
    - [Network Topology](./TOPOLOGY.md)
    - [Methodologies Log](./METHODOLOGIES.md)
    - [Hardware Design Pivot Note](./PIVOT_ESP32.md)
    - [Power Distribution Documentation](./docs/power-distribution.md)
    - [Power Enclosure Schematic (PDF)](./docs/power-enclosure-schematic.pdf)
    - [Power Enclosure Wiring Diagram](./docs/Power-enclosure-wiring.drawio)
    - [Power Enclosure Photo](./docs/Power-Distribution-Photo.jpeg)
- **src/** - Python scripts and firmware
- **data/** - CSV logs from charging and grid tests

---

## Lab Hardware

### Power Enclosure (CAMWAY IP67, 300x200x160mm)

| Component | Details |
|-----------|---------|
| MCB | ABB S201-B6, 6A, 1P, B-curve |
| Energy Meter | Eastron SDM120M, single phase, RS485 Modbus RTU |
| DIN Rail PSU | Mean Well MDR-60-24, 230V AC to 24V DC, 2.5A |
| Managed Switch | Moxa EDS-G509-T, 9-port, 24V DC powered |
| Terminal Blocks | Live = odd numbers (L1, L3, L5), Neutral = even (N2, N4, N6) |

### Equipment

- Waveshare Industrial ESP32-S3-RS485-CAN (optocoupler isolated)
- ZKETECH EBC-A20 battery cycler
- Robustel R3000-3P router, LAN: 192.168.1.1, hosts USB-to-RS485 adapter for SDM120
- Raspberry Pi 5 at 192.168.1.10
- Minisforum MS-01 server
- MacBook Pro at 192.168.1.50

### Network Layout

| Tier | Device | IP |
|------|--------|----|
| Home | Tele2 Sagemcom router | 192.168.0.1 |
| Isolation | Jensen Scadanevia AL-593000 | 192.168.38.1 |
| Lab | Robustel R3000-3P | 192.168.1.1 |

---

## Progress

- [x] Power enclosure wired, photographed, and fully documented with IEC schematic
- [x] Resolved ground loop issue by switching to optocoupler-isolated ESP32-S3 module
- [x] Python data logging script for EBC-A20 via pyserial, clean CSV output
- [x] Live voltage plotting with matplotlib

## Next Steps

- [ ] Poll SDM120 via Robustel USB-to-RS485, read live V, A, W over Modbus RTU
- [ ] Prometheus exporter and Grafana dashboard for power metrics
- [ ] Static IP configuration on ubuntu-lab-01 via netplan
- [ ] MS-01 power profiling under Proxmox VM workloads
