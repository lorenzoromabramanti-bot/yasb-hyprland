from core.validation.widgets.base_model import (
    CallbacksConfig,
    CustomBaseModel,
    KeybindingConfig,
)


class HyprlandWorkspacesCallbacksConfig(CallbacksConfig):
    on_left: str = "activate_workspace"
    on_middle: str = "do_nothing"
    on_right: str = "toggle_context_menu"


class HyprlandWorkspaceButtonConfig(CustomBaseModel):
    label: str = "{index}"
    label_active: str = "{index}"
    label_populated: str = "{index}"
    label_urgent: str = "{index}"
    show_number: bool = True
    show_name: bool = True
    show_icon: bool = True


class HyprlandWorkspacesConfig(CustomBaseModel):
    label_workspace_btn: str = "{index}"
    label_workspace_active_btn: str = "{index}"
    label_workspace_populated_btn: str = "{index}"
    label_workspace_urgent_btn: str = "{index}"
    label_default_name: str = "{index}"
    label_zero_index: bool = False
    hide_empty_workspaces: bool = False
    hide_if_offline: bool = True
    monitor_exclusive: bool = False
    show_workspace_numbers: bool = True
    show_workspace_names: bool = True
    show_workspace_icons: bool = True
    show_urgent: bool = True
    enable_animations: bool = True
    animation_duration: int = 200
    enable_gaps: bool = True
    gaps_size: int = 5
    enable_rounded_corners: bool = True
    rounded_corners_type: str = "normal"
    callbacks: HyprlandWorkspacesCallbacksConfig = HyprlandWorkspacesCallbacksConfig()
    keybindings: list[KeybindingConfig] = []
    container_style: dict = {
        "blur": True,
        "round_corners": True,
        "round_corners_type": "normal",
        "border_color": "System",
        "alignment": "left",
    }