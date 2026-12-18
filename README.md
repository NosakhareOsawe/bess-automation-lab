# My BESS Learning & Automation Home Bench

This is a personal home laboratory repository I am building to sharpen my skills in Battery Energy Storage Systems (BESS), Industrial Protocols, and Systems Engineering.

The goal is to use real industrial hardware and spare components to learn how to write code, handle hardware data flows, and troubleshoot real-world communication problems.

## Repository Structure

- **docs/** - Engineering documentation, schematics, and infrastructure notes
  - [Bill of Materials](./BOM.md)
  - [Network Topology](./TOPOLOGY.md)
  - [Methodologies Log](./METHODOLOGIES.md)
  - [Power Distribution Documentation](./docs/power-distribution.md)
  - [Power Enclosure Schematic (PDF)](./docs/power-enclosure-schematic.pdf)
  - [Power Enclosure Wiring Diagram](./docs/power-enclosure-wiring.drawio)
  - [Power Enclosure Photo](./docs/Power-Distribution-Photo.jpeg)
  - [Lab Desk Front View](./docs/Lab_desk_front_view.jpeg)
  - [Lab Desk Aerial View](./docs/Lab_desk_aerial_view.png)
  - [Grafana Dashboard Screenshot](./docs/Grafana_Dashboard.png)
  - [Out-of-Band Management (Intel AMT & KVM)](./docs/intel-amt-kvm.md)
- **src/** - Python scripts, Modbus exporters, and firmware
- **infra/** - Systemd unit files, Prometheus scrape configs, and Grafana dashboard JSON
- **data/** - CSV logs from charging and grid tests

---

## Lab Hardware

### Power Enclosure (CAMWAY IP67, 300x200x160mm)

| Component | Details |
|-----------|---------|
| MCB | ABB S201-B6, 6A, 1P, B-curve |
| Energy Meter | Eastron SDM120M, single phase, RS485 Modbus RTU |
| DIN Rail PSU | Mean Well MDR-60-24, 230V AC to 24V DC, 2.5A |
| Managed Switch | Moxa EDS-G509-T, 9-port, 24V DC powered (`192.168.1.2`) |
| Terminal Blocks | Live = odd numbers (L1, L3, L5), Neutral = even (N2, N4, N6) |

### Equipment

- ZKETECH EBC-A20 battery cycler
- Robustel R3000-3P industrial router, LAN: `192.168.1.1` (legacy 3G unit repurposed as a wired WAN gateway)
- Raspberry Pi 5 at `192.168.1.11` (static via `nmcli`, hosts USB-to-RS485 adapter for SDM120M)
- Minisforum MS-01 server running Proxmox VE at `192.168.1.100` (Intel AMT OOB at `192.168.1.105`)
- `ubuntu-lab-01` VM at `192.168.1.101` (Prometheus + Grafana)
- MacBook Pro (management workstation)

### Network Layout

| Tier | Device | IP |
|------|--------|----|
| Home | Tele2 Sagemcom router | `192.168.0.1` |
| Isolation | Jensen Scadanevia AL-593000 | `192.168.38.1` |
| Lab Gateway | Robustel R3000-3P | `192.168.1.1` |
| Lab Switch | Moxa EDS-G509-T | `192.168.1.2` |
| Edge Exporter | Raspberry Pi 5 (SDM120M) | `192.168.1.11` |
| Hypervisor | Minisforum MS-01 (Proxmox) | `192.168.1.100` |
| Telemetry VM | `ubuntu-lab-01` (Prometheus/Grafana) | `192.168.1.101` |
| OOB Management | Minisforum MS-01 (Intel AMT / vPro) | `192.168.1.105` |

> **Hardware Reuse Note:** The Robustel R3000-3P is a legacy industrial 3G cellular router. Because consumer 3G SIMs are no longer available in Sweden following the 3G network sunset, the router is repurposed as a wired Ethernet WAN gateway—receiving internet upstream from the home router via the Jensen isolation subnet (`192.168.38.0/24`) so the industrial hardware remains useful in the lab.

---

## Lab Overview & Live Telemetry

### Front View
![Lab Desk Front View](./docs/Lab_desk_front_view.jpeg)

### Aerial View
![Lab Desk Aerial View](./docs/Lab_desk_aerial_view.png)

### Grafana Telemetry Dashboards
![Grafana Dashboards — Lab Active Power and Node Exporter Full](./docs/Grafana_Dashboard.png)

---

## Progress

- [x] Power enclosure wired, photographed, and fully documented with IEC schematic
- [x] Segmented home and lab networks by switching the Jensen Scadanevia AL-593000 from bridge mode to routed mode on its own subnet (`192.168.38.0/24`)
- [x] Python data logging script for EBC-A20 via pyserial, clean CSV output
- [x] Live voltage plotting with matplotlib
- [x] Static IP configuration on `ubuntu-lab-01` (`192.168.1.101`) and Raspberry Pi 5 (`192.168.1.11`)
- [x] Poll SDM120M via Raspberry Pi 5 USB-to-RS485, reading live V, A, W, PF, and kWh over Modbus RTU
- [x] Prometheus exporter (`systemd` daemon on `:9101`) and Grafana dashboard (`:3000`) for live power telemetry
- [x] Configured Intel AMT (vPro) out-of-band management and MeshCentral remote KVM on MS-01 (`192.168.1.105:16993`)

## Next Steps

- [ ] MS-01 power profiling under Proxmox VM workloads
- [ ] Add `node_exporter` for host CPU, RAM, and temperature telemetry
- [ ] Configure VLANs, LLDP, and SNMP on the Moxa EDS-G509-T switch