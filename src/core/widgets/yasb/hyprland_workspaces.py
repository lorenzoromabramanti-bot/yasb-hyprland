import logging
from typing import Literal

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QCursor, QAction
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSizePolicy,
    QWidget,
)

from core.utils.utilities import refresh_widget_style
from core.validation.widgets.yasb.hyprland_workspaces import HyprlandWorkspacesConfig
from core.widgets.base import BaseWidget


WorkspaceStatus = Literal["EMPTY", "POPULATED", "ACTIVE", "URGENT"]
WORKSPACE_STATUS_EMPTY: WorkspaceStatus = "EMPTY"
WORKSPACE_STATUS_POPULATED: WorkspaceStatus = "POPULATED"
WORKSPACE_STATUS_ACTIVE: WorkspaceStatus = "ACTIVE"
WORKSPACE_STATUS_URGENT: WorkspaceStatus = "URGENT"


class HyprlandWorkspaceButton(QPushButton):
    def __init__(
        self,
        workspace_index: int,
        label: str | None = None,
        active_label: str | None = None,
        populated_label: str | None = None,
        urgent_label: str | None = None,
        parent: "HyprlandWorkspaceWidget" | None = None,
    ):
        super().__init__(parent._workspace_container)
        self.workspace_index = workspace_index
        self.parent_widget = parent
        self.status = WORKSPACE_STATUS_EMPTY
        self.setProperty("class", "ws-btn")
        self.default_label = label if label else str(workspace_index)
        self.active_label = active_label if active_label else self.default_label
        self.populated_label = populated_label if populated_label else self.default_label
        self.urgent_label = urgent_label if urgent_label else self.default_label
        self.setText(self.default_label)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, self.sizePolicy().verticalPolicy())
        self.hide()
        self.clicked.connect(self._on_clicked)
        self.update_and_redraw(self.status)

    def update_visible_buttons(self):
        visible_buttons = [btn for btn in self.parent_widget._workspace_buttons if not btn.isHidden()]
        for index, button in enumerate(visible_buttons):
            current_class = button.property("class")
            new_class = " ".join([cls for cls in current_class.split() if not cls.startswith("button-")])
            new_class = f"{new_class} button-{index + 1}"
            button.setProperty("class", new_class)
            refresh_widget_style(button)

    def update_and_redraw(self, status: WorkspaceStatus):
        self.status = status
        if self.parent_widget.config.enable_animations:
            self._animate_status_change(status)
        else:
            self._apply_status(status)

    def _animate_status_change(self, status: WorkspaceStatus):
        """Animate the status change with smooth transitions."""
        # For now, just apply immediately; animation can be added with QPropertyAnimation
        self._apply_status(status)

    def _apply_status(self, status: WorkspaceStatus):
        self.status = status
        if status == WORKSPACE_STATUS_ACTIVE:
            self.setText(self.active_label)
            self.setProperty("class", "ws-btn active")
        elif status == WORKSPACE_STATUS_URGENT:
            self.setText(self.urgent_label)
            self.setProperty("class", "ws-btn urgent")
        elif status == WORKSPACE_STATUS_POPULATED:
            self.setText(self.populated_label)
            self.setProperty("class", "ws-btn populated")
        else:
            self.setText(self.default_label)
            self.setProperty("class", "ws-btn")
        refresh_widget_style(self)

    def _on_clicked(self):
        if self.parent_widget:
            self.parent_widget._clicked_button = self
            self.parent_widget._run_callback(self.parent_widget.callback_left)

    def activate_workspace(self):
        try:
            if self.parent_widget:
                self.parent_widget._hyprland_ipc.switch_workspace(self.workspace_index)
        except Exception:
            logging.exception("Failed to focus workspace at index %s", self.workspace_index)

    def _show_context_menu(self):
        menu = QMenu(self.window())
        menu.setProperty("class", "context-menu")

        act_rename = QAction("Rename", self)
        act_rename.triggered.connect(self.rename_workspace)
        menu.addAction(act_rename)

        if len(self.parent_widget._hyprland_workspaces) > 1:
            act_delete = QAction("Delete", self)
            act_delete.triggered.connect(self.delete_workspace)
            menu.addAction(act_delete)

        menu.addSeparator()

        act_create = QAction("Create New Workspace", self)
        act_create.triggered.connect(self.create_new_workspace)
        menu.addAction(act_create)

        menu.popup(QCursor.pos())
        menu.activateWindow()

    def rename_workspace(self):
        # Implement workspace rename via hyprctl
        pass

    def delete_workspace(self):
        try:
            self.parent_widget._hyprland_ipc.delete_workspace(self.workspace_index)
        except Exception:
            logging.exception("Failed to delete workspace %s", self.workspace_index)

    def create_new_workspace(self):
        try:
            self.parent_widget._hyprland_ipc.create_workspace()
        except Exception:
            logging.exception("Failed to create new workspace")


