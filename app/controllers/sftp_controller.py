import os
from typing import Optional, Callable, List, Dict, Any
from ..models.sftp_client import SFTPClient
from ..utils.file_utils import FileUtils

class SFTPController:
    def __init__(self):
        self.client: Optional[SFTPClient] = None
        self.on_log: Optional[Callable[[str], None]] = None
        self.on_files_updated: Optional[Callable[[List[Dict[str, Any]]], None]] = None
        self.on_connected: Optional[Callable[[SFTPClient], None]] = None

    def connect(self, host: str, username: str, password: str, base_dir: str) -> bool:
        """连接到SFTP服务器"""
        try:
            self.client = SFTPClient(host, username, password, base_dir)
            self.client.connect()
            self._log("连接成功")

            # 触发连接成功回调
            if self.on_connected:
                self.on_connected(self.client)

            self.refresh_files()
            return True
        except Exception as e:
            self._log(f"连接失败: {e}")
            return False

    def disconnect(self):
        """断开连接"""
        if self.client:
            self.client.close()
            self.client = None
            self._log("已断开连接")

    def refresh_files(self) -> bool:
        """刷新文件列表"""
        if not self.client:
            self._log("请先连接服务器")
            return False

        try:
            files = self.client.listdir()
            self._log(f"当前目录: {self.client.current_dir}")
            self._log(f"找到 {len(files)} 个文件/文件夹")
            
            # 格式化文件信息
            file_list = self._format_file_list(files)
            if self.on_files_updated:
                self.on_files_updated(file_list)
            return True
        except Exception as e:
            self._log(f"获取文件列表失败: {e}")
            return False

    def change_directory(self, dirname: str) -> bool:
        """切换目录"""
        if not self.client:
            self._log("请先连接服务器")
            return False

        try:
            self.client.chdir(dirname)
            self.refresh_files()
            return True
        except Exception as e:
            self._log(f"进入文件夹失败: {e}")
            return False

    def go_to_parent_dir(self) -> bool:
        """返回上级目录"""
        if not self.client:
            self._log("请先连接服务器")
            return False

        try:
            import posixpath
            current_dir = self.client.current_dir
            base_dir = self.client.base_dir
            
            if current_dir == base_dir:
                self._log("已经在基础目录，无法返回上级")
                return False
            
            parent_dir = posixpath.dirname(current_dir)
            if not parent_dir.startswith(base_dir):
                self._log("无法返回上级：会超出允许的目录范围")
                return False
            
            self.client.current_dir = parent_dir
            self.refresh_files()
            self._log(f"已返回上级目录: {parent_dir}")
            return True
        except Exception as e:
            self._log(f"返回上级目录失败: {e}")
            return False

    def upload_file(self, local_path: str) -> bool:
        """上传文件"""
        if not self.client:
            self._log("请先连接服务器")
            return False

        try:
            filename = os.path.basename(local_path)
            self.client.upload(local_path, filename)
            self._log(f"上传成功: {filename}")
            self.refresh_files()
            return True
        except Exception as e:
            self._log(f"上传失败: {e}")
            return False

    def download_file(self, filename: str, local_path: str) -> bool:
        """下载文件"""
        if not self.client:
            self._log("请先连接服务器")
            return False

        try:
            # 确保目录存在
            local_dir = os.path.dirname(local_path)
            if local_dir:
                os.makedirs(local_dir, exist_ok=True)
            
            self.client.download(filename, local_path)
            self._log(f"下载成功: {filename} -> {local_path}")
            return True
        except Exception as e:
            self._log(f"下载失败: {e}")
            return False

    def download_directory(self, dirname: str, local_path: str) -> bool:
        """下载目录"""
        if not self.client:
            self._log("请先连接服务器")
            return False

        try:
            local_path = os.path.join(local_path, dirname)
            self.client.download_dir(dirname, local_path)
            self._log(f"文件夹下载成功: {dirname} -> {local_path}")
            return True
        except Exception as e:
            self._log(f"文件夹下载失败: {e}")
            return False

    def create_file(self, filename: str) -> bool:
        """创建新文件"""
        if not self.client:
            self._log("请先连接服务器")
            return False

        try:
            self.client.create_file(filename)
            self._log(f"新建文件成功: {filename}")
            self.refresh_files()
            return True
        except Exception as e:
            self._log(f"新建文件失败: {e}")
            return False

    def create_directory(self, dirname: str) -> bool:
        """创建新目录"""
        if not self.client:
            self._log("请先连接服务器")
            return False

        try:
            self.client.create_directory(dirname)
            self._log(f"新建文件夹成功: {dirname}")
            self.refresh_files()
            return True
        except Exception as e:
            self._log(f"新建文件夹失败: {e}")
            return False

    def read_file(self, filename: str) -> Optional[str]:
        """读取文件内容"""
        if not self.client:
            self._log("请先连接服务器")
            return None

        try:
            content_bytes = self.client.read_file(filename)
            return FileUtils.decode_file_content(content_bytes)
        except Exception as e:
            self._log(f"读取文件失败: {e}")
            return None

    def write_file(self, filename: str, content: str) -> bool:
        """写入文件内容"""
        if not self.client:
            self._log("请先连接服务器")
            return False

        try:
            self.client.write_file(filename, content)
            self._log(f"文件保存成功: {filename}")
            return True
        except Exception as e:
            self._log(f"文件保存失败: {e}")
            return False

    def get_file_properties(self, filename: str) -> Optional[Dict[str, Any]]:
        """获取文件属性"""
        if not self.client:
            return None

        try:
            import posixpath
            import stat
            from datetime import datetime
            from stat import S_ISDIR
            
            remote_path = posixpath.join(self.client.current_dir, filename)
            file_attr = self.client.sftp.lstat(remote_path)
            
            return {
                'filename': filename,
                'type': "目录" if S_ISDIR(file_attr.st_mode) else "文件",
                'size': file_attr.st_size,
                'size_formatted': FileUtils.format_file_size(file_attr.st_size),
                'permissions': stat.filemode(file_attr.st_mode),
                'owner': str(file_attr.st_uid),
                'group': str(file_attr.st_gid),
                'modified_time': datetime.fromtimestamp(file_attr.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                'access_time': datetime.fromtimestamp(file_attr.st_atime).strftime("%Y-%m-%d %H:%M:%S"),
                'full_path': remote_path
            }
        except Exception as e:
            self._log(f"获取文件属性失败: {e}")
            return None

    def _format_file_list(self, files) -> List[Dict[str, Any]]:
        """格式化文件列表"""
        import stat
        from datetime import datetime
        from stat import S_ISDIR
        
        file_list = []
        for f in files:
            is_dir = S_ISDIR(f.st_mode)
            file_info = {
                'type': "目录" if is_dir else "文件",
                'permissions': stat.filemode(f.st_mode),
                'owner_group': f"{f.st_uid}:{f.st_gid}",
                'size': str(f.st_size),
                'modified_time': datetime.fromtimestamp(f.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
                'filename': f.filename,
                'is_directory': is_dir
            }
            file_list.append(file_info)
        return file_list

    def enter_item(self, index):
        """进入文件或目录"""
        if not self.client:
            self._log("请先连接服务器")
            return
        
        try:
            # 获取当前文件列表
            files = self.client.listdir()
            if index.row() < len(files):
                file_attr = files[index.row()]
                filename = file_attr.filename
                
                # 检查是否为目录
                from stat import S_ISDIR
                if S_ISDIR(file_attr.st_mode):
                    self.change_directory(filename)
                else:
                    self._log(f"选中文件: {filename}")
        except Exception as e:
            self._log(f"操作失败: {e}")

    def show_context_menu(self, position, file_table):
        """显示右键菜单"""
        from PySide6.QtWidgets import QMenu
        from PySide6.QtGui import QAction

        # 获取点击的文件
        current_row = file_table.rowAt(position.y())
        if current_row < 0:
            return

        file_table.selectRow(current_row)
        selected_file = self._get_selected_file_info(current_row)
        if not selected_file:
            return

        # 创建右键菜单
        menu = QMenu()

        # 下载菜单项
        download_action = QAction("下载", None)
        download_action.triggered.connect(lambda: self._download_file_context(selected_file))
        menu.addAction(download_action)

        # 编辑菜单项（仅对文件）
        if not selected_file['is_dir']:
            edit_action = QAction("编辑", None)
            edit_action.triggered.connect(lambda: self._edit_file(selected_file))
            menu.addAction(edit_action)

            # 重命名菜单项
            rename_action = QAction("重命名", None)
            rename_action.triggered.connect(lambda: self._rename_file(selected_file))
            menu.addAction(rename_action)

        # 删除菜单项
        delete_action = QAction("删除", None)
        delete_action.triggered.connect(lambda: self._delete_file(selected_file))
        menu.addAction(delete_action)

        # 分隔符
        menu.addSeparator()

        # 属性菜单项
        properties_action = QAction("属性", None)
        properties_action.triggered.connect(lambda: self._show_properties(selected_file))
        menu.addAction(properties_action)

        # 显示菜单
        menu.exec_(file_table.mapToGlobal(position))

    def _get_selected_file_info(self, row):
        """获取选中行的文件信息"""
        try:
            # 获取文件列表
            files = self.client.listdir() if self.client else []
            if row < len(files):
                file_attr = files[row]
                from stat import S_ISDIR
                return {
                    'name': file_attr.filename,
                    'is_dir': S_ISDIR(file_attr.st_mode),
                    'attr': file_attr
                }
        except Exception as e:
            self._log(f"获取文件信息失败: {e}")
        return None

    def _download_file_context(self, file_info):
        """下载文件（右键菜单用）"""
        if file_info['is_dir']:
            # 下载目录
            from PySide6.QtWidgets import QFileDialog
            local_dir = QFileDialog.getExistingDirectory(None, "选择下载目录")
            if local_dir:
                self.download_directory(file_info['name'], local_dir)
        else:
            # 下载文件
            from PySide6.QtWidgets import QFileDialog
            local_path, _ = QFileDialog.getSaveFileName(None, f"保存文件 {file_info['name']}", file_info['name'])
            if local_path:
                self.download_file(file_info['name'], local_path)

    def _edit_file(self, file_info):
        """编辑文件"""
        try:
            content = self.read_file(file_info['name'])
            if content is not None:
                from ..views.text_editor_dialog import TextEditorDialog
                from ..utils.file_utils import FileUtils
                content_bytes = FileUtils.encode_file_content(content)
                success, new_content = TextEditorDialog.edit_file_content(file_info['name'], content_bytes, None)
                if success:
                    self.write_file(file_info['name'], FileUtils.decode_file_content(new_content))
        except Exception as e:
            self._log(f"编辑文件失败: {e}")

    def _rename_file(self, file_info):
        """重命名文件"""
        from PySide6.QtWidgets import QInputDialog
        new_name, ok = QInputDialog.getText(None, "重命名", f"将 '{file_info['name']}' 重命名为:", text=file_info['name'])
        if ok and new_name and new_name != file_info['name']:
            try:
                old_path = file_info['name']
                new_path = new_name
                if self.client:
                    self.client.sftp.rename(old_path, new_path)
                    self._log(f"重命名成功: {old_path} -> {new_path}")
                    self.refresh_files()
            except Exception as e:
                self._log(f"重命名失败: {e}")

    def _delete_file(self, file_info):
        """删除文件"""
        from PySide6.QtWidgets import QMessageBox
        file_type = "目录" if file_info['is_dir'] else "文件"
        reply = QMessageBox.question(None, "确认删除",
                                   f"确定要删除{file_type} '{file_info['name']}' 吗？\n此操作不可撤销！",
                                   QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            try:
                if file_info['is_dir']:
                    # 删除目录（递归）
                    self._delete_directory_recursive(file_info['name'])
                else:
                    # 删除文件
                    if self.client:
                        self.client.sftp.remove(file_info['name'])
                self._log(f"删除成功: {file_info['name']}")
                self.refresh_files()
            except Exception as e:
                self._log(f"删除失败: {e}")

    def _delete_directory_recursive(self, dirname):
        """递归删除目录"""
        if not self.client:
            return

        for item in self.client.sftp.listdir_attr(dirname):
            item_path = f"{dirname}/{item.filename}"
            from stat import S_ISDIR
            if S_ISDIR(item.st_mode):
                self._delete_directory_recursive(item_path)
            else:
                self.client.sftp.remove(item_path)
        self.client.sftp.rmdir(dirname)

    def _show_properties(self, file_info):
        """显示文件属性"""
        properties = self.get_file_properties(file_info['name'])
        if properties:
            info_text = f"""文件名: {properties['filename']}
类型: {properties['type']}
大小: {properties['size_formatted']}
权限: {properties['permissions']}
所有者:组: {properties['owner']}:{properties['group']}
修改时间: {properties['modified_time']}
访问时间: {properties['access_time']}
完整路径: {properties['full_path']}"""

            from PySide6.QtWidgets import QMessageBox
            QMessageBox.information(None, "文件属性", info_text)

    def _log(self, message: str):
        """记录日志"""
        if self.on_log:
            self.on_log(message)
