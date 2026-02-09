from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QGroupBox, QFormLayout)
from PySide6.QtCore import Qt


class ConnectDialog(QDialog):
    """服务器连接对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("连接服务器")
        self.setModal(True)
        self.setMinimumWidth(400)

        # 连接信息
        self.connection_info = {}

        self._init_ui()

    def _init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setSpacing(15)

        # 服务器配置组
        config_group = QGroupBox("服务器配置")
        config_layout = QFormLayout()
        config_layout.setSpacing(10)

        # IP地址
        self.ip_input = QLineEdit()
        self.ip_input.setPlaceholderText("例如: 192.168.1.100")
        self.ip_input.setText("115.190.251.253")
        config_layout.addRow("服务器IP:", self.ip_input)

        # 用户名
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("例如: root")
        self.user_input.setText("root")
        config_layout.addRow("用户名:", self.user_input)

        # 密码
        self.pwd_input = QLineEdit()
        self.pwd_input.setPlaceholderText("请输入密码")
        self.pwd_input.setEchoMode(QLineEdit.Password)
        self.pwd_input.setText("Bing2003")
        config_layout.addRow("密码:", self.pwd_input)

        # 临时目录
        self.temp_dir_input = QLineEdit()
        self.temp_dir_input.setPlaceholderText("例如: /root/temp")
        self.temp_dir_input.setText("/root/temp")
        config_layout.addRow("临时目录:", self.temp_dir_input)

        config_group.setLayout(config_layout)
        layout.addWidget(config_group)

        # 按钮区域
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)

        self.connect_btn = QPushButton("连接")
        self.connect_btn.setDefault(True)
        self.connect_btn.clicked.connect(self.accept)

        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)

        button_layout.addStretch()
        button_layout.addWidget(self.connect_btn)
        button_layout.addWidget(self.cancel_btn)

        layout.addLayout(button_layout)

        self.setLayout(layout)

    def get_connection_info(self):
        """获取连接信息"""
        return {
            'host': self.ip_input.text(),
            'username': self.user_input.text(),
            'password': self.pwd_input.text(),
            'base_dir': self.temp_dir_input.text() or "/root/temp"
        }

    def accept(self):
        """接受对话框，验证输入"""
        # 验证必填字段
        if not self.ip_input.text():
            self.ip_input.setFocus()
            return

        if not self.user_input.text():
            self.user_input.setFocus()
            return

        if not self.pwd_input.text():
            self.pwd_input.setFocus()
            return

        # 保存连接信息
        self.connection_info = self.get_connection_info()

        # 调用父类的accept关闭对话框
        super().accept()
