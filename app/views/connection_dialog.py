"""
连接对话框
类似于向日葵/ToDesk，显示设备ID并支持连接到远程设备
程序启动时显示此对话框，连接成功后关闭并进入主窗口
"""

import uuid
import socket
import json
import os
import struct
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QLabel, QLineEdit, QPushButton,
                             QFormLayout, QMessageBox, QInputDialog)
from PySide6.QtCore import Qt
from typing import Optional


class ConnectionDialog(QDialog):
    """连接对话框"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.p2p_controller = None
        self.server_mode_active = False  # 服务端模式是否已启动
        self.main_window = None  # 主窗口引用
        self.connection_successful = False  # 连接是否成功

        # 生成唯一设备ID
        self.device_id = self._generate_device_id()

        # 获取本机IP地址
        self.local_ip = self._get_local_ip()

        # 设备地址缓存 {device_id: (ip, port)}
        self.device_cache = self._load_device_cache()

        # 设置对话框属性
        self._setup_dialog()

        self.init_ui()

    def _setup_dialog(self):
        """设置对话框属性"""
        self.setModal(True)
        self.setWindowTitle("远程文件管理器 - 连接")
        self.setMinimumSize(600, 500)
        self.resize(600, 500)

        # 设置对话框关闭按钮为"退出"
        self.setWindowFlags(
            self.windowFlags() & ~Qt.WindowType.WindowCloseButtonHint
        )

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

    def _get_cache_file_path(self) -> str:
        """获取缓存文件路径"""
        # 使用项目resources目录
        project_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        cache_dir = os.path.join(project_dir, "resources")
        os.makedirs(cache_dir, exist_ok=True)
        return os.path.join(cache_dir, "device_cache.json")

    def _load_device_cache(self) -> dict:
        """加载设备缓存"""
        try:
            cache_file = self._get_cache_file_path()
            if os.path.exists(cache_file):
                with open(cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"加载设备缓存失败: {e}")
        return {}

    def _save_device_cache(self):
        """保存设备缓存"""
        try:
            cache_file = self._get_cache_file_path()
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.device_cache, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存设备缓存失败: {e}")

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

        # 底部按钮
        bottom_layout = QHBoxLayout()
        bottom_layout.addStretch()

        self.exit_btn = QPushButton("退出程序")
        self.exit_btn.setMinimumWidth(100)
        self.exit_btn.clicked.connect(self._on_exit_clicked)
        bottom_layout.addWidget(self.exit_btn)

        layout.addLayout(bottom_layout)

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
        info_label = QLabel("程序已自动启动服务端模式（监听端口 5001），等待他人连接。\n\n如需主动连接他人，请输入对方的设备 ID 和 IP 地址：")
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

        group.setLayout(layout)
        return group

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

        # 获取远程设备ID
        remote_device_id = self.remote_device_id_input.text().strip()

        if not remote_device_id:
            QMessageBox.warning(self, "错误", "请输入远程设备 ID")
            return

        # 检查是否启用了中继服务器
        relay_host = None
        relay_port = 5000

        if self.p2p_controller.relay_server:
            relay_host, relay_port = self.p2p_controller.relay_server
            self.add_log(f"使用已部署的中继服务器: {relay_host}:{relay_port}")
            # 使用中继服务器时，尝试查询设备IP
            remote_ip = self._query_device_from_relay(remote_device_id, relay_host, relay_port)
            if not remote_ip:
                QMessageBox.warning(
                    self,
                    "设备未找到",
                    f"无法在中继服务器上找到设备 {remote_device_id}\n\n"
                    f"请确保：\n"
                    f"1. 对方设备已在线\n"
                    f"2. 对方设备也使用了相同的中继服务器\n"
                    f"或者直接输入对方设备的IP地址"
                )
                # 让用户手动输入IP
                ip, ok = QInputDialog.getText(
                    self,
                    f"连接到设备 {remote_device_id}",
                    "请输入该设备的 IP 地址：",
                    text=""
                )
                if not ok or not ip.strip():
                    return
                remote_ip = ip.strip()
        else:
            # 没有中继服务器，检查缓存或让用户输入IP
            if remote_device_id in self.device_cache:
                remote_ip = self.device_cache[remote_device_id]['ip']
                remote_port = self.device_cache[remote_device_id].get('port', 5001)
                self.add_log(f"从缓存获取设备信息: {remote_device_id} -> {remote_ip}:{remote_port}")
            else:
                # 弹出对话框让用户输入IP地址
                ip, ok = QInputDialog.getText(
                    self,
                    f"连接到设备 {remote_device_id}",
                    "请输入该设备的 IP 地址：\n(此信息将被保存，下次无需输入)",
                    text=""
                )

                if not ok or not ip.strip():
                    return

                remote_ip = ip.strip()

                # 保存到缓存
                self.device_cache[remote_device_id] = {'ip': remote_ip, 'port': 5001}
                self._save_device_cache()
                self.add_log(f"保存设备信息: {remote_device_id} -> {remote_ip}:5001")

        remote_port = 5001

        # 如果服务端模式正在运行，先停止
        if self.server_mode_active and self.p2p_controller.server:
            self.add_log("停止服务端模式，切换到客户端模式...")
            self.p2p_controller.server.stop()
            self.p2p_controller.server = None
            self.server_mode_active = False

        # 执行连接（客户端模式）
        self.add_log(f"切换到客户端模式，连接到远程设备: {remote_device_id} ({remote_ip}:{remote_port})...")
        self.mode_status_label.setText("当前模式: 客户端模式（主动连接）")
        self.mode_status_label.setStyleSheet("QLabel { color: #339AF0; font-weight: bold; padding: 5px; }")

        success = self.p2p_controller.connect_as_client(
            peer_id=remote_device_id,
            target_ip=remote_ip,
            target_port=remote_port,
            relay_host=relay_host,
            relay_port=relay_port
        )

        if success:
            self.add_log("✓ 连接成功!")
            self.connect_btn.setEnabled(False)
            self.disconnect_btn.setEnabled(True)
            self.connection_successful = True

            # 通知主窗口更新连接状态
            if self.main_window:
                self.main_window._update_connection_status(True, self.p2p_controller.client)

            # 连接成功后，关闭对话框并进入主窗口
            self.add_log("连接成功，正在进入主窗口...")
            self.accept()
        else:
            self.add_log("✗ 连接失败")
            # 连接失败时，从缓存中移除该设备
            if remote_device_id in self.device_cache:
                del self.device_cache[remote_device_id]
                self._save_device_cache()

            QMessageBox.warning(
                self,
                "连接失败",
                f"无法连接到设备 {remote_device_id}\n\n"
                f"请检查：\n"
                f"1. 设备是否在线\n"
                f"2. IP地址是否正确\n"
                f"3. 网络连接是否正常"
            )

            # 连接失败后重新启动服务端模式
            self._start_server_mode()

    def _query_device_from_relay(self, device_id: str, relay_host: str, relay_port: int) -> Optional[str]:
        """从中继服务器查询设备IP地址"""
        try:
            import socket

            # 创建UDP socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(5)

            # 发送查询消息
            query_msg = {
                "type": "QUERY",
                "device_id": device_id
            }

            msg_json = json.dumps(query_msg).encode('utf-8')
            msg_bytes = struct.pack('!I', len(msg_json)) + msg_json

            sock.sendto(msg_bytes, (relay_host, relay_port))
            self.add_log(f"向中继服务器查询设备: {device_id}")

            # 等待响应
            try:
                data, _ = sock.recvfrom(65536)
                if len(data) >= 4:
                    length = struct.unpack('!I', data[:4])[0]
                    response = json.loads(data[4:4+length].decode('utf-8'))

                    if response.get("type") == "QUERY_RESPONSE":
                        data = response.get("data", {})
                        if data.get("found"):
                            ip = data.get("ip")
                            port = data.get("port", 5001)
                            self.add_log(f"找到设备: {device_id} -> {ip}:{port}")
                            return ip
                        else:
                            self.add_log(f"中继服务器上未找到设备: {device_id}")
                            return None
            except socket.timeout:
                self.add_log("查询中继服务器超时")
                return None

            sock.close()
        except Exception as e:
            self.add_log(f"查询设备失败: {e}")

        return None

    def _on_disconnect_clicked(self):
        """断开连接"""
        if self.p2p_controller:
            self.p2p_controller.disconnect()
            self.add_log("已断开连接")
            self.connect_btn.setEnabled(True)
            self.disconnect_btn.setEnabled(False)
            self.connection_successful = False

            # 通知主窗口更新连接状态
            if self.main_window:
                self.main_window._update_connection_status(False)

            # 断开后重新启动服务端模式
            self._start_server_mode()

    def _on_exit_clicked(self):
        """退出按钮点击"""
        # 如果有连接，先断开
        if self.p2p_controller:
            self.p2p_controller.disconnect()
        self.reject()

    def _start_server_mode(self):
        """启动服务端模式"""
        if not self.p2p_controller:
            return

        self.add_log("启动服务端模式，等待远程设备连接...")
        self.mode_status_label.setText("当前模式: 服务端模式（等待连接）")
        self.mode_status_label.setStyleSheet("QLabel { color: #51CF66; font-weight: bold; padding: 5px; }")

        success = self.p2p_controller.connect_as_server(
            serving_directory=".",
            port=5001,
            device_id=self.device_id  # 传递设备ID，用于中继服务器注册
        )

        if success:
            self.add_log("✓ 服务端已启动，等待连接...")
            self.server_mode_active = True
        else:
            self.add_log("✗ 服务端启动失败")
            self.server_mode_active = False

    def add_log(self, message: str):
        """添加日志 - 输出到控制台"""
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        # 处理Windows GBK编码问题
        safe_message = message.encode('gbk', errors='ignore').decode('gbk')
        print(f"[{timestamp}] {safe_message}")

    def set_p2p_controller(self, controller):
        """设置 P2P 控制器"""
        self.p2p_controller = controller

        # 自动启动服务端模式
        self._start_server_mode()
