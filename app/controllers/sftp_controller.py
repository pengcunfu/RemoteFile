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

    def show_context_menu(self, position):
        """显示右键菜单"""
        # 这个方法需要与UI视图配合实现
        # 暂时只记录日志
        self._log("右键菜单功能待实现")

    def _log(self, message: str):
        """记录日志"""
        if self.on_log:
            self.on_log(message)
