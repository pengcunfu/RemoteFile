"""
P2P 连接控制器
支持通过 SSH 远程部署中继服务器并建立 P2P 连接
"""

import os
from typing import Optional, Callable, List, Dict, Any
from ..models.p2p_client import P2PClient, P2PServerClient
from ..models.remote_relay_manager import RemoteRelayManager
from ..models.sftp_client import SFTPClient


class P2PController:
    """P2P 连接控制器"""

    def __init__(self):
        self.client: Optional[P2PClient] = None
        self.server: Optional[P2PServerClient] = None
        self.sftp_client: Optional[SFTPClient] = None
        self.relay_manager: Optional[RemoteRelayManager] = None

        # 连接信息
        self.connection_mode: str = ""  # "client" 或 "server"
        self.relay_server: Optional[tuple] = None

        # 回调函数
        self.on_log: Optional[Callable[[str], None]] = None
        self.on_connected: Optional[Callable] = None
        self.on_files_updated: Optional[Callable[[List[Dict[str, Any]]], None]] = None
        self.on_clipboard_received: Optional[Callable[[str], None]] = None

    def _log(self, message: str):
        """记录日志"""
        if self.on_log:
            self.on_log(message)

    def connect_as_client(self,
                         peer_id: str,
                         target_ip: str,
                         target_port: int,
                         relay_host: Optional[str] = None,
                         relay_port: int = 5000,
                         use_ssh_deploy: bool = False,
                         ssh_host: Optional[str] = None,
                         ssh_username: Optional[str] = None,
                         ssh_password: Optional[str] = None) -> bool:
        """以客户端模式连接"""
        try:
            self._log("启动 P2P 客户端模式...")
            self.connection_mode = "client"

            # 如果需要通过 SSH 部署中继服务器
            if use_ssh_deploy and ssh_host and relay_host:
                self._log(f"通过 SSH 部署中继服务器: {relay_host}:{relay_port}")

                # 连接 SSH
                self._log(f"连接 SSH: {ssh_username}@{ssh_host}")
                self.sftp_client = SFTPClient(ssh_host, ssh_username, ssh_password, "/tmp")
                self.sftp_client.connect()

                # 部署中继服务器
                self.relay_manager = RemoteRelayManager()
                self.relay_manager.on_log = self._log

                success = self.relay_manager.deploy_and_start(
                    self.sftp_client.get_ssh_client(),
                    relay_host,
                    relay_port
                )

                if not success:
                    self._log("✗ 中继服务器部署失败")
                    return False

                # 设置中继服务器地址
                self.relay_server = (relay_host, relay_port)
                self._log(f"✓ 中继服务器已就绪: {relay_host}:{relay_port}")

            # 创建 P2P 客户端
            self.client = P2PClient()
            self.client.on_log = self._log
            self.client.on_connected = self._on_connected
            self.client.on_clipboard_received = self._on_clipboard_received

            # 连接到对等端
            self._log(f"连接到对等端: {peer_id} ({target_ip}:{target_port})")

            success = self.client.connect(
                peer_id=peer_id,
                target_ip=target_ip,
                target_port=target_port,
                relay_server=self.relay_server
            )

            if success:
                self._log("✓ P2P 连接成功!")
                return True
            else:
                self._log("✗ P2P 连接失败")
                return False

        except Exception as e:
            self._log(f"✗ 连接失败: {e}")
            return False

    def connect_as_server(self,
                         serving_directory: str = ".",
                         port: int = 5001) -> bool:
        """以服务端模式启动（等待其他节点连接）"""
        try:
            self._log("启动 P2P 服务端模式...")
            self.connection_mode = "server"

            # 创建 P2P 服务端
            self.server = P2PServerClient(port=port)
            self.server.on_log = self._log

            # 启动服务
            success = self.server.start(serving_directory)

            if success:
                self._log(f"✓ P2P 服务端已启动!")
                self._log(f"  监听端口: {port}")
                self._log(f"  服务目录: {os.path.abspath(serving_directory)}")
                self._log(f"  等待其他节点连接...")
                return True
            else:
                self._log("✗ P2P 服务端启动失败")
                return False

        except Exception as e:
            self._log(f"✗ 启动失败: {e}")
            return False

    def deploy_relay_server(self,
                           ssh_host: str,
                           ssh_username: str,
                           ssh_password: str,
                           relay_host: str = "0.0.0.0",
                           relay_port: int = 5000) -> bool:
        """仅部署中继服务器"""
        try:
            self._log("部署远程中继服务器...")

            # 连接 SSH
            self._log(f"连接 SSH: {ssh_username}@{ssh_host}")
            self.sftp_client = SFTPClient(ssh_host, ssh_username, ssh_password, "/tmp")
            self.sftp_client.connect()

            # 部署中继服务器
            self.relay_manager = RemoteRelayManager()
            self.relay_manager.on_log = self._log

            success = self.relay_manager.deploy_and_start(
                self.sftp_client.get_ssh_client(),
                relay_host,
                relay_port
            )

            if success:
                self._log("✓ 中继服务器部署成功")
                return True
            else:
                self._log("✗ 中继服务器部署失败")
                return False

        except Exception as e:
            self._log(f"✗ 部署失败: {e}")
            return False

    def stop_relay_server(self) -> bool:
        """停止中继服务器"""
        try:
            if self.relay_manager and self.sftp_client:
                self._log("停止中继服务器...")
                success = self.relay_manager.stop(self.sftp_client.get_ssh_client())

                if success:
                    self._log("✓ 中继服务器已停止")
                    return True
                else:
                    self._log("✗ 停止失败")
                    return False
            else:
                self._log("没有运行中的中继服务器")
                return False

        except Exception as e:
            self._log(f"✗ 停止失败: {e}")
            return False

    def check_relay_status(self) -> Optional[dict]:
        """检查中继服务器状态"""
        try:
            if self.relay_manager and self.sftp_client:
                return self.relay_manager.check_status(self.sftp_client.get_ssh_client())
            else:
                return None

        except Exception as e:
            self._log(f"检查状态失败: {e}")
            return None

    def _on_connected(self):
        """连接成功回调"""
        self._log("✓ P2P 连接已建立")
        if self.on_connected:
            self.on_connected(self.client if self.client else self.server)

    def _on_clipboard_received(self, data: str):
        """剪贴板数据接收回调"""
        self._log(f"收到剪贴板数据: {len(data)} 字节")
        if self.on_clipboard_received:
            self.on_clipboard_received(data)

    def list_files(self, path: str = ".") -> bool:
        """列出文件"""
        if self.client:
            return self.client.list_files(path)
        elif self.server:
            # 服务端模式下，列出本地文件
            return self._list_local_files(path)
        return False

    def upload_file(self, local_path: str, remote_path: str) -> bool:
        """上传文件"""
        if self.client:
            try:
                self._log(f"上传文件: {local_path} -> {remote_path}")
                success = self.client.upload_file(local_path, remote_path)
                if success:
                    self._log(f"✓ 上传成功")
                return success
            except Exception as e:
                self._log(f"✗ 上传失败: {e}")
                return False
        return False

    def download_file(self, remote_path: str, local_path: str) -> bool:
        """下载文件"""
        if self.client:
            try:
                self._log(f"下载文件: {remote_path} -> {local_path}")
                success = self.client.download_file(remote_path, local_path)
                if success:
                    self._log(f"✓ 下载成功")
                return success
            except Exception as e:
                self._log(f"✗ 下载失败: {e}")
                return False
        return False

    def delete_file(self, remote_path: str) -> bool:
        """删除文件"""
        if self.client:
            try:
                self._log(f"删除文件: {remote_path}")
                success = self.client.delete_file(remote_path)
                if success:
                    self._log(f"✓ 删除成功")
                return success
            except Exception as e:
                self._log(f"✗ 删除失败: {e}")
                return False
        return False

    def create_directory(self, remote_path: str) -> bool:
        """创建目录"""
        if self.client:
            try:
                self._log(f"创建目录: {remote_path}")
                success = self.client.create_directory(remote_path)
                if success:
                    self._log(f"✓ 目录创建成功")
                return success
            except Exception as e:
                self._log(f"✗ 创建目录失败: {e}")
                return False
        return False

    def execute_command(self, command: str) -> bool:
        """执行命令"""
        if self.client:
            try:
                self._log(f"执行命令: {command}")
                success = self.client.execute_command(command)
                return success
            except Exception as e:
                self._log(f"✗ 命令执行失败: {e}")
                return False
        return False

    def _list_local_files(self, path: str) -> List[Dict[str, Any]]:
        """列出本地文件（服务端模式）"""
        try:
            if self.server:
                full_path = os.path.join(self.server.serving_directory, path)
                if not os.path.exists(full_path):
                    full_path = self.server.serving_directory

                files = []
                for item in os.listdir(full_path):
                    item_path = os.path.join(full_path, item)
                    stat_info = os.stat(item_path)

                    files.append({
                        'type': "目录" if os.path.isdir(item_path) else "文件",
                        'permissions': oct(stat_info.st_mode)[-3:],
                        'owner_group': f"{stat_info.st_uid}:{stat_info.st_gid}",
                        'size': str(stat_info.st_size),
                        'modified_time': str(stat_info.st_mtime),
                        'filename': item,
                        'is_directory': os.path.isdir(item_path)
                    })

                if self.on_files_updated:
                    self.on_files_updated(files)

                return files
        except Exception as e:
            self._log(f"列出文件失败: {e}")
            return []

    def disconnect(self):
        """断开连接"""
        if self.client:
            self.client.close()
            self.client = None

        if self.server:
            self.server.stop()
            self.server = None

        if self.sftp_client:
            self.sftp_client.close()
            self.sftp_client = None

        self.relay_server = None
        self._log("连接已断开")

    def get_connection_info(self) -> dict:
        """获取连接信息"""
        return {
            'mode': self.connection_mode,
            'relay_server': self.relay_server,
            'connected': self.client is not None or self.server is not None
        }
