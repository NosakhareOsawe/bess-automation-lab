## Track 2: Out-of-Band Management (Intel AMT & Remote KVM)

### Overview
Configured hardware-level out-of-band (OOB) management on the **Minisforum MS-01** Proxmox host to enable remote power control and console recovery from macOS without requiring physical peripherals.

### Configuration Summary
* **Hardware:** Minisforum MS-01 (Intel Core i9, dual 2.5GbE)
* **Management NIC:** Intel Ethernet Controller **I226-LM** (`nic1`, shared with Proxmox `vmbr0`)
* **Intel AMT Firmware:** `16.1.25-build 2049` (Admin Control Mode / ACM)
* **AMT IP Address:** `192.168.1.105`
* **AMT Web UI:** `https://192.168.1.105:16993` (TLS enforced; plain HTTP `16992` closed)
* **User Consent:** Disabled (`Not Required`) for unattended recovery
* **KVM Client:** **MeshCentral** running locally via Node.js on macOS (`https://127.0.0.1:4430`)
  * *Note:* Replaced deprecated **MeshCommander v0.9.5**, which silently timed out against AMT 16 under modern Node.js OpenSSL defaults.

### Verification Performed
* Confirmed AMT hardware presence via ICMP (`ping 192.168.1.105`, `ttl=255`).
* Confirmed TLS endpoint via `curl -vk https://192.168.1.105:16993`.
* Verified AMT Web UI login (`admin`) and hardware/power status.
* Enabled Intel AMT Redirection/KVM port via MeshCentral (`Intel® AMT -> Remote Desktop`) and verified live Proxmox console video and keyboard input.

### Operational Notes
* **Headless Video (EDID) Requirement:** Intel AMT captures video directly from the integrated GPU. Disconnecting the HDMI monitor causes the GPU to stop rendering frames (black screen in KVM). Either keep a monitor connected during risky changes or install an **HDMI dummy plug (EDID emulator)** for permanent headless KVM.
* **Serial-over-LAN (SOL):** Not configured; HDMI + KVM provides sufficient recovery for Track 3 VLAN work.