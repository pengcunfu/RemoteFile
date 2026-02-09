"""
连接管理视图
类似于向日葵/ToDesk，显示设备ID并支持连接到远程设备
"""

import uuid
import socket
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QLabel, QLineEdit, QPushButton, QTextEdit,
                             QFormLayout, QRadioButton, QMessageBox)
from PySide6.QtCore import Qt
from typing import Optional


class ConnectionView(QWidget):
    """连接管理视图"""

    def __init__(self):
        super().__init__()
        self.p2p_controller = None
        self.server_mode_active = False  # 服务端模式是否已启动

        # 生成唯一设备ID
        self.device_id = self._generate_device_id()

        # 获取本机IP地址
        self.local_ip = self._get_local_ip()

        self.init_ui()

    def _generate_device_id(self) -> str:
        """生成唯一设备ID"""
        # 使用UUID的后8位作为设备ID，更简洁
        return uuid.uuid4().hex[:8].upper()

    def _get_local_ip(self) -> str:
        """获取本机IP地址"""
        try:
            # 获取外网IP（如果有的话）
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            return local_ip
        except:
            return "127.0.0.1"

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)

        # 本机设备信息
        local_info_group = self._create_local_info_group()
        layout.addWidget(local_info_group)

        # 连接控制区域
        connect_group = self._create_connect_group()
        layout.addWidget(connect_group)

        # 连接日志
        log_group = self._create_log_group()
        layout.addWidget(log_group)

        layout.addStretch()

        self.setLayout(layout)

    def _create_local_info_group(self) -> QGroupBox:
        """创建本机信息组"""
        group = QGroupBox("本机设备信息")
        form_layout = QFormLayout()
        form_layout.setSpacing(10)

        # 设备ID（只读，可复制）
        device_id_layout = QHBoxLayout()
        self.device_id_label = QLineEdit(self.device_id)
        self.device_id_label.setReadOnly(True)
        self.device_id_label.setStyleSheet("QLineEdit { background-color: #f0f0f0; font-weight: bold; }")
        device_id_layout.addWidget(self.device_id_label)

        copy_btn = QPushButton("复制")
        copy_btn.clicked.connect(self._copy_device_id)
        device_id_layout.addWidget(copy_btn)

        form_layout.addRow("设备 ID:", device_id_layout)

        # 本机IP地址
        self.local_ip_label = QLabel(self.local_ip)
        self.local_ip_label.setStyleSheet("QLabel { color: #51CF66; font-weight: bold; }")
        form_layout.addRow("本机 IP:", self.local_ip_label)

        # 连接端口提示
        port_label = QLabel("5001 (默认)")
        form_layout.addRow("监听端口:", port_label)

        # 使用说明
        info_text = QLabel("将上述信息提供给对方，对方即可连接到此设备")
        info_text.setWordWrap(True)
        info_text.setStyleSheet("QLabel { color: #888; font-size: 9pt; padding: 5px; }")
        form_layout.addRow("", info_text)

        group.setLayout(form_layout)
        return group

    def _create_connect_group(self) -> QGroupBox:
        """创建连接组"""
        group = QGroupBox("连接到远程设备")
        layout = QVBoxLayout()
        layout.setSpacing(10)

        # 当前模式状态显示
        status_layout = QHBoxLayout()
        self.mode_status_label = QLabel("当前模式: 服务端模式（等待连接）")
        self.mode_status_label.setStyleSheet("QLabel { color: #51CF66; font-weight: bold; padding: 5px; }")
        status_layout.addWidget(self.mode_status_label)
        status_layout.addStretch()
        layout.addLayout(status_layout)

        # 说明文字
        info_label = QLabel("程序已自动启动服务端模式，等待他人连接。如需主动连接他人，请填写下方信息：")
        info_label.setWordWrap(True)
        info_label.setStyleSheet("QLabel { color: #888; font-size: 9pt; padding: 5px; }")
        layout.addWidget(info_label)

        # 表单布局
        form_layout = QFormLayout()
        form_layout.setSpacing(10)

        # 远程设备ID
        self.remote_device_id_input = QLineEdit()
        self.remote_device_id_input.setPlaceholderText("例如: A1B2C3D4")
        form_layout.addRow("远程设备 ID:", self.remote_device_id_input)

        # 远程IP地址
        self.remote_ip_input = QLineEdit()
        self.remote_ip_input.setPlaceholderText("例如: 192.168.1.100")
        form_layout.addRow("远程 IP 地址:", self.remote_ip_input)

        # 远程端口
        self.remote_port_input = QLineEdit()
        self.remote_port_input.setPlaceholderText("例如: 5001")
        self.remote_port_input.setText("5001")
        form_layout.addRow("远程端口:", self.remote_port_input)

        # 中继服务器配置（可选）
        self.use_relay_checkbox = QRadioButton("使用中继服务器（内网穿透）")
        self.use_relay_checkbox.setChecked(False)
        form_layout.addRow("", self.use_relay_checkbox)

        # 中继服务器地址
        relay_layout = QHBoxLayout()
        self.relay_host_input = QLineEdit()
        self.relay_host_input.setPlaceholderText("中继服务器地址")
        self.relay_host_input.setEnabled(False)
        relay_layout.addWidget(self.relay_host_input)

        self.relay_port_input = QLineEdit()
        self.relay_port_input.setPlaceholderText("端口")
        self.relay_port_input.setText("5000")
        self.relay_port_input.setMaximumWidth(80)
        self.relay_port_input.setEnabled(False)
        relay_layout.addWidget(self.relay_port_input)

        form_layout.addRow("", relay_layout)

        # 连接中继服务器配置
        self.use_ssh_deploy_checkbox = QRadioButton("通过 SSH 自动部署中继服务器")
        self.use_ssh_deploy_checkbox.setChecked(False)
        self.use_ssh_deploy_checkbox.setEnabled(False)
        form_layout.addRow("", self.use_ssh_deploy_checkbox)

        # SSH配置
        ssh_form_layout = QFormLayout()
        ssh_form_layout.setSpacing(8)

        self.ssh_host_input = QLineEdit()
        self.ssh_host_input.setPlaceholderText("SSH 主机")
        self.ssh_host_input.setEnabled(False)
        ssh_form_layout.addRow("SSH 主机:", self.ssh_host_input)

        self.ssh_user_input = QLineEdit()
        self.ssh_user_input.setPlaceholderText("SSH 用户名")
        self.ssh_user_input.setEnabled(False)
        ssh_form_layout.addRow("SSH 用户名:", self.ssh_user_input)

        self.ssh_password_input = QLineEdit()
        self.ssh_password_input.setPlaceholderText("SSH 密码")
        self.ssh_password_input.setEchoMode(QLineEdit.Password)
        self.ssh_password_input.setEnabled(False)
        ssh_form_layout.addRow("SSH 密码:", self.ssh_password_input)

        form_layout.addRow("", ssh_form_layout)

        layout.addLayout(form_layout)

        # 控制按钮
        btn_layout = QHBoxLayout()

        self.connect_btn = QPushButton("连接到远程设备")
        self.connect_btn.clicked.connect(self._on_connect_clicked)
        btn_layout.addWidget(self.connect_btn)

        self.disconnect_btn = QPushButton("断开连接并恢复等待")
        self.disconnect_btn.clicked.connect(self._on_disconnect_clicked)
        self.disconnect_btn.setEnabled(False)
        btn_layout.addWidget(self.disconnect_btn)

        layout.addLayout(btn_layout)

        # 连接复选框状态变化
        self.use_relay_checkbox.toggled.connect(self._on_relay_toggled)
        self.use_ssh_deploy_checkbox.toggled.connect(self._on_ssh_deploy_toggled)

        group.setLayout(layout)
        return group

    def _create_log_group(self) -> QGroupBox:
        """创建日志组"""
        group = QGroupBox("连接日志")
        layout = QVBoxLayout()

        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMaximumHeight(150)

        layout.addWidget(self.log_output)

        # 清空按钮
        btn_layout = QHBoxLayout()
        clear_btn = QPushButton("清空日志")
        clear_btn.clicked.connect(self._clear_log)
        btn_layout.addWidget(clear_btn)
        btn_layout.addStretch()

        layout.addLayout(btn_layout)

        group.setLayout(layout)
        return group

    def _on_relay_toggled(self, checked: bool):
        """中继服务器复选框切换"""
        self.relay_host_input.setEnabled(checked)
        self.relay_port_input.setEnabled(checked)
        self.use_ssh_deploy_checkbox.setEnabled(checked)

    def _on_ssh_deploy_toggled(self, checked: bool):
        """SSH部署复选框切换"""
        self.ssh_host_input.setEnabled(checked)
        self.ssh_user_input.setEnabled(checked)
        self.ssh_password_input.setEnabled(checked)

    def _copy_device_id(self):
        """复制设备ID"""
        from PySide6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(self.device_id)
        QMessageBox.information(self, "成功", f"设备 ID 已复制到剪贴板\n\n{self.device_id}")

    def _on_connect_clicked(self):
        """连接按钮点击 - 作为客户端连接到远程设备"""
        if not self.p2p_controller:
            QMessageBox.warning(self, "错误", "P2P 控制器未初始化")
            return

        # 如果服务端模式正在运行，先停止
        if self.server_mode_active and self.p2p_controller.server:
            self.add_log("停止服务端模式，切换到客户端模式...")
            self.p2p_controller.server.stop()
            self.p2p_controller.server = None
            self.server_mode_active = False

        # 获取远程设备信息
        remote_device_id = self.remote_device_id_input.text().strip()
        remote_ip = self.remote_ip_input.text().strip()
        remote_port = self.remote_port_input.text().strip()

        if not all([remote_device_id, remote_ip, remote_port]):
            QMessageBox.warning(self, "错误", "请填写完整的远程设备信息")
            return

        try:
            remote_port = int(remote_port)
        except ValueError:
            QMessageBox.warning(self, "错误", "端口必须是数字")
            return

        # 检查是否使用中继服务器
        use_relay = self.use_relay_checkbox.isChecked()
        use_ssh_deploy = self.use_ssh_deploy_checkbox.isChecked()

        relay_host = None
        relay_port = 5000
        ssh_host = None
        ssh_username = None
        ssh_password = None

        if use_relay:
            relay_host = self.relay_host_input.text().strip()
            relay_port = int(self.relay_port_input.text().strip() or "5000")

            if use_ssh_deploy:
                ssh_host = self.ssh_host_input.text().strip()
                ssh_username = self.ssh_user_input.text().strip()
                ssh_password = self.ssh_password_input.text()

                if not all([ssh_host, ssh_username, ssh_password]):
                    QMessageBox.warning(self, "错误", "请填写完整的 SSH 连接信息")
                    return

        # 执行连接（客户端模式）
        self.add_log(f"切换到客户端模式，连接到远程设备: {remote_device_id} ({remote_ip}:{remote_port})...")
        self.mode_status_label.setText("当前模式: 客户端模式（主动连接）")
        self.mode_status_label.setStyleSheet("QLabel { color: #339AF0; font-weight: bold; padding: 5px; }")

        success = self.p2p_controller.connect_as_client(
            peer_id=remote_device_id,
            target_ip=remote_ip,
            target_port=remote_port,
            relay_host=relay_host,
            relay_port=relay_port,
            use_ssh_deploy=use_ssh_deploy,
            ssh_host=ssh_host,
            ssh_username=ssh_username,
            ssh_password=ssh_password
        )

        if success:
            self.add_log("✓ 连接成功!")
            self.connect_btn.setEnabled(False)
            self.disconnect_btn.setEnabled(True)
        else:
            self.add_log("✗ 连接失败")
            # 连接失败后重新启动服务端模式
            self._start_server_mode()
            QMessageBox.warning(self, "连接失败", "无法连接到远程设备，请检查网络和配置")

    def _on_disconnect_clicked(self):
        """断开连接"""
        if self.p2p_controller:
            self.p2p_controller.disconnect()
            self.add_log("已断开连接")
            self.connect_btn.setEnabled(True)
            self.disconnect_btn.setEnabled(False)

            # 断开后重新启动服务端模式
            self._start_server_mode()

    def _start_server_mode(self):
        """启动服务端模式"""
        if not self.p2p_controller:
            return

        self.add_log("启动服务端模式，等待远程设备连接...")
        self.mode_status_label.setText("当前模式: 服务端模式（等待连接）")
        self.mode_status_label.setStyleSheet("QLabel { color: #51CF66; font-weight: bold; padding: 5px; }")

        success = self.p2p_controller.connect_as_server(
            serving_directory=".",
            port=5001
        )

        if success:
            self.add_log("✓ 服务端已启动，等待连接...")
            self.server_mode_active = True
        else:
            self.add_log("✗ 服务端启动失败")
            self.server_mode_active = False

    def add_log(self, message: str):
        """添加日志"""
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_output.append(f"[{timestamp}] {message}")

    def _clear_log(self):
        """清空日志"""
        self.log_output.clear()

    def set_p2p_controller(self, controller):
        """设置 P2P 控制器"""
        self.p2p_controller = controller
        if controller and controller.on_log:
            # 将日志输出到控制器
            original_log = controller.on_log
            def log_to_both(msg):
                self.add_log(msg)
                original_log(msg)
            controller.on_log = log_to_both

        # 自动启动服务端模式
        self._start_server_mode()
