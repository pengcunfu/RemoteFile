"""
P2P 文件传输视图
专注于文件传输功能，连接管理在连接管理Tab中处理
"""

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QLabel, QPushButton, QFileDialog,
                             QProgressBar, QMessageBox)
from ..controllers.p2p_controller import P2PController


class P2PTransferView(QWidget):
    """P2P 文件传输视图"""

    def __init__(self):
        super().__init__()
        self.p2p_controller = P2PController()

        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(15)

        # 连接状态显示
        status_group = self._create_status_group()
        layout.addWidget(status_group)

        # 文件上传区域
        upload_group = self._create_upload_group()
        layout.addWidget(upload_group)

        # 文件下载区域
        download_group = self._create_download_group()
        layout.addWidget(download_group)

        layout.addStretch()

        self.setLayout(layout)

    def _create_status_group(self) -> QGroupBox:
        """创建状态显示组"""
        group = QGroupBox("连接状态")
        layout = QVBoxLayout()

        self.status_label = QLabel("未连接")
        self.status_label.setStyleSheet("QLabel { color: #FF6B6B; font-size: 12pt; font-weight: bold; }")
        layout.addWidget(self.status_label)

        self.info_label = QLabel("请先在「连接管理」选项卡中建立连接")
        self.info_label.setStyleSheet("QLabel { color: #888; font-size: 10pt; }")
        layout.addWidget(self.info_label)

        group.setLayout(layout)
        return group

    def _create_upload_group(self) -> QGroupBox:
        """创建上传组"""
        group = QGroupBox("文件上传")
        layout = QVBoxLayout()
        layout.setSpacing(10)

        # 选择文件
        file_layout = QHBoxLayout()
        self.local_file_label = QLabel("未选择文件")
        self.local_file_label.setStyleSheet("QLabel { color: #888; }")
        file_layout.addWidget(self.local_file_label)

        select_btn = QPushButton("选择文件")
        select_btn.clicked.connect(self._select_file)
        file_layout.addWidget(select_btn)

        layout.addLayout(file_layout)

        # 远程路径
        path_layout = QHBoxLayout()
        path_layout.addWidget(QLabel("保存到:"))
        self.remote_path_input = QLabel("/")
        self.remote_path_input.setStyleSheet("QLabel { padding: 5px; background-color: #f0f0f0; }")
        path_layout.addWidget(self.remote_path_input)
        layout.addLayout(path_layout)

        # 上传按钮
        upload_btn_layout = QHBoxLayout()
        self.upload_btn = QPushButton("上传文件")
        self.upload_btn.clicked.connect(self._upload_file)
        self.upload_btn.setEnabled(False)
        upload_btn_layout.addWidget(self.upload_btn)
        upload_btn_layout.addStretch()
        layout.addLayout(upload_btn_layout)

        # 进度条
        self.upload_progress = QProgressBar()
        self.upload_progress.setVisible(False)
        layout.addWidget(self.upload_progress)

        group.setLayout(layout)
        return group

    def _create_download_group(self) -> QGroupBox:
        """创建下载组"""
        group = QGroupBox("文件下载")
        layout = QVBoxLayout()
        layout.setSpacing(10)

        # 远程文件路径
        remote_file_layout = QHBoxLayout()
        remote_file_layout.addWidget(QLabel("远程文件:"))
        self.remote_file_input = QLabel("/")
        self.remote_file_input.setStyleSheet("QLabel { padding: 5px; background-color: #f0f0f0; }")
        remote_file_layout.addWidget(self.remote_file_input)
        layout.addLayout(remote_file_layout)

        # 本地保存路径
        save_layout = QHBoxLayout()
        save_layout.addWidget(QLabel("保存到:"))
        self.local_path_label = QLabel("未选择")
        self.local_path_label.setStyleSheet("QLabel { color: #888; }")
        save_layout.addWidget(self.local_path_label)

        browse_btn = QPushButton("浏览")
        browse_btn.clicked.connect(self._browse_save_path)
        save_layout.addWidget(browse_btn)

        layout.addLayout(save_layout)

        # 下载按钮
        download_btn_layout = QHBoxLayout()
        self.download_btn = QPushButton("下载文件")
        self.download_btn.clicked.connect(self._download_file)
        self.download_btn.setEnabled(False)
        download_btn_layout.addWidget(self.download_btn)
        download_btn_layout.addStretch()
        layout.addLayout(download_btn_layout)

        # 进度条
        self.download_progress = QProgressBar()
        self.download_progress.setVisible(False)
        layout.addWidget(self.download_progress)

        group.setLayout(layout)
        return group

    def _select_file(self):
        """选择要上传的文件"""
        file_path, _ = QFileDialog.getOpenFileName(self, "选择文件")
        if file_path:
            self.local_file_path = file_path
            # 显示文件名
            import os
            file_name = os.path.basename(file_path)
            self.local_file_label.setText(file_name)
            self.local_file_label.setStyleSheet("QLabel { color: #51CF66; }")

            # 更新远程路径
            self.remote_path_input.setText(f"/{file_name}")

            # 检查是否可以上传
            self._check_connection()

    def _browse_save_path(self):
        """选择保存路径"""
        directory = QFileDialog.getExistingDirectory(self, "选择保存目录")
        if directory:
            self.local_save_path = directory
            self.local_path_label.setText(directory)
            self.local_path_label.setStyleSheet("QLabel { color: #51CF66; }")
            self._check_connection()

    def _check_connection(self):
        """检查连接状态"""
        # 检查是否有活动的连接
        has_connection = (
            self.p2p_controller and
            (self.p2p_controller.client or self.p2p_controller.server)
        )

        if has_connection:
            self.status_label.setText("已连接")
            self.status_label.setStyleSheet("QLabel { color: #51CF66; font-size: 12pt; font-weight: bold; }")
            self.info_label.setText("可以传输文件")

            # 启用按钮
            if hasattr(self, 'local_file_path'):
                self.upload_btn.setEnabled(True)
            if hasattr(self, 'local_save_path'):
                self.download_btn.setEnabled(True)
        else:
            self.status_label.setText("未连接")
            self.status_label.setStyleSheet("QLabel { color: #FF6B6B; font-size: 12pt; font-weight: bold; }")
            self.info_label.setText("请先在「连接管理」选项卡中建立连接")

            self.upload_btn.setEnabled(False)
            self.download_btn.setEnabled(False)

    def _upload_file(self):
        """上传文件"""
        if not hasattr(self, 'local_file_path'):
            QMessageBox.warning(self, "错误", "请先选择文件")
            return

        if not self.p2p_controller.client:
            QMessageBox.warning(self, "错误", "未连接到远程设备")
            return

        try:
            self.upload_progress.setVisible(True)
            self.upload_progress.setRange(0, 0)  # 不确定进度
            self.upload_btn.setEnabled(False)

            success = self.p2p_controller.upload_file(
                self.local_file_path,
                self.remote_path_input.text()
            )

            if success:
                QMessageBox.information(self, "成功", "文件上传成功!")
            else:
                QMessageBox.warning(self, "失败", "文件上传失败")

        except Exception as e:
            QMessageBox.critical(self, "错误", f"上传文件时出错: {e}")
        finally:
            self.upload_progress.setVisible(False)
            self.upload_btn.setEnabled(True)

    def _download_file(self):
        """下载文件"""
        if not hasattr(self, 'local_save_path'):
            QMessageBox.warning(self, "错误", "请先选择保存目录")
            return

        if not self.p2p_controller.client:
            QMessageBox.warning(self, "错误", "未连接到远程设备")
            return

        try:
            self.download_progress.setVisible(True)
            self.download_progress.setRange(0, 0)  # 不确定进度
            self.download_btn.setEnabled(False)

            import os
            remote_file = self.remote_file_input.text()
            local_file = os.path.join(self.local_save_path, os.path.basename(remote_file))

            success = self.p2p_controller.download_file(
                remote_file,
                local_file
            )

            if success:
                QMessageBox.information(self, "成功", f"文件已下载到: {local_file}")
            else:
                QMessageBox.warning(self, "失败", "文件下载失败")

        except Exception as e:
            QMessageBox.critical(self, "错误", f"下载文件时出错: {e}")
        finally:
            self.download_progress.setVisible(False)
            self.download_btn.setEnabled(True)

    def add_log(self, message: str):
        """添加日志 - 输出到控制台"""
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"[P2P传输] [{timestamp}] {message}")
