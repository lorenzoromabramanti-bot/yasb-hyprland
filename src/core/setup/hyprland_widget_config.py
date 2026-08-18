"""
Hyprland widget configuration for YASB setup wizard.
"""

from core.utils.system import is_windows_10

CPU_ICON = "\ue950" if is_windows_10() else "\ueea1"

HYPRLAND_WIDGET: dict = {
    "hyprland": {
        "placement": {
            "hyprland_workspaces": ("left", 10),
        },
        "config": {
            "hyprland_workspaces": {
                "type": "yasb.hyprland_workspaces.HyprlandWorkspaceWidget",
                "options": {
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
                    "callbacks": {
                        "on_left": "activate_workspace",
                        "on_middle": "do_nothing",
                        "on_right": "toggle_context_menu",
                    },
                    "container_style": {
                        "blur": True,
                        "round_corners": True,
                        "round_corners_type": "normal",
                        "border_color": "System",
                        "alignment": "left",
                    },
                },
            },
        },
    },
}