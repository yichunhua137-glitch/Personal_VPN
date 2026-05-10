import json
import re
import socket
import subprocess
import sys
import urllib.request
from pathlib import Path
import tkinter as tk
from tkinter import messagebox


APP_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = APP_DIR / "config" / "app_config.json"
WIREGUARD_DEFAULT = Path(r"C:\Program Files\WireGuard\wireguard.exe")


class VPNClientApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("My Japan VPN")
        self.root.geometry("540x380")
        self.root.resizable(False, False)

        self.config = self.load_config()

        self.server_status_var = tk.StringVar(value="Server: checking...")
        self.vpn_status_var = tk.StringVar(value="VPN: checking...")
        self.endpoint_var = tk.StringVar(value=f"Endpoint: {self.config['server_host']}:{self.config['server_port']}")
        self.ip_var = tk.StringVar(value="Public IP: unknown")
        self.latency_var = tk.StringVar(value="Latency: checking...")

        self.build_ui()
        self.refresh_status()

    def load_config(self) -> dict:
        if not CONFIG_PATH.exists():
            messagebox.showerror(
                "Missing config",
                f"Config file not found:\n{CONFIG_PATH}\n\nCopy app_config.example.json to app_config.json first.",
            )
            sys.exit(1)

        with CONFIG_PATH.open("r", encoding="utf-8") as handle:
            config = json.load(handle)

        required = [
            "server_host",
            "server_port",
            "tunnel_name",
            "tunnel_config_path",
            "wireguard_path",
        ]
        missing = [item for item in required if item not in config]
        if missing:
            messagebox.showerror("Bad config", f"Missing fields in app_config.json:\n{', '.join(missing)}")
            sys.exit(1)
        return config

    def build_ui(self) -> None:
        root = self.root

        title = tk.Label(root, text="Japan VPN Launcher", font=("Segoe UI", 18, "bold"))
        title.pack(pady=(18, 8))

        subtitle = tk.Label(
            root,
            text="Minimal Windows client wrapper for WireGuard",
            font=("Segoe UI", 10),
            fg="#555555",
        )
        subtitle.pack()

        card = tk.Frame(root, bd=1, relief="solid", padx=18, pady=18)
        card.pack(fill="x", padx=24, pady=20)

        for var in [self.endpoint_var, self.server_status_var, self.vpn_status_var, self.latency_var, self.ip_var]:
            label = tk.Label(card, textvariable=var, anchor="w", font=("Segoe UI", 11))
            label.pack(fill="x", pady=4)

        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=10)

        connect_btn = tk.Button(
            btn_frame,
            text="Connect",
            width=14,
            height=2,
            bg="#1f8b4c",
            fg="white",
            command=self.connect_vpn,
        )
        connect_btn.grid(row=0, column=0, padx=8)

        disconnect_btn = tk.Button(
            btn_frame,
            text="Disconnect",
            width=14,
            height=2,
            bg="#b53a2d",
            fg="white",
            command=self.disconnect_vpn,
        )
        disconnect_btn.grid(row=0, column=1, padx=8)

        refresh_btn = tk.Button(
            btn_frame,
            text="Refresh Status",
            width=14,
            height=2,
            command=self.refresh_status,
        )
        refresh_btn.grid(row=0, column=2, padx=8)

        note = tk.Label(
            root,
            text="Note: WireGuard must already be installed. Connect/disconnect needs Administrator privileges.",
            font=("Segoe UI", 9),
            fg="#666666",
        )
        note.pack(padx=24, pady=(18, 0))

    def connect_vpn(self) -> None:
        tunnel_config = APP_DIR / self.config["tunnel_config_path"]
        wireguard_path = Path(self.config.get("wireguard_path", str(WIREGUARD_DEFAULT)))

        if not wireguard_path.exists():
            messagebox.showerror("WireGuard missing", f"WireGuard not found:\n{wireguard_path}")
            return

        if not tunnel_config.exists():
            messagebox.showerror("Tunnel config missing", f"Tunnel config not found:\n{tunnel_config}")
            return

        result = subprocess.run(
            [str(wireguard_path), "/installtunnelservice", str(tunnel_config)],
            capture_output=True,
            text=True,
            shell=False,
        )

        if result.returncode == 0:
            messagebox.showinfo("Success", "VPN connected.")
        else:
            error = result.stderr.strip() or result.stdout.strip() or "Unknown error"
            messagebox.showerror("Connect failed", error)

        self.refresh_status()

    def disconnect_vpn(self) -> None:
        wireguard_path = Path(self.config.get("wireguard_path", str(WIREGUARD_DEFAULT)))
        tunnel_name = self.config["tunnel_name"]

        if not wireguard_path.exists():
            messagebox.showerror("WireGuard missing", f"WireGuard not found:\n{wireguard_path}")
            return

        result = subprocess.run(
            [str(wireguard_path), "/uninstalltunnelservice", tunnel_name],
            capture_output=True,
            text=True,
            shell=False,
        )

        if result.returncode == 0:
            messagebox.showinfo("Success", "VPN disconnected.")
        else:
            error = result.stderr.strip() or result.stdout.strip() or "Unknown error"
            messagebox.showerror("Disconnect failed", error)

        self.refresh_status()

    def refresh_status(self) -> None:
        server_status, latency = self.get_server_status()
        self.server_status_var.set(server_status)
        self.latency_var.set(latency)
        self.vpn_status_var.set(self.get_vpn_status())
        self.ip_var.set(self.get_public_ip())

    def get_server_status(self) -> tuple[str, str]:
        host = self.config["server_host"]
        try:
            socket.gethostbyname(host)
        except socket.gaierror:
            return "Server: DNS resolve failed", "Latency: unavailable"

        result = subprocess.run(
            ["ping", "-n", "1", "-w", "1500", host],
            capture_output=True,
            text=True,
            shell=False,
        )
        if result.returncode == 0:
            match = re.search(r"time[=<](\d+)ms", result.stdout, re.IGNORECASE)
            if match:
                return "Server: reachable", f"Latency: {match.group(1)} ms"
            return "Server: reachable", "Latency: reachable, value unavailable"
        return "Server: unreachable", "Latency: timeout"

    def get_vpn_status(self) -> str:
        tunnel_name = self.config["tunnel_name"]
        service_name = f"WireGuardTunnel${tunnel_name}"
        command = f"Get-Service -Name '{service_name}' | Select-Object -ExpandProperty Status"
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            shell=False,
        )
        status = result.stdout.strip()
        if result.returncode == 0 and status:
            return f"VPN: {status}"
        return "VPN: Not connected"

    def get_public_ip(self) -> str:
        try:
            with urllib.request.urlopen("https://api.ipify.org", timeout=4) as response:
                ip = response.read().decode("utf-8").strip()
            return f"Public IP: {ip}"
        except Exception:
            return "Public IP: unavailable"


def main() -> None:
    root = tk.Tk()
    app = VPNClientApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
