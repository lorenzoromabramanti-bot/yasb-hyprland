"""Hyprland configuration parser for YASB."""

import re
import os
import json
from typing import Any, Optional
from pathlib import Path


class HyprlandConfigParser:
    """Parse Hyprland configuration files."""

    def __init__(self, config_dir: Optional[str] = None):
        self.config_dir = config_dir or os.path.expanduser("~/.config/hypr")
        self.config = {}
        self.keybinds = {}
        self.monitors = {}
        self.workspaces = {}
        self.general = {}
        self.input = {}
        self.window_rules = {}
        self.exec_commands = []
        self.source_files = []

    def parse_all(self) -> dict:
        """Parse all Hyprland config files."""
        main_config = Path(self.config_dir) / "hyprland.conf"
        if main_config.exists():
            self._parse_file(main_config)

        # Parse sourced files
        for source in self.source_files:
            source_path = Path(self.config_dir) / source
            if source_path.exists():
                self._parse_file(source_path)

        return self.to_dict()

    def _parse_file(self, filepath: Path):
        """Parse a single Hyprland config file."""
        with open(filepath, 'r') as f:
            content = f.read()
        self._parse_file_content(content)

    def _parse_file_content(self, content: str):
        """Parse Hyprland config content from string."""
        # Remove comments

        lines = content.split('\\n')
        cleaned_lines = []
        for line in lines:
            # Remove inline comments
            if '#' in line:
                line = line[:line.index('#')]
            cleaned_lines.append(line)

        content = '\\n'.join(cleaned_lines)

        # Parse source directives
        source_matches = re.findall(r'source\s*=\s*(.+)', content)
        for match in source_matches:
            self.source_files.append(match.strip())

        # Parse keybinds
        self._parse_keybinds(content)

        # Parse monitors
        self._parse_monitors(content)

        # Parse workspaces
        self._parse_workspaces(content)

        # Parse general settings
        self._parse_general(content)

        # Parse input
        self._parse_input(content)

        # Parse window rules
        self._parse_window_rules(content)

        # Parse exec commands
        self._parse_exec(content)

    def _parse_keybinds(self, content: str):
        """Parse keybindings from config."""
        # bind = KEY, MOD, COMMAND, ARG
        # bind = KEY, MOD, COMMAND
        # bindl = KEY, MOD, COMMAND, ARG (locked)
        # binde = KEY, MOD, COMMAND, ARG (executed once)
        keybind_pattern = r'bind[le]?\s*=\s*([^,]+),\s*([^,]+),\s*([^,]+)(?:,\s*(.+))?'
        matches = re.findall(keybind_pattern, content)
        
        for match in matches:
            key = match[0].strip()
            mods = match[1].strip()
            command = match[2].strip()
            arg = match[3].strip() if len(match) > 3 and match[3] else ""
            
            keybind = {
                "key": key,
                "mods": mods.split(),
                "command": command,
                "arg": arg,
                "locked": "bindl" in content[content.index(match[0])-10:content.index(match[0])] if content.index(match[0]) >= 10 else False,
                "exec_once": "binde" in content[content.index(match[0])-10:content.index(match[0])] if content.index(match[0]) >= 10 else False,
            }
            self.keybinds[f"{mods}+{key}"] = keybind

    def _parse_monitors(self, content: str):
        """Parse monitor configurations."""
        # monitor = NAME, RESOLUTION@REFRESH, POSITION, SCALE
        monitor_pattern = r'monitor\s*=\s*([^,]+),\s*([^,]+),\s*([^,]+),\s*(.+)'
        matches = re.findall(monitor_pattern, content)
        
        for match in matches:
            name = match[0].strip()
            resolution = match[1].strip()
            position = match[2].strip()
            scale = match[3].strip()
            
            self.monitors[name] = {
                "name": name,
                "resolution": resolution,
                "position": position,
                "scale": scale,
            }

    def _parse_workspaces(self, content: str):
        """Parse workspace rules."""
        # workspace = NAME, [options]
        workspace_pattern = r'workspace\s*=\s*([^,]+)(?:,\s*(.+))?'
        matches = re.findall(workspace_pattern, content)
        
        for match in matches:
            name = match[0].strip()
            options = match[1].strip() if len(match) > 1 and match[1] else ""
            
            self.workspaces[name] = {
                "name": name,
                "options": options,
            }

    def _parse_general(self, content: str):
        """Parse general settings."""
        # general { option = value }
        general_section = re.search(r'general\s*\{([^}]+)\}', content, re.DOTALL)
        if general_section:
            section_content = general_section.group(1)
            # Parse key = value pairs
            for line in section_content.split('\n'):
                line = line.strip()
                if '=' in line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    self.general[key.strip()] = value.strip()

    def _parse_input(self, content: str):
        """Parse input settings."""
        # input { option = value }
        input_section = re.search(r'input\s*\{([^}]+)\}', content, re.DOTALL)
        if input_section:
            section_content = input_section.group(1)
            for line in section_content.split('\n'):
                line = line.strip()
                if '=' in line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    self.input[key.strip()] = value.strip()

    def _parse_window_rules(self, content: str):
        """Parse window rules."""
        # windowrule = RULE, WINDOW
        windowrule_pattern = r'windowrule\s*=\s*([^,]+),\s*(.+)'
        matches = re.findall(windowrule_pattern, content)
        
        for match in matches:
            rule = match[0].strip()
            window = match[1].strip()
            self.window_rules[rule] = window

    def _parse_exec(self, content: str):
        """Parse exec commands."""
        # exec = COMMAND
        # exec-once = COMMAND
        exec_pattern = r'exec-once\s*=\s*(.+)'
        matches = re.findall(exec_pattern, content)
        self.exec_commands.extend(matches)
        
        exec_pattern = r'^exec\s*=\s*(.+)'
        matches = re.findall(exec_pattern, content, re.MULTILINE)
        self.exec_commands.extend(matches)

    def to_dict(self) -> dict:
        """Convert parsed config to dictionary."""
        return {
            "keybinds": self.keybinds,
            "monitors": self.monitors,
            "workspaces": self.workspaces,
            "general": self.general,
            "input": self.input,
            "window_rules": self.window_rules,
            "exec_commands": self.exec_commands,
            "source_files": self.source_files,
        }

    def get_keybinds_for_yasb(self) -> list[dict]:
        """Convert keybinds to YASB format."""
        yasb_keybinds = []
        for key, kb in self.keybinds.items():
            if kb["command"] in ["workspace", "movewindowworkspace", "movewindowmon", "focusmonitor"]:
                yasb_keybinds.append({
                    "key": kb["key"],
                    "mods": kb["mods"],
                    "command": kb["command"],
                    "arg": kb["arg"],
                })
        return yasb_keybinds

    def get_monitors_for_yasb(self) -> list[dict]:
        """Convert monitors to YASB format."""
        return list(self.monitors.values())

    def get_workspaces_for_yasb(self) -> list[dict]:
        """Convert workspaces to YASB format."""
        return [{"name": k, **v} for k, v in self.workspaces.items()]


