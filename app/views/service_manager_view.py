"""
服务管理视图
用于管理和监控远程中继服务器
"""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QLabel, QLineEdit, QPushButton, QTextEdit,
                             QFormLayout, QTableWidget, QTableWidgetItem,
                             QHeaderView, QMessageBox)
from PySide6.QtCore import Qt, QThread, pyqtSignal
from typing import Optional
from ..controllers.p2p_controller import P2PController


class ServiceManagerView(QWidget):
    """服务管理视图"""

    def __init__(self):
        super().__init__()
        self.p2p_controller = P2PController()
        self.p2p_controller.on_log = self.add_log

        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)

        # SSH 连接配置区域
        ssh_group = self._create_ssh_config_group()
        layout.addWidget(ssh_group)

        # 中继服务器配置区域
        relay_group = self._create_relay_config_group()
        layout.addWidget(relay_group)

        # 控制按钮区域
        control_layout = self._create_control_layout()
        layout.addLayout(control_layout)

        # 服务状态区域
        status_group = self._create_status_group()
        layout.addWidget(status_group)

        # 日志输出区域
        log_group = self._create_log_group()
        layout.addWidget(log_group)

        self.setLayout(layout)

    def _create_ssh_config_group(self) -> QGroupBox:
        """创建 SSH 配置组"""
        group = QGroupBox("SSH 连接配置")
        form_layout = QFormLayout()
        form_layout.setSpacing(10)

        # SSH 主机
        self.ssh_host_input = QLineEdit()
        self.ssh_host_input.setPlaceholderText("例如: 8.155.40.179")
        self.ssh_host_input.setText("115.190.251.253")
        form_layout.addRow("SSH 主机:", self.ssh_host_input)

        # SSH 用户名
        self.ssh_user_input = QLineEdit()
        self.ssh_user_input.setPlaceholderText("例如: root")
        self.ssh_user_input.setText("root")
        form_layout.addRow("SSH 用户名:", self.ssh_user_input)

        # SSH 密码
        self.ssh_password_input = QLineEdit()
        self.ssh_password_input.setPlaceholderText("请输入 SSH 密码")
        self.ssh_password_input.setEchoMode(QLineEdit.Password)
        self.ssh_password_input.setText("Bing2003")
        form_layout.addRow("SSH 密码:", self.ssh_password_input)

        group.setLayout(form_layout)
        return group

    def _create_relay_config_group(self) -> QGroupBox:
        """创建中继服务器配置组"""
        group = QGroupBox("中继服务器配置")
        form_layout = QFormLayout()
        form_layout.setSpacing(10)

        # 中继主机
        self.relay_host_input = QLineEdit()
        self.relay_host_input.setPlaceholderText("例如: 0.0.0.0")
        self.relay_host_input.setText("0.0.0.0")
        form_layout.addRow("监听地址:", self.relay_host_input)

        # 中继端口
        self.relay_port_input = QLineEdit()
        self.relay_port_input.setPlaceholderText("例如: 5000")
        self.relay_port_input.setText("5000")
        form_layout.addRow("监听端口:", self.relay_port_input)

        group.setLayout(form_layout)
        return group

    def _create_control_layout(self) -> QHBoxLayout:
        """创建控制按钮布局"""
        layout = QHBoxLayout()
        layout.setSpacing(10)

        # 部署并启动按钮
        self.deploy_btn = QPushButton("部署并启动服务")
        self.deploy_btn.clicked.connect(self._on_deploy_clicked)
        layout.addWidget(self.deploy_btn)

        # 停止服务按钮
        self.stop_btn = QPushButton("停止服务")
        self.stop_btn.clicked.connect(self._on_stop_clicked)
        layout.addWidget(self.stop_btn)

        # 检查状态按钮
        self.check_status_btn = QPushButton("检查状态")
        self.check_status_btn.clicked.connect(self._on_check_status_clicked)
        layout.addWidget(self.check_status_btn)

        # 查看日志按钮
        self.view_logs_btn = QPushButton("查看日志")
        self.view_logs_btn.clicked.connect(self._on_view_logs_clicked)
        layout.addWidget(self.view_logs_btn)

        # 刷新按钮
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.clicked.connect(self._on_refresh_clicked)
        layout.addWidget(self.refresh_btn)

        layout.addStretch()

        return layout

    def _create_status_group(self) -> QGroupBox:
        """创建状态显示组"""
        group = QGroupBox("服务状态")
        layout = QVBoxLayout()

        # 状态表格
        self.status_table = QTableWidget()
        self.status_table.setColumnCount(2)
        self.status_table.setHorizontalHeaderLabels(["项目", "状态"])
        self.status_table.horizontalHeader().setStretchLastSection(True)
        self.status_table.verticalHeader().setVisible(False)
        self.status_table.setEditTriggers(QTableWidget.NoEditTriggers)

        # 添加初始状态项
        self._init_status_table()

        layout.addWidget(self.status_table)
        group.setLayout(layout)
        return group

    def _init_status_table(self):
        """初始化状态表格"""
        status_items = [
            ("服务运行状态", "未检查"),
            ("进程 PID", "-"),
            ("监听地址", "-"),
            ("监听端口", "-"),
            ("总连接数", "-"),
            ("活跃连接", "-"),
            ("转发字节数", "-")
        ]

        self.status_table.setRowCount(len(status_items))
        for row, (key, value) in enumerate(status_items):
            self.status_table.setItem(row, 0, QTableWidgetItem(key))
            self.status_table.setItem(row, 1, QTableWidgetItem(value))

    def _update_status_table(self, status: dict):
        """更新状态表格"""
        if status.get('running'):
            self._set_status_item("服务运行状态", "✓ 运行中")
            self._set_status_item("进程 PID", str(status.get('pid', '-')))
        else:
            self._set_status_item("服务运行状态", "✗ 未运行")
            self._set_status_item("进程 PID", "-")

    def _set_status_item(self, key: str, value: str):
        """设置状态项"""
        for row in range(self.status_table.rowCount()):
            item = self.status_table.item(row, 0)
            if item and item.text() == key:
                self.status_table.setItem(row, 1, QTableWidgetItem(value))
                break

    def _create_log_group(self) -> QGroupBox:
        """创建日志组"""
        group = QGroupBox("日志输出")
        layout = QVBoxLayout()

        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMaximumHeight(200)

        layout.addWidget(self.log_output)
        group.setLayout(layout)
        return group

    def _on_deploy_clicked(self):
        """部署并启动服务"""
        ssh_host = self.ssh_host_input.text()
        ssh_user = self.ssh_user_input.text()
        ssh_password = self.ssh_password_input.text()
        relay_host = self.relay_host_input.text()
        relay_port = int(self.relay_port_input.text() or "5000")

        if not all([ssh_host, ssh_user, ssh_password]):
            QMessageBox.warning(self, "错误", "请填写完整的 SSH 连接信息")
            return

        self.add_log("开始部署中继服务器...")

        # 在后台线程中执行
        from threading import Thread
        thread = Thread(target=self._deploy_service,
                       args=(ssh_host, ssh_user, ssh_password, relay_host, relay_port))
        thread.daemon = True
        thread.start()

    def _deploy_service(self, ssh_host: str, ssh_user: str, ssh_password: str,
                       relay_host: str, relay_port: int):
        """部署服务（在后台线程中执行）"""
        try:
            success = self.p2p_controller.deploy_relay_server(
                ssh_host=ssh_host,
                ssh_username=ssh_user,
                ssh_password=ssh_password,
                relay_host=relay_host,
                relay_port=relay_port
            )

            if success:
                self.add_log("✓ 中继服务器部署成功")
                # 自动检查状态
                self._on_check_status_clicked()
            else:
                self.add_log("✗ 中继服务器部署失败")

        except Exception as e:
            self.add_log(f"✗ 部署失败: {e}")

    def _on_stop_clicked(self):
        """停止服务"""
        try:
            success = self.p2p_controller.stop_relay_server()
            if success:
                self.add_log("✓ 中继服务器已停止")
                self._on_check_status_clicked()
            else:
                self.add_log("✗ 停止失败")

        except Exception as e:
            self.add_log(f"✗ 停止失败: {e}")

    def _on_check_status_clicked(self):
        """检查服务状态"""
        try:
            status = self.p2p_controller.check_relay_status()
            if status:
                self._update_status_table(status)
                self.add_log(f"状态检查完成: {status.get('status', '未知')}")
            else:
                self.add_log("无法获取服务状态（请先部署服务）")

        except Exception as e:
            self.add_log(f"✗ 检查状态失败: {e}")

    def _on_view_logs_clicked(self):
        """查看日志"""
        try:
            if self.p2p_controller.relay_manager and self.p2p_controller.sftp_client:
                logs = self.p2p_controller.relay_manager.view_logs(
                    self.p2p_controller.sftp_client.get_ssh_client()
                )
                # 在新窗口显示日志
                self._show_log_dialog(logs)
            else:
                self.add_log("请先部署服务")

        except Exception as e:
            self.add_log(f"✗ 获取日志失败: {e}")

    def _show_log_dialog(self, logs: str):
        """显示日志对话框"""
        from PySide6.QtWidgets import QDialog

        dialog = QDialog(self)
        dialog.setWindowTitle("中继服务器日志")
        dialog.resize(800, 600)

        layout = QVBoxLayout()
        log_text = QTextEdit()
        log_text.setReadOnly(True)
        log_text.setPlainText(logs)
        layout.addWidget(log_text)

        dialog.setLayout(layout)
        dialog.exec()

    def _on_refresh_clicked(self):
        """刷新"""
        self._on_check_status_clicked()
        self.add_log("已刷新")

    def add_log(self, message: str):
        """添加日志"""
        self.log_output.append(message)

    def clear_log(self):
        """清空日志"""
        self.log_output.clear()
