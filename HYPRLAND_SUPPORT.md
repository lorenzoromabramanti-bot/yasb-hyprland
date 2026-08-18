# YASB Hyprland Support

This fork adds **native Hyprland support** to YASB (Yet Another Status Bar), bringing Hyprland-style workspaces, animations, gaps, and rounded corners to Windows.

## Features

### 🖥️ Hyprland Workspaces Widget
- **Animations**: Smooth workspace transitions (configurable duration)
- **Gaps**: Visual gaps between workspace buttons
- **Rounded Corners**: Catppuccin-style rounded corners
- **Urgent State**: Visual indicator for urgent workspaces
- **Hyprland IPC**: Communicates with Hyprland via `hyprctl` (works in WSL2 or VM)
- **Keybinds**: Native Hyprland keybind support (SUPER+1-9, SUPER+SHIFT+1-9, etc.)

### 🎨 Catppuccin Mocha Theme
- Native Catppuccin Mocha color palette
- Consistent with Hyprland/Waybar theming
- Blur effects and rounded corners

### ⌨️ Keybind Support
Maps Hyprland keybinds to Windows:
| Hyprland | Windows |
|----------|---------|
| SUPER+1-9 | Switch workspace |
| SUPER+SHIFT+1-9 | Move window to workspace |
| SUPER+M | Toggle fullscreen |
| SUPER+V | Toggle floating |
| SUPER+Q | Close window |

### 🔄 VM Conversion Script
Automatically extracts Hyprland config from an Arch Linux VM and converts to YASB:
- Parses `hyprland.conf`, `waybar/config.jsonc`, `rofi/config.rasi`
- Extracts workspaces, monitors, keybinds via `hyprctl`
- Downloads wallpaper
- Generates complete YASB config

## Installation

### From Source
```bash
git clone https://github.com/lorenzoromabramanti-bot/yasb-hyprland
cd yasb-hyprland
git checkout hyprland-support
pip install -e .
```

### Using the VM Converter
```bash
# Install dependencies
pip install paramiko pyyaml

# Run converter
python scripts/convert_vm_hyprland.py \
    --vm-ip 192.168.56.101 \
    --username lorenzo \
    --key ~/.ssh/id_ed25519 \
    --output yasb_config.yaml \
    --wallpaper assets/wallpaper.png
```

## Configuration

### Hyprland Workspaces Widget Options

```yaml
hyprland_workspaces:
  type: "yasb.hyprland_workspaces.HyprlandWorkspaceWidget"
  options:
    # Label templates
    label_workspace_btn: "{index}"
    label_workspace_active_btn: "{index}"
    label_workspace_populated_btn: "{index}"
    label_workspace_urgent_btn: "{index}"
    label_default_name: "{index}"
    label_zero_index: false
    
    # Visibility
    hide_empty_workspaces: false
    hide_if_offline: true
    monitor_exclusive: false
    
    # Display
    show_workspace_numbers: true
    show_workspace_names: true
    show_workspace_icons: true
    show_urgent: true
    
    # Animations & Style
    enable_animations: true
    animation_duration: 200
    enable_gaps: true
    gaps_size: 5
    enable_rounded_corners: true
    rounded_corners_type: normal
    
    # Callbacks
    callbacks:
      on_left: "activate_workspace"
      on_middle: "do_nothing"
      on_right: "toggle_context_menu"
    
    # Container style
    container_style:
      blur: true
      round_corners: true
      round_corners_type: normal
      border_color: "System"
      alignment: "left"
```

### Keybindings
Add custom keybindings in the config:

```yaml
keybindings:
  - key: "1"
    mods: ["super"]
    command: "activate_workspace"
    arg: "1"
  - key: "1"
    mods: ["super", "shift"]
    command: "move_window_workspace"
    arg: "1"
```

## Architecture

### New Files
```
src/
├── core/
│   ├── hyprland_config.py          # Hyprland config parser
│   └── setup/
│       └── hyprland_widget_config.py  # Widget config for setup wizard
├── validation/
│   └── widgets/
│       └── yasb/
│           └── hyprland_workspaces.py   # Pydantic validation model
└── widgets/
    └── yasb/
        └── hyprland_workspaces.py   # Main widget implementation (IPC, animations)
scripts/
└── convert_vm_hyprland.py          # VM → YASB converter
examples/
└── hyprland_like.yaml              # Example YASB config
```

### Widget Classes
- **HyprlandWorkspaceWidget**: Main widget class (inherits from BaseWidget)
- **HyprlandWorkspaceButton**: Individual workspace button with animations
- **HyprlandIPC**: Communicates with Hyprland via `hyprctl` (works in WSL2/VM)

## VM Conversion

The `scripts/convert_vm_hyprland.py` script:
1. Connects to Arch Linux VM via SSH
2. Extracts:
   - `~/.config/hypr/hyprland.conf`
   - `~/.config/waybar/config.jsonc`
   - `~/.config/rofi/config.rasi`
   - Workspaces, monitors, keybinds via `hyprctl`
3. Downloads wallpaper
4. Generates complete YASB config (`yasb_config.yaml`)

### Usage
```bash
python scripts/convert_vm_hyprland.py \
    --vm-ip 192.168.56.101 \
    --username lorenzo \
    --key ~/.ssh/id_ed25519 \
    --output yasb_config.yaml \
    --wallpaper assets/wallpaper.png
```

## Requirements
- Python 3.11+
- PyQt6
- paramiko (for VM conversion)
- pyyaml
- Windows 10/11 (for native YASB)
- WSL2 with Hyprland or Arch VM (for IPC)

## License
MIT License - Same as YASB upstream.

## Credits
- Original YASB by [AmN](https://github.com/amnweb/yasb)
- Hyprland support by [lorenzoromabramanti-bot](https://github.com/lorenzoromabramanti-bot)
- Catppuccin theme by [Catppuccin](https://github.com/catppuccin/catppuccin)