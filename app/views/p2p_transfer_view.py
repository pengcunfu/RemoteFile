"""
P2P 文件传输视图
支持 P2P 直连和中继服务器模式的文件传输
"""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QLabel, QLineEdit, QPushButton, QTextEdit,
                             QFormLayout, QTableWidget, QTableWidgetItem,
                             QHeaderView, QMessageBox, QFileDialog,
                             QProgressBar, QComboBox)
from PySide6.QtCore import Qt, QThread
from typing import Optional
from ..controllers.p2p_controller import P2PController


class P2PTransferView(QWidget):
    """P2P 文件传输视图"""

    def __init__(self):
        super().__init__()
        self.p2p_controller = P2PController()
        self.p2p_controller.on_log = self.add_log

        # 连接状态
        self.is_connected = False
        self.is_server_mode = False

        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)

        # 连接模式选择
        mode_group = self._create_mode_group()
        layout.addWidget(mode_group)

        # 连接配置区域
        config_group = self._create_config_group()
        layout.addWidget(config_group)

        # 连接控制按钮
        control_layout = self._create_control_layout()
        layout.addLayout(control_layout)

        # 文件传输区域
        transfer_group = self._create_transfer_group()
        layout.addWidget(transfer_group)

        # 日志输出区域
        log_group = self._create_log_group()
        layout.addWidget(log_group)

        self.setLayout(layout)

    def _create_mode_group(self) -> QGroupBox:
        """创建连接模式组"""
        group = QGroupBox("连接模式")
        layout = QHBoxLayout()

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["客户端模式 - 连接到其他节点", "服务端模式 - 等待其他节点连接"])
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        layout.addWidget(self.mode_combo)

        group.setLayout(layout)
        return group

    def _create_config_group(self) -> QGroupBox:
        """创建配置组"""
        group = QGroupBox("连接配置")
        form_layout = QFormLayout()
        form_layout.setSpacing(10)

        # 对等端 ID
        self.peer_id_input = QLineEdit()
        self.peer_id_input.setPlaceholderText("例如: office-computer")
        self.peer_id_input.setText("office-computer")
        form_layout.addRow("对等端 ID:", self.peer_id_input)

        # 目标 IP/端口
        self.target_ip_input = QLineEdit()
        self.target_ip_input.setPlaceholderText("例如: 8.155.40.179")
        self.target_ip_input.setText("115.190.251.253")
        form_layout.addRow("目标 IP:", self.target_ip_input)

        self.target_port_input = QLineEdit()
        self.target_port_input.setPlaceholderText("例如: 5001")
        self.target_port_input.setText("5001")
        form_layout.addRow("目标端口:", self.target_port_input)

        # 中继服务器配置（可选）
        self.use_relay_checkbox = QPushButton("使用中继服务器")
        self.use_relay_checkbox.setCheckable(True)
        self.use_relay_checkbox.clicked.connect(self._toggle_relay_config)
        form_layout.addRow("", self.use_relay_checkbox)

        # 中继服务器配置（默认隐藏）
        self.relay_config_widget = QWidget()
        relay_layout = QFormLayout()
        relay_layout.setContentsMargins(0, 0, 0, 0)

        self.relay_host_input = QLineEdit()
        self.relay_host_input.setPlaceholderText("例如: 8.155.40.179")
        self.relay_host_input.setText("115.190.251.253")
        relay_layout.addRow("中继服务器 IP:", self.relay_host_input)

        self.relay_port_input = QLineEdit()
        self.relay_port_input.setPlaceholderText("例如: 5000")
        self.relay_port_input.setText("5000")
        relay_layout.addRow("中继服务器端口:", self.relay_port_input)

        self.deploy_relay_checkbox = QPushButton("自动部署中继服务器")
        self.deploy_relay_checkbox.setCheckable(True)
        relay_layout.addRow("", self.deploy_relay_checkbox)

        # SSH 配置（用于部署中继）
        self.ssh_host_input = QLineEdit()
        self.ssh_host_input.setText("115.190.251.253")
        relay_layout.addRow("SSH 主机:", self.ssh_host_input)

        self.ssh_user_input = QLineEdit()
        self.ssh_user_input.setText("root")
        relay_layout.addRow("SSH 用户名:", self.ssh_user_input)

        self.ssh_password_input = QLineEdit()
        self.ssh_password_input.setEchoMode(QLineEdit.Password)
        self.ssh_password_input.setText("Bing2003")
        relay_layout.addRow("SSH 密码:", self.ssh_password_input)

        self.relay_config_widget.setLayout(relay_layout)
        self.relay_config_widget.setVisible(False)
        form_layout.addRow(self.relay_config_widget)

        # 服务目录（仅服务端模式）
        self.serving_dir_input = QLineEdit()
        self.serving_dir_input.setPlaceholderText("例如: /path/to/share")
        self.serving_dir_input.setText(".")
        form_layout.addRow("服务目录:", self.serving_dir_input)

        group.setLayout(form_layout)
        return group

    def _create_control_layout(self) -> QHBoxLayout:
        """创建控制按钮布局"""
        layout = QHBoxLayout()
        layout.setSpacing(10)

        # 连接/启动按钮
        self.connect_btn = QPushButton("连接")
        self.connect_btn.clicked.connect(self._on_connect_clicked)
        layout.addWidget(self.connect_btn)

        # 断开按钮
        self.disconnect_btn = QPushButton("断开连接")
        self.disconnect_btn.clicked.connect(self._on_disconnect_clicked)
        self.disconnect_btn.setEnabled(False)
        layout.addWidget(self.disconnect_btn)

        # 部署中继服务器按钮
        self.deploy_only_btn = QPushButton("仅部署中继服务器")
        self.deploy_only_btn.clicked.connect(self._on_deploy_only_clicked)
        layout.addWidget(self.deploy_only_btn)

        # 停止中继服务器按钮
        self.stop_relay_btn = QPushButton("停止中继服务器")
        self.stop_relay_btn.clicked.connect(self._on_stop_relay_clicked)
        layout.addWidget(self.stop_relay_btn)

        layout.addStretch()

        return layout

    def _create_transfer_group(self) -> QGroupBox:
        """创建文件传输组"""
        group = QGroupBox("文件传输")
        layout = QVBoxLayout()

        # 文件选择和传输按钮
        file_layout = QHBoxLayout()

        self.local_file_input = QLineEdit()
        self.local_file_input.setPlaceholderText("选择本地文件")
        self.local_file_input.setReadOnly(True)
        file_layout.addWidget(self.local_file_input)

        self.browse_btn = QPushButton("浏览...")
        self.browse_btn.clicked.connect(self._on_browse_clicked)
        file_layout.addWidget(self.browse_btn)

        self.upload_btn = QPushButton("上传")
        self.upload_btn.clicked.connect(self._on_upload_clicked)
        self.upload_btn.setEnabled(False)
        file_layout.addWidget(self.upload_btn)

        layout.addLayout(file_layout)

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # 远程文件列表
        list_layout = QHBoxLayout()

        self.remote_file_list = QTableWidget()
        self.remote_file_list.setColumnCount(3)
        self.remote_file_list.setHorizontalHeaderLabels(["文件名", "大小", "类型"])
        self.remote_file_list.horizontalHeader().setStretchLastSection(True)
        self.remote_file_list.setSelectionBehavior(QTableWidget.SelectRows)
        self.remote_file_list.setEditTriggers(QTableWidget.NoEditTriggers)
        self.remote_file_list.doubleClicked.connect(self._on_download_requested)
        list_layout.addWidget(self.remote_file_list)

        layout.addLayout(list_layout)

        group.setLayout(layout)
        return group

    def _create_log_group(self) -> QGroupBox:
        """创建日志组"""
        group = QGroupBox("日志输出")
        layout = QVBoxLayout()

        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMaximumHeight(150)

        layout.addWidget(self.log_output)
        group.setLayout(layout)
        return group

    def _on_mode_changed(self, index: int):
        """模式改变事件"""
        if index == 0:  # 客户端模式
            self.target_ip_input.setEnabled(True)
            self.target_port_input.setEnabled(True)
            self.serving_dir_input.setEnabled(False)
            self.connect_btn.setText("连接")
        else:  # 服务端模式
            self.target_ip_input.setEnabled(False)
            self.target_port_input.setEnabled(False)
            self.serving_dir_input.setEnabled(True)
            self.connect_btn.setText("启动服务")

    def _toggle_relay_config(self):
        """切换中继配置显示"""
        is_checked = self.use_relay_checkbox.isChecked()
        self.relay_config_widget.setVisible(is_checked)

    def _on_connect_clicked(self):
        """连接按钮点击事件"""
        mode = self.mode_combo.currentIndex()

        if mode == 0:  # 客户端模式
            self._connect_as_client()
        else:  # 服务端模式
            self._connect_as_server()

    def _connect_as_client(self):
        """以客户端模式连接"""
        peer_id = self.peer_id_input.text()
        target_ip = self.target_ip_input.text()
        target_port = int(self.target_port_input.text() or "5001")

        use_relay = self.use_relay_checkbox.isChecked()
        relay_host = None
        relay_port = 5000
        use_ssh_deploy = False
        ssh_host = None
        ssh_username = None
        ssh_password = None

        if use_relay:
            relay_host = self.relay_host_input.text()
            relay_port = int(self.relay_port_input.text() or "5000")
            use_ssh_deploy = self.deploy_relay_checkbox.isChecked()

            if use_ssh_deploy:
                ssh_host = self.ssh_host_input.text()
                ssh_username = self.ssh_user_input.text()
                ssh_password = self.ssh_password_input.text()

        # 在后台线程中执行
        from threading import Thread
        thread = Thread(target=self._do_connect_client,
                       args=(peer_id, target_ip, target_port, relay_host,
                            relay_port, use_ssh_deploy, ssh_host,
                            ssh_username, ssh_password))
        thread.daemon = True
        thread.start()

    def _do_connect_client(self, peer_id: str, target_ip: str, target_port: int,
                          relay_host: Optional[str], relay_port: int,
                          use_ssh_deploy: bool, ssh_host: Optional[str],
                          ssh_username: Optional[str], ssh_password: Optional[str]):
        """执行客户端连接（后台线程）"""
        try:
            success = self.p2p_controller.connect_as_client(
                peer_id=peer_id,
                target_ip=target_ip,
                target_port=target_port,
                relay_host=relay_host,
                relay_port=relay_port,
                use_ssh_deploy=use_ssh_deploy,
                ssh_host=ssh_host,
                ssh_username=ssh_username,
                ssh_password=ssh_password
            )

            if success:
                self.add_log("✓ P2P 连接成功")
                self.is_connected = True
                self._update_connection_state(True)
            else:
                self.add_log("✗ P2P 连接失败")

        except Exception as e:
            self.add_log(f"✗ 连接异常: {e}")

    def _connect_as_server(self):
        """以服务端模式启动"""
        serving_dir = self.serving_dir_input.text() or "."
        port = 5001

        try:
            success = self.p2p_controller.connect_as_server(serving_dir, port)

            if success:
                self.add_log("✓ P2P 服务端已启动")
                self.add_log(f"  监听端口: {port}")
                self.add_log(f"  服务目录: {serving_dir}")
                self.is_connected = True
                self.is_server_mode = True
                self._update_connection_state(True)

                # 刷新文件列表
                self._refresh_file_list()
            else:
                self.add_log("✗ P2P 服务端启动失败")

        except Exception as e:
            self.add_log(f"✗ 启动异常: {e}")

    def _on_disconnect_clicked(self):
        """断开连接"""
        self.p2p_controller.disconnect()
        self.is_connected = False
        self.is_server_mode = False
        self._update_connection_state(False)
        self.add_log("已断开连接")

    def _on_deploy_only_clicked(self):
        """仅部署中继服务器"""
        ssh_host = self.ssh_host_input.text()
        ssh_username = self.ssh_user_input.text()
        ssh_password = self.ssh_password_input.text()
        relay_host = self.relay_host_input.text()
        relay_port = int(self.relay_port_input.text() or "5000")

        if not all([ssh_host, ssh_username, ssh_password]):
            QMessageBox.warning(self, "错误", "请填写完整的 SSH 连接信息")
            return

        # 在后台线程中执行
        from threading import Thread
        thread = Thread(target=self._do_deploy_relay,
                       args=(ssh_host, ssh_username, ssh_password,
                            relay_host, relay_port))
        thread.daemon = True
        thread.start()

    def _do_deploy_relay(self, ssh_host: str, ssh_username: str,
                        ssh_password: str, relay_host: str, relay_port: int):
        """部署中继服务器（后台线程）"""
        try:
            success = self.p2p_controller.deploy_relay_server(
                ssh_host=ssh_host,
                ssh_username=ssh_username,
                ssh_password=ssh_password,
                relay_host=relay_host,
                relay_port=relay_port
            )

            if success:
                self.add_log("✓ 中继服务器部署成功")
            else:
                self.add_log("✗ 中继服务器部署失败")

        except Exception as e:
            self.add_log(f"✗ 部署异常: {e}")

    def _on_stop_relay_clicked(self):
        """停止中继服务器"""
        try:
            success = self.p2p_controller.stop_relay_server()
            if success:
                self.add_log("✓ 中继服务器已停止")
            else:
                self.add_log("✗ 停止失败")
        except Exception as e:
            self.add_log(f"✗ 停止异常: {e}")

    def _on_browse_clicked(self):
        """浏览按钮点击事件"""
        file_path, _ = QFileDialog.getOpenFileName(self, "选择要传输的文件")
        if file_path:
            self.local_file_input.setText(file_path)

    def _on_upload_clicked(self):
        """上传按钮点击事件"""
        local_path = self.local_file_input.text()
        if not local_path:
            QMessageBox.warning(self, "警告", "请先选择要上传的文件")
            return

        import os
        filename = os.path.basename(local_path)

        # 在后台线程中执行
        from threading import Thread
        thread = Thread(target=self._do_upload, args=(local_path, filename))
        thread.daemon = True
        thread.start()

    def _do_upload(self, local_path: str, remote_path: str):
        """执行上传（后台线程）"""
        try:
            success = self.p2p_controller.upload_file(local_path, remote_path)
            if success:
                self.add_log(f"✓ 上传成功: {remote_path}")
                if self.is_server_mode:
                    self._refresh_file_list()
            else:
                self.add_log(f"✗ 上传失败: {remote_path}")
        except Exception as e:
            self.add_log(f"✗ 上传异常: {e}")

    def _on_download_requested(self, index):
        """下载请求事件"""
        if not self.is_connected:
            QMessageBox.warning(self, "警告", "请先连接到对等端")
            return

        # 获取选中的文件
        current_row = index.row()
        if current_row < 0:
            return

        name_item = self.remote_file_list.item(current_row, 0)
        if not name_item:
            return

        filename = name_item.text()

        # 选择保存路径
        save_path, _ = QFileDialog.getSaveFileName(self, f"保存文件 {filename}", filename)
        if save_path:
            # 在后台线程中执行
            from threading import Thread
            thread = Thread(target=self._do_download, args=(filename, save_path))
            thread.daemon = True
            thread.start()

    def _do_download(self, remote_path: str, local_path: str):
        """执行下载（后台线程）"""
        try:
            success = self.p2p_controller.download_file(remote_path, local_path)
            if success:
                self.add_log(f"✓ 下载成功: {remote_path} -> {local_path}")
            else:
                self.add_log(f"✗ 下载失败: {remote_path}")
        except Exception as e:
            self.add_log(f"✗ 下载异常: {e}")

    def _refresh_file_list(self):
        """刷新文件列表"""
        try:
            files = self.p2p_controller.list_files(".")
            if files:
                self._update_file_table(files)
        except Exception as e:
            self.add_log(f"刷新文件列表失败: {e}")

    def _update_file_table(self, files):
        """更新文件表格"""
        self.remote_file_list.setRowCount(0)

        for file_info in files:
            row = self.remote_file_list.rowCount()
            self.remote_file_list.insertRow(row)
            self.remote_file_list.setItem(row, 0, QTableWidgetItem(file_info.get('filename', '')))
            self.remote_file_list.setItem(row, 1, QTableWidgetItem(str(file_info.get('size', ''))))
            self.remote_file_list.setItem(row, 2, QTableWidgetItem(file_info.get('type', '')))

    def _update_connection_state(self, connected: bool):
        """更新连接状态"""
        self.connect_btn.setEnabled(not connected)
        self.disconnect_btn.setEnabled(connected)
        self.upload_btn.setEnabled(connected and not self.is_server_mode)
        self.mode_combo.setEnabled(not connected)

    def add_log(self, message: str):
        """添加日志"""
        self.log_output.append(message)
