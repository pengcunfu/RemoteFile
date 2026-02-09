"""
P2P 文件传输视图
类似 ToDesk 的左右分栏设计，支持本地和远程文件互传
"""

import os
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QPushButton, QLineEdit, QTreeWidget,
                             QTreeWidgetItem, QHeaderView, QFileDialog,
                             QProgressBar, QMessageBox, QMenu, QInputDialog)
from PySide6.QtCore import Qt, QThread, Signal
from ..controllers.p2p_controller import P2PController


class FileRefreshThread(QThread):
    """文件刷新线程"""
    files_ready = Signal(list)
    error_occurred = Signal(str)

    def __init__(self, list_func, path: str):
        super().__init__()
        self.list_func = list_func
        self.path = path

    def run(self):
        try:
            files = self.list_func(self.path)
            self.files_ready.emit(files)
        except Exception as e:
            self.error_occurred.emit(str(e))


class P2PTransferView(QWidget):
    """P2P 文件传输视图"""

    def __init__(self):
        super().__init__()
        self.p2p_controller = P2PController()

        # 路径状态
        self.local_path = os.path.join(os.path.expanduser("~"), "Desktop")
        self.remote_path = "."

        # 确保本地路径存在
        if not os.path.exists(self.local_path):
            self.local_path = os.path.expanduser("~")

        # 刷新线程
        self.refresh_thread = None

        self.init_ui()

    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # 顶部工具栏
        toolbar_layout = self._create_toolbar()
        layout.addLayout(toolbar_layout)

        # 主文件浏览区域（左右分栏）
        main_layout = QHBoxLayout()
        main_layout.setSpacing(10)

        # 左侧：本地文件
        local_group = self._create_local_panel()
        main_layout.addWidget(local_group, 1)

        # 中间：传输按钮
        transfer_buttons = self._create_transfer_buttons()
        main_layout.addLayout(transfer_buttons)

        # 右侧：远程文件
        remote_group = self._create_remote_panel()
        main_layout.addWidget(remote_group, 1)

        layout.addLayout(main_layout, 1)

        # 底部状态栏
        status_layout = self._create_status_bar()
        layout.addLayout(status_layout)

        self.setLayout(layout)

        # 初始加载
        self._refresh_local_files()

    def _create_toolbar(self) -> QHBoxLayout:
        """创建顶部工具栏"""
        layout = QHBoxLayout()
        layout.setSpacing(10)

        # 刷新按钮
        refresh_btn = QPushButton("刷新")
        refresh_btn.clicked.connect(self._refresh_all)
        layout.addWidget(refresh_btn)

        # 新建文件夹按钮
        mkdir_btn = QPushButton("新建文件夹")
        mkdir_btn.clicked.connect(self._create_directory)
        layout.addWidget(mkdir_btn)

        # 删除按钮
        delete_btn = QPushButton("删除")
        delete_btn.clicked.connect(self._delete_selected)
        layout.addWidget(delete_btn)

        layout.addStretch()

        # 连接状态
        self.connection_label = QLabel("未连接")
        self.connection_label.setStyleSheet("QLabel { color: #FF6B6B; font-weight: bold; }")
        layout.addWidget(self.connection_label)

        return layout

    def _create_local_panel(self) -> QWidget:
        """创建本地文件面板"""
        panel = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(5)
        layout.setContentsMargins(0, 0, 0, 0)

        # 标题
        title_layout = QHBoxLayout()
        title_label = QLabel("本地文件")
        title_label.setStyleSheet("QLabel { font-weight: bold; font-size: 11pt; }")
        title_layout.addWidget(title_label)
        layout.addLayout(title_layout)

        # 路径输入框
        path_layout = QHBoxLayout()
        self.local_path_input = QLineEdit()
        self.local_path_input.setText(self.local_path)
        self.local_path_input.returnPressed.connect(self._on_local_path_changed)
        path_layout.addWidget(self.local_path_input)

        browse_btn = QPushButton("...")
        browse_btn.setMaximumWidth(40)
        browse_btn.clicked.connect(self._browse_local_path)
        path_layout.addWidget(browse_btn)

        layout.addLayout(path_layout)

        # 文件列表
        self.local_file_tree = QTreeWidget()
        self.local_file_tree.setHeaderLabels(["名称", "大小", "修改时间"])
        self.local_file_tree.setSortingEnabled(True)
        self.local_file_tree.setAlternatingRowColors(True)
        self.local_file_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.local_file_tree.customContextMenuRequested.connect(self._show_local_context_menu)
        self.local_file_tree.itemDoubleClicked.connect(self._on_local_item_double_clicked)

        header = self.local_file_tree.header()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)

        layout.addWidget(self.local_file_tree)

        panel.setLayout(layout)
        return panel

    def _create_remote_panel(self) -> QWidget:
        """创建远程文件面板"""
        panel = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(5)
        layout.setContentsMargins(0, 0, 0, 0)

        # 标题
        title_layout = QHBoxLayout()
        title_label = QLabel("远程文件")
        title_label.setStyleSheet("QLabel { font-weight: bold; font-size: 11pt; }")
        title_layout.addWidget(title_label)
        layout.addLayout(title_layout)

        # 路径输入框
        path_layout = QHBoxLayout()
        self.remote_path_input = QLineEdit()
        self.remote_path_input.setText(self.remote_path)
        self.remote_path_input.returnPressed.connect(self._on_remote_path_changed)
        path_layout.addWidget(self.remote_path_input)

        go_btn = QPushButton("转到")
        go_btn.setMaximumWidth(40)
        go_btn.clicked.connect(self._on_remote_path_changed)
        path_layout.addWidget(go_btn)

        layout.addLayout(path_layout)

        # 文件列表
        self.remote_file_tree = QTreeWidget()
        self.remote_file_tree.setHeaderLabels(["名称", "大小", "修改时间"])
        self.remote_file_tree.setSortingEnabled(True)
        self.remote_file_tree.setAlternatingRowColors(True)
        self.remote_file_tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.remote_file_tree.customContextMenuRequested.connect(self._show_remote_context_menu)
        self.remote_file_tree.itemDoubleClicked.connect(self._on_remote_item_double_clicked)

        header = self.remote_file_tree.header()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)

        layout.addWidget(self.remote_file_tree)

        panel.setLayout(layout)
        return panel

    def _create_transfer_buttons(self) -> QVBoxLayout:
        """创建中间传输按钮"""
        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.addStretch()

        # 上传按钮（本地 -> 远程）
        self.upload_btn = QPushButton("上传 >>")
        self.upload_btn.setMinimumWidth(80)
        self.upload_btn.clicked.connect(self._upload_selected)
        self.upload_btn.setEnabled(False)
        self.upload_btn.setStyleSheet("""
            QPushButton {
                padding: 10px;
                background-color: #4A90E2;
                color: white;
                border: none;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #357ABD;
            }
            QPushButton:disabled {
                background-color: #ccc;
            }
        """)
        layout.addWidget(self.upload_btn)

        # 下载按钮（远程 -> 本地）
        self.download_btn = QPushButton("<< 下载")
        self.download_btn.setMinimumWidth(80)
        self.download_btn.clicked.connect(self._download_selected)
        self.download_btn.setEnabled(False)
        self.download_btn.setStyleSheet("""
            QPushButton {
                padding: 10px;
                background-color: #51CF66;
                color: white;
                border: none;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #40B356;
            }
            QPushButton:disabled {
                background-color: #ccc;
            }
        """)
        layout.addWidget(self.download_btn)

        layout.addStretch()

        return layout

    def _create_status_bar(self) -> QHBoxLayout:
        """创建底部状态栏"""
        layout = QHBoxLayout()

        self.status_label = QLabel("就绪")
        self.status_label.setStyleSheet("QLabel { color: #888; }")
        layout.addWidget(self.status_label)

        layout.addStretch()

        # 进度条
        self.transfer_progress = QProgressBar()
        self.transfer_progress.setVisible(False)
        self.transfer_progress.setMaximumWidth(200)
        layout.addWidget(self.transfer_progress)

        return layout

    def _refresh_local_files(self):
        """刷新本地文件列表"""
        try:
            self.local_file_tree.clear()

            if not os.path.exists(self.local_path):
                return

            # 添加上级目录
            if os.path.dirname(self.local_path) != self.local_path:
                parent_item = QTreeWidgetItem(["..", "", ""])
                parent_item.setData(0, Qt.UserRole, {"is_directory": True, "is_parent": True})
                self.local_file_tree.addTopLevelItem(parent_item)

            # 列出文件和目录
            items = os.listdir(self.local_path)
            for item_name in items:
                item_path = os.path.join(self.local_path, item_name)

                try:
                    stat_info = os.stat(item_path)
                    is_dir = os.path.isdir(item_path)

                    # 格式化大小
                    if is_dir:
                        size_str = ""
                    else:
                        size = stat_info.st_size
                        if size < 1024:
                            size_str = f"{size} B"
                        elif size < 1024 * 1024:
                            size_str = f"{size / 1024:.1f} KB"
                        elif size < 1024 * 1024 * 1024:
                            size_str = f"{size / (1024 * 1024):.1f} MB"
                        else:
                            size_str = f"{size / (1024 * 1024 * 1024):.2f} GB"

                    # 格式化时间
                    import datetime
                    mtime = datetime.datetime.fromtimestamp(stat_info.st_mtime)
                    time_str = mtime.strftime("%Y-%m-%d %H:%M")

                    # 创建树项
                    tree_item = QTreeWidgetItem([item_name, size_str, time_str])
                    tree_item.setData(0, Qt.UserRole, {
                        "is_directory": is_dir,
                        "is_parent": False,
                        "path": item_path
                    })

                    # 目录显示在前面
                    if is_dir:
                        self.local_file_tree.insertTopLevelItem(0, tree_item)
                    else:
                        self.local_file_tree.addTopLevelItem(tree_item)

                except Exception as e:
                    continue

            self.status_label.setText(f"本地: {self.local_path}")

        except Exception as e:
            self.status_label.setText(f"错误: {e}")

    def _refresh_remote_files(self):
        """刷新远程文件列表"""
        if not self.p2p_controller.client:
            self.remote_file_tree.clear()
            self.status_label.setText("未连接到远程设备")
            return

        # 使用线程避免阻塞UI
        def list_files(path):
            if self.p2p_controller.client:
                return self.p2p_controller.client.list_files(path)
            return []

        self.refresh_thread = FileRefreshThread(list_files, self.remote_path)
        self.refresh_thread.files_ready.connect(self._on_remote_files_ready)
        self.refresh_thread.error_occurred.connect(self._on_remote_files_error)
        self.refresh_thread.start()

        self.status_label.setText("正在加载远程文件...")

    def _on_remote_files_ready(self, files: list):
        """远程文件加载完成"""
        try:
            self.remote_file_tree.clear()

            if not files:
                self.status_label.setText(f"远程: {self.remote_path} (空)")
                return

            for file_info in files:
                filename = file_info.get('filename', '')
                is_dir = file_info.get('is_directory', False)
                size = file_info.get('size', '0')
                modified_time = file_info.get('modified_time', '')

                # 格式化大小
                try:
                    size_bytes = int(size)
                    if is_dir:
                        size_str = ""
                    elif size_bytes < 1024:
                        size_str = f"{size_bytes} B"
                    elif size_bytes < 1024 * 1024:
                        size_str = f"{size_bytes / 1024:.1f} KB"
                    elif size_bytes < 1024 * 1024 * 1024:
                        size_str = f"{size_bytes / (1024 * 1024):.1f} MB"
                    else:
                        size_str = f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"
                except:
                    size_str = size if is_dir else size

                # 格式化时间
                try:
                    import datetime
                    if modified_time:
                        if isinstance(modified_time, (int, float)):
                            mtime = datetime.datetime.fromtimestamp(modified_time)
                        else:
                            mtime = datetime.datetime.strptime(modified_time, "%Y-%m-%d %H:%M:%S")
                        time_str = mtime.strftime("%Y-%m-%d %H:%M")
                    else:
                        time_str = ""
                except:
                    time_str = str(modified_time)

                # 创建树项
                tree_item = QTreeWidgetItem([filename, size_str, time_str])
                tree_item.setData(0, Qt.UserRole, {
                    "is_directory": is_dir,
                    "filename": filename
                })

                self.remote_file_tree.addTopLevelItem(tree_item)

            self.status_label.setText(f"远程: {self.remote_path}")

        except Exception as e:
            self.status_label.setText(f"加载远程文件错误: {e}")

    def _on_remote_files_error(self, error: str):
        """远程文件加载错误"""
        self.status_label.setText(f"错误: {error}")

    def _on_local_path_changed(self):
        """本地路径改变"""
        new_path = self.local_path_input.text()
        if os.path.exists(new_path) and os.path.isdir(new_path):
            self.local_path = new_path
            self._refresh_local_files()

    def _on_remote_path_changed(self):
        """远程路径改变"""
        new_path = self.remote_path_input.text()
        self.remote_path = new_path
        self._refresh_remote_files()

    def _on_local_item_double_clicked(self, item: QTreeWidgetItem):
        """本地文件双击"""
        data = item.data(0, Qt.UserRole)
        if not data:
            return

        if data.get("is_parent"):
            # 返回上级目录
            parent_path = os.path.dirname(self.local_path)
            self.local_path = parent_path
            self.local_path_input.setText(self.local_path)
            self._refresh_local_files()
        elif data.get("is_directory"):
            # 进入目录
            dir_path = os.path.join(self.local_path, item.text(0))
            self.local_path = dir_path
            self.local_path_input.setText(self.local_path)
            self._refresh_local_files()
        else:
            # 打开文件
            import subprocess
            import platform
            file_path = data.get("path")
            try:
                if platform.system() == 'Windows':
                    os.startfile(file_path)
                elif platform.system() == 'Darwin':
                    subprocess.call(['open', file_path])
                else:
                    subprocess.call(['xdg-open', file_path])
            except:
                pass

    def _on_remote_item_double_clicked(self, item: QTreeWidgetItem):
        """远程文件双击"""
        data = item.data(0, Qt.UserRole)
        if not data:
            return

        filename = item.text(0)

        if data.get("is_directory"):
            # 进入目录
            if self.remote_path == ".":
                self.remote_path = filename
            elif self.remote_path.endswith("/"):
                self.remote_path = self.remote_path + filename
            else:
                self.remote_path = self.remote_path + "/" + filename

            self.remote_path_input.setText(self.remote_path)
            self._refresh_remote_files()
        else:
            # 下载文件
            self._download_remote_file(filename)

    def _browse_local_path(self):
        """浏览本地路径"""
        directory = QFileDialog.getExistingDirectory(self, "选择目录", self.local_path)
        if directory:
            self.local_path = directory
            self.local_path_input.setText(self.local_path)
            self._refresh_local_files()

    def _upload_selected(self):
        """上传选中的文件"""
        selected_items = self.local_file_tree.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "提示", "请先选择要上传的文件")
            return

        if not self.p2p_controller.client:
            QMessageBox.warning(self, "错误", "未连接到远程设备")
            return

        item = selected_items[0]
        data = item.data(0, Qt.UserRole)

        if data.get("is_parent"):
            return

        local_path = data.get("path", os.path.join(self.local_path, item.text(0)))

        # 确定远程路径
        if data.get("is_directory"):
            # 上传目录（暂不支持）
            QMessageBox.information(self, "提示", "目录上传功能开发中")
            return
        else:
            # 上传文件
            remote_path = self.remote_path
            if remote_path == ".":
                remote_file = item.text(0)
            else:
                remote_file = f"{remote_path}/{item.text(0)}"

            self._upload_file(local_path, remote_file)

    def _download_selected(self):
        """下载选中的文件"""
        selected_items = self.remote_file_tree.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "提示", "请先选择要下载的文件")
            return

        if not self.p2p_controller.client:
            QMessageBox.warning(self, "错误", "未连接到远程设备")
            return

        item = selected_items[0]
        data = item.data(0, Qt.UserRole)

        if data.get("is_directory"):
            QMessageBox.information(self, "提示", "目录下载功能开发中")
            return

        filename = item.text(0)
        self._download_remote_file(filename)

    def _upload_file(self, local_path: str, remote_path: str):
        """上传文件"""
        try:
            self.transfer_progress.setVisible(True)
            self.transfer_progress.setRange(0, 0)
            self.upload_btn.setEnabled(False)

            success = self.p2p_controller.upload_file(local_path, remote_path)

            if success:
                self.status_label.setText(f"上传成功: {os.path.basename(local_path)}")
                self._refresh_remote_files()
            else:
                QMessageBox.warning(self, "失败", "文件上传失败")
                self.status_label.setText("上传失败")

        except Exception as e:
            QMessageBox.critical(self, "错误", f"上传文件时出错: {e}")
            self.status_label.setText(f"错误: {e}")
        finally:
            self.transfer_progress.setVisible(False)
            self.upload_btn.setEnabled(True)

    def _download_remote_file(self, filename: str):
        """下载远程文件"""
        try:
            # 确定远程路径
            if self.remote_path == ".":
                remote_path = filename
            else:
                remote_path = f"{self.remote_path}/{filename}"

            # 本地保存路径
            local_path = os.path.join(self.local_path, filename)

            self.transfer_progress.setVisible(True)
            self.transfer_progress.setRange(0, 0)
            self.download_btn.setEnabled(False)

            success = self.p2p_controller.download_file(remote_path, local_path)

            if success:
                self.status_label.setText(f"下载成功: {filename}")
                self._refresh_local_files()
            else:
                QMessageBox.warning(self, "失败", "文件下载失败")
                self.status_label.setText("下载失败")

        except Exception as e:
            QMessageBox.critical(self, "错误", f"下载文件时出错: {e}")
            self.status_label.setText(f"错误: {e}")
        finally:
            self.transfer_progress.setVisible(False)
            self.download_btn.setEnabled(True)

    def _refresh_all(self):
        """刷新所有文件列表"""
        self._refresh_local_files()
        self._refresh_remote_files()

    def _create_directory(self):
        """创建目录"""
        # 检查当前焦点
        if self.local_file_tree.hasFocus():
            # 在本地创建
            name, ok = QInputDialog.getText(self, "新建文件夹", "文件夹名称:")
            if ok and name:
                new_dir = os.path.join(self.local_path, name)
                try:
                    os.makedirs(new_dir, exist_ok=False)
                    self._refresh_local_files()
                    self.status_label.setText(f"已创建文件夹: {name}")
                except FileExistsError:
                    QMessageBox.warning(self, "错误", "文件夹已存在")
                except Exception as e:
                    QMessageBox.critical(self, "错误", f"创建文件夹失败: {e}")
        elif self.remote_file_tree.hasFocus():
            # 在远程创建
            if not self.p2p_controller.client:
                QMessageBox.warning(self, "错误", "未连接到远程设备")
                return

            name, ok = QInputDialog.getText(self, "新建文件夹", "文件夹名称:")
            if ok and name:
                remote_path = f"{self.remote_path}/{name}" if self.remote_path != "." else name
                success = self.p2p_controller.create_directory(remote_path)
                if success:
                    self._refresh_remote_files()
                    self.status_label.setText(f"已创建文件夹: {name}")
                else:
                    QMessageBox.warning(self, "失败", "创建文件夹失败")

    def _delete_selected(self):
        """删除选中的文件"""
        if self.local_file_tree.hasFocus():
            # 删除本地文件
            selected_items = self.local_file_tree.selectedItems()
            if not selected_items:
                return

            item = selected_items[0]
            data = item.data(0, Qt.UserRole)

            if data.get("is_parent"):
                return

            reply = QMessageBox.question(
                self,
                "确认删除",
                f"确定要删除 '{item.text(0)}' 吗？",
                QMessageBox.Yes | QMessageBox.No
            )

            if reply == QMessageBox.Yes:
                local_path = data.get("path", os.path.join(self.local_path, item.text(0)))
                try:
                    if os.path.isdir(local_path):
                        import shutil
                        shutil.rmtree(local_path)
                    else:
                        os.remove(local_path)
                    self._refresh_local_files()
                    self.status_label.setText(f"已删除: {item.text(0)}")
                except Exception as e:
                    QMessageBox.critical(self, "错误", f"删除失败: {e}")

        elif self.remote_file_tree.hasFocus():
            # 删除远程文件
            if not self.p2p_controller.client:
                QMessageBox.warning(self, "错误", "未连接到远程设备")
                return

            selected_items = self.remote_file_tree.selectedItems()
            if not selected_items:
                return

            item = selected_items[0]

            reply = QMessageBox.question(
                self,
                "确认删除",
                f"确定要删除远程文件 '{item.text(0)}' 吗？",
                QMessageBox.Yes | QMessageBox.No
            )

            if reply == QMessageBox.Yes:
                filename = item.text(0)
                remote_path = f"{self.remote_path}/{filename}" if self.remote_path != "." else filename
                success = self.p2p_controller.delete_file(remote_path)
                if success:
                    self._refresh_remote_files()
                    self.status_label.setText(f"已删除: {filename}")
                else:
                    QMessageBox.warning(self, "失败", "删除失败")

    def _show_local_context_menu(self, pos):
        """显示本地文件右键菜单"""
        item = self.local_file_tree.itemAt(pos)
        if not item:
            return

        menu = QMenu(self)
        data = item.data(0, Qt.UserRole)

        if not data.get("is_parent"):
            upload_action = menu.addAction("上传")
            upload_action.triggered.connect(self._upload_selected)

        delete_action = menu.addAction("删除")
        delete_action.triggered.connect(self._delete_selected)

        menu.exec(self.local_file_tree.mapToGlobal(pos))

    def _show_remote_context_menu(self, pos):
        """显示远程文件右键菜单"""
        item = self.remote_file_tree.itemAt(pos)
        if not item:
            return

        menu = QMenu(self)

        download_action = menu.addAction("下载")
        download_action.triggered.connect(self._download_selected)

        delete_action = menu.addAction("删除")
        delete_action.triggered.connect(self._delete_selected)

        menu.exec(self.remote_file_tree.mapToGlobal(pos))

    def set_connected(self, connected: bool, client=None):
        """设置连接状态"""
        _ = client  # 未使用的参数
        """设置连接状态"""
        if connected:
            self.connection_label.setText("已连接")
            self.connection_label.setStyleSheet("QLabel { color: #51CF66; font-weight: bold; }")

            # 启用上传下载按钮
            self.upload_btn.setEnabled(True)
            self.download_btn.setEnabled(True)

            # 刷新远程文件
            self._refresh_remote_files()
        else:
            self.connection_label.setText("未连接")
            self.connection_label.setStyleSheet("QLabel { color: #FF6B6B; font-weight: bold; }")

            # 禁用上传下载按钮
            self.upload_btn.setEnabled(False)
            self.download_btn.setEnabled(False)

            # 清空远程文件列表
            self.remote_file_tree.clear()

    def add_log(self, message: str):
        """添加日志"""
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        safe_message = message.encode('gbk', errors='ignore').decode('gbk')
        print(f"[P2P传输] [{timestamp}] {safe_message}")