def parse_hyprland_config(config_dir: Optional[str] = None) -> dict:
    """Parse Hyprland config and return YASB-compatible config."""
    parser = HyprlandConfigParser(config_dir)
    return parser.parse_all()


def convert_hyprland_to_yasb_config(hyprland_config: dict) -> dict:
    """Convert parsed Hyprland config to YASB config format."""
    parser = HyprlandConfigParser()
    parser.keybinds = hyprland_config.get("keybinds", {})
    parser.monitors = hyprland_config.get("monitors", {})
    parser.workspaces = hyprland_config.get("workspaces", {})
    parser.general = hyprland_config.get("general", {})
    parser.input = hyprland_config.get("input", {})
    parser.window_rules = hyprland_config.get("window_rules", {})
    parser.exec_commands = hyprland_config.get("exec_commands", [])

    # Build YASB config
    yasb_config = {
        "hyprland_workspaces": {
            "label_workspace_btn": "{index}",
            "label_workspace_active_btn": "{index}",
            "label_workspace_populated_btn": "{index}",
            "label_workspace_urgent_btn": "{index}",
            "label_default_name": "{index}",
            "label_zero_index": False,
            "hide_empty_workspaces": False,
            "hide_if_offline": True,
            "monitor_exclusive": False,
            "show_workspace_numbers": True,
            "show_workspace_names": True,
            "show_workspace_icons": True,
            "show_urgent": True,
            "enable_animations": True,
            "animation_duration": 200,
            "enable_gaps": True,
            "gaps_size": 5,
            "enable_rounded_corners": True,
            "rounded_corners_type": "normal",
        }
    }

    # Add keybindings
    keybinds = parser.get_keybinds_for_yasb()
    if keybinds:
        yasb_config["hyprland_workspaces"]["keybindings"] = keybinds

    return yasb_config