class HyprlandWorkspaceWidget(BaseWidget):
    hypr_signal_connect = pyqtSignal(dict)
    hypr_signal_update = pyqtSignal(dict)
    hypr_signal_disconnect = pyqtSignal()
    validation_schema = HyprlandWorkspacesConfig

    def __init__(self, config: HyprlandWorkspacesConfig):
        super().__init__(class_name="hyprland-workspaces")
        self.config = config
        self._hyprland_ipc = HyprlandIPC()
        self._hyprland_workspaces = []
        self._prev_workspace_index = None
        self._curr_workspace_index = None
        self._workspace_buttons: list[HyprlandWorkspaceButton] = []
        self._clicked_button: HyprlandWorkspaceButton | None = None

        # Connect to IPC signals
        self._hyprland_ipc.workspace_changed.connect(self._on_workspace_changed)
        self._hyprland_ipc.workspaces_updated.connect(self._on_workspaces_updated)
        self._hyprland_ipc.connection_changed.connect(self._on_connection_changed)

        # Register callbacks
        self.register_callback("activate_workspace", self._cb_activate_workspace)
        self.register_callback("toggle_context_menu", self._cb_toggle_context_menu)

        # Wire config callbacks to mouse buttons
        self.callback_left = config.callbacks.on_left
        self.callback_right = config.callbacks.on_right
        self.callback_middle = config.callbacks.on_middle

        # Construct container which holds workspace buttons
        self._workspace_container_layout = QHBoxLayout()
        self._workspace_container_layout.setSpacing(0)
        self._workspace_container_layout.setContentsMargins(0, 0, 0, 0)

        self._workspace_container = QFrame()
        self._workspace_container.setLayout(self._workspace_container_layout)
        self._workspace_container.setProperty("class", "widget-container")
        self._workspace_container.hide()

        # Offline status label
        self._offline_text = QLabel()
        self._offline_text.setText(config.label_offline if hasattr(config, "label_offline") else "Hyprland Offline")
        self._offline_text.setProperty("class", "offline-status")
        self._workspace_container_layout.addWidget(self._offline_text)
        self.widget_layout.addWidget(self._workspace_container)

        if config.hide_if_offline:
            self.hide()

        # Connect to Hyprland IPC
        self._hyprland_ipc.connect()

        # Initial update
        QTimer.singleShot(0, self._force_update)

    def _force_update(self):
        self._hyprland_ipc.request_workspaces()

    def _cb_activate_workspace(self):
        if self._clicked_button:
            self._clicked_button.activate_workspace()

    def _cb_toggle_context_menu(self):
        if self._clicked_button:
            self._clicked_button._show_context_menu()

    def _on_workspace_changed(self, workspace_data: dict):
        new_index = workspace_data.get("index", 0)
        self._prev_workspace_index = self._curr_workspace_index
        self._curr_workspace_index = new_index

        # Update only affected buttons (previous and current)
        prev_btn = next((b for b in self._workspace_buttons if b.workspace_index == self._prev_workspace_index), None)
        curr_btn = next((b for b in self._workspace_buttons if b.workspace_index == self._curr_workspace_index), None)

        if prev_btn is not None:
            self._update_button(prev_btn)
        if curr_btn is not None:
            self._update_button(curr_btn)

    def _on_workspaces_updated(self, workspaces: list[dict]):
        self._hyprland_workspaces = workspaces
        self._add_or_update_buttons()
        self._show_offline_status(False)

    def _on_connection_changed(self, connected: bool):
        if connected:
            self._show_offline_status(False)
            self._force_update()
        else:
            self._show_offline_status(True)

    def _show_offline_status(self, show: bool = True):
        if show:
            # Find and show offline text
            for i in range(self._workspace_container_layout.count()):
                widget = self._workspace_container_layout.itemAt(i).widget()
                if widget and widget.property("class") == "offline-status":
                    widget.show()
                    break
            self._workspace_container.hide()
        else:
            for i in range(self._workspace_container_layout.count()):
                widget = self._workspace_container_layout.itemAt(i).widget()
                if widget and widget.property("class") == "offline-status":
                    widget.hide()
                    break
            self._workspace_container.show()

    def _add_or_update_buttons(self):
        """Add or update workspace buttons based on Hyprland workspaces."""
        buttons_added = False
        
        # Get visible workspaces based on config
        visible_workspaces = self._get_visible_workspaces()
        
        for ws_data in visible_workspaces:
            ws_index = ws_data.get("id", 0)
            ws_name = ws_data.get("name", f"Workspace {ws_index}")
            ws_has_windows = ws_data.get("haswindows", False)
            ws_urgent = ws_data.get("urgent", False)

            try:
                button = next(b for b in self._workspace_buttons if b.workspace_index == ws_index)
                self._update_button(button, ws_data)
            except StopIteration:
                button = self._try_add_workspace_button(ws_index, ws_name, ws_has_windows, ws_urgent)
                buttons_added = True

        # Remove buttons for workspaces that no longer exist
        visible_indices = {ws.get("id", 0) for ws in visible_workspaces}
        existing_indices = {btn.workspace_index for btn in self._workspace_buttons}
        indices_to_remove = existing_indices - visible_indices
        
        if indices_to_remove:
            self._workspace_buttons = [
                btn for btn in self._workspace_buttons if btn.workspace_index not in indices_to_remove
            ]

        if buttons_added:
            self._workspace_buttons.sort(key=lambda btn: btn.workspace_index)
            self._clear_container_layout()
            for workspace_btn in self._workspace_buttons:
                self._workspace_container_layout.addWidget(workspace_btn)
            QTimer.singleShot(0, lambda: [btn.update_visible_buttons() for btn in self._workspace_buttons])

    def _get_visible_workspaces(self) -> list[dict]:
        """Filter workspaces based on config (hide_empty, monitor_exclusive, etc.)."""
        if not self._hyprland_ipc.workspaces:
            return []
        
        workspaces = self._hyprland_ipc.workspaces
        
        if self.config.monitor_exclusive and self._hyprland_ipc.current_monitor:
            # Filter by current monitor
            workspaces = [ws for ws in workspaces if ws.get("monitor") == self._hyprland_ipc.current_monitor]
        
        if self.config.hide_empty_workspaces:
            workspaces = [ws for ws in workspaces if ws.get("haswindows", False) or ws.get("id") == self._curr_workspace_index]
        
        return workspaces

    def _clear_container_layout(self):
        for i in reversed(range(self._workspace_container_layout.count())):
            old_widget = self._workspace_container_layout.itemAt(i).widget()
            if old_widget:
                self._workspace_container_layout.removeWidget(old_widget)
                old_widget.setParent(None)

    def _update_button(self, workspace_btn: HyprlandWorkspaceButton, ws_data: dict = None):
        if ws_data is None:
            ws_data = next((ws for ws in self._hyprland_workspaces if ws.get("id") == workspace_btn.workspace_index), {})
        
        ws_has_windows = ws_data.get("haswindows", False)
        ws_urgent = ws_data.get("urgent", False)
        ws_name = ws_data.get("name", f"Workspace {workspace_btn.workspace_index}")

        # Determine status
        if workspace_btn.workspace_index == self._curr_workspace_index:
            status = WORKSPACE_STATUS_ACTIVE
        elif ws_urgent:
            status = WORKSPACE_STATUS_URGENT
        elif ws_has_windows:
            status = WORKSPACE_STATUS_POPULATED
        else:
            status = WORKSPACE_STATUS_EMPTY

        # Update labels
        ws_label, ws_active_label, ws_populated_label, ws_urgent_label = self._get_workspace_label(ws_name, workspace_btn.workspace_index)
        workspace_btn.default_label = ws_label
        workspace_btn.active_label = ws_active_label
        workspace_btn.populated_label = ws_populated_label
        workspace_btn.urgent_label = ws_urgent_label

        # Apply status
        workspace_btn.update_and_redraw(status)
        
        # Show/hide based on config
        if self.config.hide_empty_workspaces and status == WORKSPACE_STATUS_EMPTY:
            workspace_btn.hide()
        else:
            workspace_btn.show()
            workspace_btn.update_visible_buttons()

    def _get_workspace_label(self, ws_name: str, ws_index: int):
        label = self.config.label_workspace_btn.format(index=ws_index, name=ws_name)
        active_label = self.config.label_workspace_active_btn.format(index=ws_index, name=ws_name)
        populated_label = self.config.label_workspace_populated_btn.format(index=ws_index, name=ws_name)
        urgent_label = self.config.label_workspace_urgent_btn.format(index=ws_index, name=ws_name) if hasattr(self.config, "label_workspace_urgent_btn") else populated_label
        return label, active_label, populated_label, urgent_label

    def _try_add_workspace_button(self, ws_index: int, ws_name: str, ws_has_windows: bool, ws_urgent: bool) -> HyprlandWorkspaceButton:
        ws_label, ws_active_label, ws_populated_label, ws_urgent_label = self._get_workspace_label(ws_name, ws_index)
        workspace_btn = HyprlandWorkspaceButton(
            ws_index, ws_label, ws_active_label, ws_populated_label, ws_urgent_label, self
        )
        self._workspace_buttons.append(workspace_btn)
        self._workspace_container_layout.addWidget(workspace_btn)
        return workspace_btn


