"""
VM to YASB Converter

This script connects to an Arch Linux VM running Hyprland,
extracts the configuration, and converts it to YASB format.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

import paramiko
from src.core.hyprland_config import HyprlandConfigParser


class VMHyprlandExtractor:
    """Extract Hyprland config from a remote VM."""

    def __init__(
        self,
        vm_ip: str,
        username: str,
        password: Optional[str] = None,
        key_path: Optional[str] = None,
        port: int = 22,
    ):
        self.vm_ip = vm_ip
        self.username = username
        self.password = password
        self.key_path = key_path
        self.port = port
        self.ssh_client = None

    def connect(self) -> bool:
        """Establish SSH connection to the VM."""
        try:
            self.ssh_client = paramiko.SSHClient()
            self.ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

            if self.key_path:
                key = paramiko.RSAKey.from_private_key_file(self.key_path)
                self.ssh_client.connect(
                    self.vm_ip,
                    port=self.port,
                    username=self.username,
                    pkey=key,
                )
            else:
                self.ssh_client.connect(
                    self.vm_ip,
                    port=self.port,
                    username=self.username,
                    password=self.password,
                )
            return True
        except Exception as e:
            print(f"Failed to connect to VM: {e}")
            return False

    def execute(self, command: str) -> tuple[int, str, str]:
        """Execute a command on the VM."""
        if not self.ssh_client:
            return -1, "", "Not connected"
        
        stdin, stdout, stderr = self.ssh_client.exec_command(command)
        exit_code = stdout.channel.recv_exit_status()
        stdout_text = stdout.read().decode('utf-8')
        stderr_text = stderr.read().decode('utf-8')
        return exit_code, stdout_text, stderr_text

    def get_hyprland_config(self) -> dict:
        """Extract Hyprland configuration from the VM."""
        config = {}
        
        # Get main config
        exit_code, stdout, stderr = self.execute("cat ~/.config/hypr/hyprland.conf")
        if exit_code == 0:
            config["hyprland.conf"] = stdout
        
        # Get waybar config
        exit_code, stdout, stderr = self.execute("cat ~/.config/waybar/config.jsonc")
        if exit_code == 0:
            config["waybar_config.jsonc"] = stdout
        else:
            # Try alternative location
            exit_code, stdout, stderr = self.execute("cat ~/.config/waybar/config")
            if exit_code == 0:
                config["waybar_config.jsonc"] = stdout

        # Get rofi config
        exit_code, stdout, stderr = self.execute("cat ~/.config/rofi/config.rasi")
        if exit_code == 0:
            config["rofi_config.rasi"] = stdout

        # Get hyprctl workspaces
        exit_code, stdout, stderr = self.execute("hyprctl workspaces -j")
        if exit_code == 0:
            import json
            try:
                config["workspaces"] = json.loads(stdout)
            except json.JSONDecodeError:
                pass

        # Get monitors
        exit_code, stdout, stderr = self.execute("hyprctl monitors -j")
        if exit_code == 0:
            import json
            try:
                config["monitors"] = json.loads(stdout)
            except json.JSONDecodeError:
                pass

        # Get keybinds
        exit_code, stdout, stderr = self.execute("hyprctl binds -j")
        if exit_code == 0:
            import json
            try:
                config["keybinds"] = json.loads(stdout)
            except json.JSONDecodeError:
                pass

        # Get general options
        exit_code, stdout, stderr = self.execute("hyprctl getoption -j")
        if exit_code == 0:
            import json
            try:
                config["options"] = json.loads(stdout)
            except json.JSONDecodeError:
                pass

        # Get version
        exit_code, stdout, stderr = self.execute("hyprctl version")
        if exit_code == 0:
            config["version"] = stdout.strip()

        return config

    def get_wallpaper(self, local_path: str) -> bool:
        """Download wallpaper from VM."""
        try:
            sftp = self.ssh_client.open_sftp()
            # Try common wallpaper locations
            remote_paths = [
                "~/.config/hypr/wallpaper.png",
                "~/.config/hypr/wallpapers/wallpaper.png",
                "~/Pictures/wallpaper.png",
                "~/wallpaper.png",
            ]
            
            for remote in remote_paths:
                try:
                    sftp.get(remote, local_path)
                    print(f"Downloaded wallpaper from {remote}")
                    return True
                except FileNotFoundError:
                    continue
            return False
        except Exception as e:
            print(f"Failed to download wallpaper: {e}")
            return False

    def close(self):
        """Close SSH connection."""
        if self.ssh_client:
            self.ssh_client.close()


class HyprlandToYasbConverter:
    """Convert Hyprland config to YASB config."""

    def __init__(self, hyprland_config: dict):
        self.hyprland_config = hyprland_config


    def convert(self) -> dict:
        """Convert Hyprland config to YASB config."""
        from src.core.hyprland_config import parse_hyprland_config, convert_hyprland_to_yasb_config
        
        # Parse main hyprland.conf if available
        if "hyprland.conf" in self.hyprland_config:
            parser = HyprlandConfigParser()
            parser._parse_file_content(self.hyprland_config["hyprland.conf"])
            hyprland_parsed = parser.to_dict()
        else:
            hyprland_parsed = {}

        # Merge with extracted data
        if "workspaces" in self.hyprland_config:
            hyprland_parsed["workspaces"] = {
                str(ws.get("id", i)): {"name": ws.get("name", f"Workspace {ws.get('id', i)}")}
                for i, ws in enumerate(self.hyprland_config["workspaces"])
            }

        if "monitors" in self.hyprland_config:
            hyprland_parsed["monitors"] = {
                mon.get("name", f"monitor-{i}"): {
                    "name": mon.get("name", f"monitor-{i}"),
                    "resolution": f"{mon.get('width', 1920)}x{mon.get('height', 1080)}@{mon.get('refreshRate', 60)}",
                    "position": f"{mon.get('x', 0)}x{mon.get('y', 0)}",
                    "scale": str(mon.get("scale", 1.0)),
                }
                for i, mon in enumerate(self.hyprland_config["monitors"])
            }

        if "keybinds" in self.hyprland_config:
            hyprland_parsed["keybinds"] = {}
            for kb in self.hyprland_config["keybinds"]:
                key = kb.get("key", "")
                mod = kb.get("modmask", "")
                command = kb.get("dispatcher", "")
                arg = kb.get("arg", "")
                if key and mod and command:
                    hyprland_parsed["keybinds"][f"{mod}+{key}"] = {
                        "key": key,
                        "mods": mod.split(),
                        "command": command,
                        "arg": arg,
                    }

        # Convert to YASB config
        from src.core.hyprland_config import convert_hyprland_to_yasb_config
        yasb_config = convert_hyprland_to_yasb_config(hyprland_parsed)

        return yasb_config


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Convert VM Hyprland config to YASB")
    parser.add_argument("--vm-ip", required=True, help="VM IP address")
    parser.add_argument("--username", required=True, help="SSH username")
    parser.add_argument("--password", help="SSH password (optional if using key)")
    parser.add_argument("--key", help="SSH private key path")
    parser.add_argument("--port", type=int, default=22, help="SSH port")
    parser.add_argument("--output", default="yasb_config.yaml", help="Output YASB config file")
    parser.add_argument("--wallpaper", default="assets/wallpaper.png", help="Wallpaper output path")

    args = parser.parse_args()

    print(f"Connecting to VM at {args.vm_ip}...")
    extractor = VMHyprlandExtractor(
        vm_ip=args.vm_ip,
        username=args.username,
        password=args.password,
        key_path=args.key,
    )

    if not extractor.connect():
        print("Failed to connect to VM")
        sys.exit(1)

    print("Extracting Hyprland configuration...")
    hyprland_config = extractor.get_hyprland_config()

    print("Downloading wallpaper...")
    os.makedirs(os.path.dirname(args.wallpaper), exist_ok=True)
    extractor.get_wallpaper(args.wallpaper)

    print("Converting to YASB config...")
    converter = HyprlandToYasbConverter(hyprland_config)
    yasb_config = converter.convert()

    # Save YASB config
    import yaml
    with open(args.output, 'w') as f:
        yaml.dump(yasb_config, f, default_flow_style=False, sort_keys=False)

    print(f"YASB config saved to {args.output}")
    print("Done!")

    extractor.close()


if __name__ == "__main__":
    main()

