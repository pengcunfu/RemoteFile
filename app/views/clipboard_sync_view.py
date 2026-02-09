"""
剪贴板同步视图
实现两台电脑之间的剪贴板实时同步
"""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QLabel, QPushButton, QTextEdit, QCheckBox)
from PySide6.QtCore import QThread, Signal


class ClipboardSyncThread(QThread):
    """剪贴板同步线程"""
    data_received = Signal(bytes)

    def __init__(self, p2p_controller):
        super().__init__()
        self.p2p_controller = p2p_controller
        self.running = False
        self.last_clipboard = ""

    def run(self):
        """运行同步循环"""
        self.running = True
        while self.running:
            try:
                # 这里可以添加从远程接收剪贴板数据的逻辑
                self.msleep(500)  # 每500ms检查一次
            except Exception as e:
                print(f"剪贴板同步错误: {e}")

    def stop(self):
        """停止同步"""
        self.running = False


class ClipboardSyncView(QWidget):
    """剪贴板同步视图"""

    def __init__(self):
        super().__init__()
        self.p2p_controller = None
        self.sync_thread = None
        self.sync_enabled = False

        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)

        # 连接状态
        status_group = self._create_status_group()
        layout.addWidget(status_group)

        # 同步控制
        control_group = self._create_control_group()
        layout.addWidget(control_group)

        # 当前剪贴板内容
        content_group = self._create_content_group()
        layout.addWidget(content_group)

        # 同步历史
        history_group = self._create_history_group()
        layout.addWidget(history_group)

        self.setLayout(layout)

    def _create_status_group(self) -> QGroupBox:
        """创建状态显示组"""
        group = QGroupBox("连接状态")
        layout = QVBoxLayout()

        self.status_label = QLabel("未连接到任何对等端")
        self.status_label.setStyleSheet("QLabel { color: #FF6B6B; font-size: 12pt; }")
        layout.addWidget(self.status_label)

        self.peer_info_label = QLabel("")
        self.peer_info_label.setVisible(False)
        layout.addWidget(self.peer_info_label)

        group.setLayout(layout)
        return group

    def _create_control_group(self) -> QGroupBox:
        """创建控制组"""
        group = QGroupBox("同步控制")
        layout = QVBoxLayout()

        # 自动同步开关
        self.auto_sync_checkbox = QCheckBox("启用自动剪贴板同步")
        self.auto_sync_checkbox.setChecked(False)
        self.auto_sync_checkbox.toggled.connect(self._on_auto_sync_toggled)
        layout.addWidget(self.auto_sync_checkbox)

        # 说明文字
        info_label = QLabel("启用后，当一端复制内容时，另一端的剪贴板会自动更新")
        info_label.setWordWrap(True)
        info_label.setStyleSheet("QLabel { color: #888; font-size: 9pt; }")
        layout.addWidget(info_label)

        # 手动同步按钮
        btn_layout = QHBoxLayout()

        self.sync_now_btn = QPushButton("立即同步当前剪贴板")
        self.sync_now_btn.clicked.connect(self._on_sync_now)
        self.sync_now_btn.setEnabled(False)
        btn_layout.addWidget(self.sync_now_btn)

        layout.addLayout(btn_layout)

        group.setLayout(layout)
        return group

    def _create_content_group(self) -> QGroupBox:
        """创建内容显示组"""
        group = QGroupBox("当前剪贴板内容")
        layout = QVBoxLayout()

        self.content_preview = QTextEdit()
        self.content_preview.setReadOnly(True)
        self.content_preview.setMaximumHeight(100)
        self.content_preview.setPlaceholderText("剪贴板为空...")
        layout.addWidget(self.content_preview)

        # 更新按钮
        update_btn_layout = QHBoxLayout()
        self.update_preview_btn = QPushButton("刷新预览")
        self.update_preview_btn.clicked.connect(self._update_preview)
        update_btn_layout.addWidget(self.update_preview_btn)
        update_btn_layout.addStretch()
        layout.addLayout(update_btn_layout)

        group.setLayout(layout)
        return group

    def _create_history_group(self) -> QGroupBox:
        """创建历史记录组"""
        group = QGroupBox("同步历史")
        layout = QVBoxLayout()

        self.history_text = QTextEdit()
        self.history_text.setReadOnly(True)
        self.history_text.setMaximumHeight(150)
        layout.addWidget(self.history_text)

        # 控制按钮
        btn_layout = QHBoxLayout()

        self.clear_history_btn = QPushButton("清空历史")
        self.clear_history_btn.clicked.connect(self._on_clear_history)
        btn_layout.addWidget(self.clear_history_btn)

        btn_layout.addStretch()

        layout.addLayout(btn_layout)

        group.setLayout(layout)
        return group

    def set_p2p_controller(self, controller):
        """设置 P2P 控制器"""
        self.p2p_controller = controller
        self.sync_thread = ClipboardSyncThread(controller)

        # 设置剪贴板接收回调
        if controller:
            controller.on_clipboard_received = self.receive_clipboard_data

    def set_connected(self, connected: bool, peer_id: str = ""):
        """设置连接状态"""
        if connected:
            self.status_label.setText(f"已连接到: {peer_id}")
            self.status_label.setStyleSheet("QLabel { color: #51CF66; font-size: 12pt; }")
            self.peer_info_label.setText(f"对等端 ID: {peer_id}")
            self.peer_info_label.setVisible(True)
            self.sync_now_btn.setEnabled(True)
        else:
            self.status_label.setText("未连接到任何对等端")
            self.status_label.setStyleSheet("QLabel { color: #FF6B6B; font-size: 12pt; }")
            self.peer_info_label.setVisible(False)
            self.sync_now_btn.setEnabled(False)
            self._stop_sync()

    def _on_auto_sync_toggled(self, checked: bool):
        """自动同步开关切换"""
        if checked:
            if self.p2p_controller:
                self._start_sync()
        else:
            self._stop_sync()

    def _start_sync(self):
        """启动同步"""
        if not self.sync_enabled:
            self.sync_enabled = True
            self.add_history("已启用自动剪贴板同步")

    def _stop_sync(self):
        """停止同步"""
        if self.sync_enabled:
            self.sync_enabled = False
            if self.sync_thread:
                self.sync_thread.stop()
            self.add_history("已停止自动剪贴板同步")

    def _on_sync_now(self):
        """立即同步"""
        import PySide6.QtWidgets as QtWidgets
        clipboard = QtWidgets.QApplication.clipboard()
        text = clipboard.text()

        if text:
            self.add_history(f"手动同步: {text[:50]}{'...' if len(text) > 50 else ''}")
            # 这里添加通过 P2P 发送剪贴板内容的逻辑
            if self.p2p_controller:
                self._send_clipboard_data(text)
        else:
            self.add_history("剪贴板为空，无法同步")

    def _send_clipboard_data(self, text: str):
        """发送剪贴板数据"""
        if self.p2p_controller and self.p2p_controller.client:
            # 通过 P2P 客户端发送剪贴板数据
            success = self.p2p_controller.client.send_clipboard_data(text)
            if success:
                self.add_history(f"→ 发送剪贴板数据 ({len(text)} 字节)")
            else:
                self.add_history("✗ 发送剪贴板数据失败")
        else:
            self.add_history("✗ 未连接到 P2P 对等端")

    def _update_preview(self):
        """更新预览"""
        import PySide6.QtWidgets as QtWidgets
        clipboard = QtWidgets.QApplication.clipboard()
        text = clipboard.text()

        if text:
            self.content_preview.setPlainText(text)
        else:
            self.content_preview.setPlainText("")
            self.content_preview.setPlaceholderText("剪贴板为空...")

    def _on_clear_history(self):
        """清空历史"""
        self.history_text.clear()

    def add_history(self, message: str):
        """添加历史记录"""
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.history_text.append(f"[{timestamp}] {message}")

    def receive_clipboard_data(self, data: str):
        """接收剪贴板数据"""
        import PySide6.QtWidgets as QtWidgets
        clipboard = QtWidgets.QApplication.clipboard()
        clipboard.setText(data)

        self.content_preview.setPlainText(data)
        self.add_history(f"← 接收到剪贴板数据: {data[:50]}{'...' if len(data) > 50 else ''}")