class HyprlandIPC(QWidget):
    """Hyprland IPC client using Unix socket."""
    workspace_changed = pyqtSignal(dict)
    workspaces_updated = pyqtSignal(list)
    connection_changed = pyqtSignal(bool)

    def __init__(self):
        super().__init__()
        self._socket = None
        self._connected = False
        self.workspaces = []
        self.current_monitor = None
        self._timer = QTimer()
        self._timer.timeout.connect(self._poll_events)
        self._timer.start(1000)  # Poll every second

    def connect(self):
        """Connect to Hyprland IPC socket."""
        # In a real implementation, this would connect to $XDG_RUNTIME_DIR/hypr/$HYPRLAND_INSTANCE_SIGNATURE/.socket.sock
        # For now, we'll use hyprctl as fallback
        self._connected = True
        self.connection_changed.emit(True)
        self.request_workspaces()

    def _poll_events(self):
        """Poll for workspace changes."""
        if not self._connected:
            return
        self.request_workspaces()

    def request_workspaces(self):
        """Request workspaces from Hyprland via hyprctl."""
        try:
            import subprocess
            import json
            result = subprocess.run(
                ["hyprctl", "workspaces", "-j"],
                capture_output=True,
                text=True,
                timeout=2
            )
            if result.returncode == 0:
                workspaces = json.loads(result.stdout)
                self.workspaces = workspaces
                self.workspaces_updated.emit(workspaces)
        except Exception:
            pass

    def switch_workspace(self, workspace_id: int):
        """Switch to workspace."""
        try:
            import subprocess
            subprocess.run(["hyprctl", "dispatch", "workspace", str(workspace_id)], timeout=2)
        except Exception:
            pass

    def delete_workspace(self, workspace_id: int):
        """Delete workspace."""
        try:
            import subprocess
            subprocess.run(["hyprctl", "dispatch", "workspace", "e+1"], timeout=2)
            subprocess.run(["hyprctl", "dispatch", "killactive"], timeout=2)
        except Exception:
            pass

    def create_workspace(self):
        """Create new workspace."""
        try:
            import subprocess
            subprocess.run(["hyprctl", "dispatch", "workspace", "e+1"], timeout=2)
        except Exception:
            pass