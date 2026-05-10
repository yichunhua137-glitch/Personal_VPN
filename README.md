# My Japan VPN

This project is a minimal Windows desktop wrapper around WireGuard.

It is designed for a personal setup:

- A Japan VPS runs the WireGuard server
- This app gives you a small UI
- The UI can show:
  - whether the server is reachable
  - whether the WireGuard tunnel service is running
  - your current public IP
- The app can be packaged into a single `.exe`

## 1. What this project is and is not

This is not a full VPN protocol implementation. That would be unnecessary and fragile.

This project uses:

- `WireGuard` for the actual VPN tunnel
- `Python + Tkinter` for the desktop UI
- `PyInstaller` to package the app into an `.exe`

That is the simplest path that still works on multiple Windows computers.

## 2. Folder structure

```text
VPN staff/
  build.ps1
  requirements.txt
  README.md
  config/
    app_config.example.json
    my-japan-vpn.conf.example
  src/
    vpn_client.py
```

## 3. Local setup

Install these on each PC:

1. Python 3.13 or similar
2. WireGuard for Windows

WireGuard download:

- https://www.wireguard.com/install/

Then prepare config files:

1. Copy `config/app_config.example.json` to `config/app_config.json`
2. Copy `config/my-japan-vpn.conf.example` to `config/my-japan-vpn.conf`
3. Replace all placeholder keys and endpoint values

## 4. Run in development mode

```powershell
py src\vpn_client.py
```

## 5. Build the EXE

```powershell
.\build.ps1
```

Output:

- `dist\MyJapanVPN.exe`

## 6. Important limitation

The EXE does not include the WireGuard driver. On every Windows machine, you still need:

- WireGuard installed
- Administrator permission to connect/disconnect the tunnel service

## 7. Japan server recommendation

For a first version, use one small VPS in Tokyo or Osaka:

- Ubuntu 24.04
- 1 vCPU
- 1 GB RAM
- Public IPv4

Suggested providers to compare yourself:

- Vultr Tokyo
- Linode Tokyo 2
- DigitalOcean if Japan region is available in your account
- Oracle Cloud if you already know how to manage it

## 8. Simple WireGuard server setup on Ubuntu

After buying the VPS, SSH into it and run:

```bash
sudo apt update
sudo apt install -y wireguard ufw
umask 077
wg genkey | tee server_private.key | wg pubkey > server_public.key
wg genkey | tee client_private.key | wg pubkey > client_public.key
wg genpsk > preshared.key
```

Create `/etc/wireguard/wg0.conf`:

```ini
[Interface]
Address = 10.66.66.1/24
ListenPort = 51820
PrivateKey = SERVER_PRIVATE_KEY
PostUp = sysctl -w net.ipv4.ip_forward=1; iptables -A FORWARD -i wg0 -j ACCEPT; iptables -A FORWARD -o wg0 -j ACCEPT; iptables -t nat -A POSTROUTING -o eth0 -j MASQUERADE
PostDown = iptables -D FORWARD -i wg0 -j ACCEPT; iptables -D FORWARD -o wg0 -j ACCEPT; iptables -t nat -D POSTROUTING -o eth0 -j MASQUERADE

[Peer]
PublicKey = CLIENT_PUBLIC_KEY
PresharedKey = PRESHARED_KEY
AllowedIPs = 10.66.66.2/32
```

Replace:

- `SERVER_PRIVATE_KEY` with the content of `server_private.key`
- `CLIENT_PUBLIC_KEY` with the content of `client_public.key`
- `PRESHARED_KEY` with the content of `preshared.key`
- `eth0` with your actual network interface if different

Enable the server:

```bash
sudo systemctl enable wg-quick@wg0
sudo systemctl start wg-quick@wg0
sudo ufw allow 51820/udp
```

Get the server public key and VPS public IP:

```bash
cat server_public.key
curl ifconfig.me
```

Then fill the Windows client config:

```ini
[Interface]
PrivateKey = CLIENT_PRIVATE_KEY
Address = 10.66.66.2/32
DNS = 1.1.1.1

[Peer]
PublicKey = SERVER_PUBLIC_KEY
PresharedKey = PRESHARED_KEY
AllowedIPs = 0.0.0.0/0, ::/0
Endpoint = YOUR_VPS_PUBLIC_IP:51820
PersistentKeepalive = 25
```

## 9. Multi-PC distribution

For each additional computer:

1. Install WireGuard
2. Copy `MyJapanVPN.exe`
3. Copy the correct `config` folder next to the EXE
4. Use a different client key pair for each computer
5. Add a separate `[Peer]` entry on the server for each computer

Do not reuse one client key on all devices.

## 10. What to improve next

Good second-step improvements:

- Add a nicer UI
- Add auto-refresh every few seconds
- Show handshake time using `wg show`
- Save logs to a local file
- Add installer packaging with Inno Setup
