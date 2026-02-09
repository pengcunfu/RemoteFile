"""
P2P 客户端 - 实现类似 SFTP 的文件操作
支持 P2P 直连和中继服务器两种模式
"""

import socket
import threading
import json
import os
import struct
from typing import Optional, Callable, List, Dict, Any
from dataclasses import dataclass
from enum import Enum
from .nat_traversal import NATTraversal, PeerInfo, ConnectionInfo, ConnectionType


class MessageType(Enum):
    """消息类型"""
    # 文件操作
    LIST_FILES = "LIST_FILES"
    LIST_FILES_RESPONSE = "LIST_FILES_RESPONSE"
    UPLOAD_FILE = "UPLOAD_FILE"
    DOWNLOAD_FILE = "DOWNLOAD_FILE"
    FILE_DATA = "FILE_DATA"
    DELETE_FILE = "DELETE_FILE"
    CREATE_DIR = "CREATE_DIR"
    EXEC_COMMAND = "EXEC_COMMAND"
    COMMAND_OUTPUT = "COMMAND_OUTPUT"

    # 剪贴板同步
    CLIPBOARD_SYNC = "CLIPBOARD_SYNC"

    # 控制消息
    HELLO = "HELLO"
    ACK = "ACK"
    ERROR = "ERROR"
    PING = "PING"
    PONG = "PONG"


@dataclass
class P2PMessage:
    """P2P 消息"""
    msg_type: MessageType
    data: Dict[str, Any]
    sequence: int = 0


class P2PClient:
    """P2P 客户端"""

    def __init__(self):
        self.socket: Optional[socket.socket] = None
        self.connection_info: Optional[ConnectionInfo] = None
        self.connected = False
        self.peer_info: Optional[PeerInfo] = None
        self.receive_thread: Optional[threading.Thread] = None
        self.sequence_counter = 0
        self.pending_transfers: Dict[int, Any] = {}

        # 回调函数
        self.on_log: Optional[Callable[[str], None]] = None
        self.on_connected: Optional[Callable] = None
        self.on_disconnected: Optional[Callable] = None
        self.on_file_received: Optional[Callable] = None
        self.on_clipboard_received: Optional[Callable[[str], None]] = None

    def log(self, message: str):
        """记录日志"""
        if self.on_log:
            self.on_log(message)

    def connect(self, peer_id: str,
               target_ip: str,
               target_port: int,
               relay_server: Optional[tuple] = None) -> bool:
        """连接到对等端"""
        try:
            self.log("开始 P2P 连接...")

            # 创建 NAT 穿透管理器
            nat = NATTraversal()
            nat.on_log = self.log

            # 创建对等端信息
            peer_info = PeerInfo(
                peer_id=peer_id,
                public_ip=target_ip,
                public_port=target_port,
                local_ip="",
                local_port=0,
                nat_type=None
            )

            # 尝试 P2P 连接
            connection_info = nat.p2p_connect(
                peer_info,
                relay_server=relay_server,
                timeout=30
            )

            if not connection_info:
                self.log("P2P 连接失败")
                return False

            self.connection_info = connection_info
            self.peer_info = peer_info
            self.socket = nat.local_socket
            self.connected = True

            self.log(f"✓ 连接成功！模式: {connection_info.connection_type.value}")

            # 启动接收线程
            self.receive_thread = threading.Thread(
                target=self._receive_loop,
                daemon=True
            )
            self.receive_thread.start()

            # 发送握手消息
            self._send_message(MessageType.HELLO, {"peer_id": "local"})

            if self.on_connected:
                self.on_connected()

            return True

        except Exception as e:
            self.log(f"连接失败: {e}")
            return False

    def _send_message(self, msg_type: MessageType, data: Dict[str, Any]):
        """发送消息"""
        if not self.socket or not self.connected:
            self.log("未连接")
            return False

        try:
            # 创建消息
            message = P2PMessage(
                msg_type=msg_type,
                data=data,
                sequence=self.sequence_counter
            )
            self.sequence_counter += 1

            # 序列化消息
            msg_dict = {
                "type": msg_type.value,
                "data": data,
                "sequence": message.sequence
            }
            json_data = json.dumps(msg_dict).encode('utf-8')

            # 发送长度（4字节）+ 数据
            length = struct.pack('!I', len(json_data))
            self.socket.sendto(length + json_data,
                             (self.peer_info.public_ip, self.peer_info.public_port))

            return True

        except Exception as e:
            self.log(f"发送消息失败: {e}")
            return False

    def _receive_loop(self):
        """接收循环"""
        while self.connected:
            try:
                # 接收数据
                self.socket.settimeout(5)
                data, addr = self.socket.recvfrom(65536)

                # 解析长度
                if len(data) < 4:
                    continue

                length = struct.unpack('!I', data[:4])[0]
                json_data = data[4:4+length]

                # 解析消息
                msg_dict = json.loads(json_data.decode('utf-8'))
                msg_type = MessageType(msg_dict["type"])
                msg_data = msg_dict["data"]

                # 处理消息
                self._handle_message(msg_type, msg_data, addr)

            except socket.timeout:
                continue
            except Exception as e:
                if self.connected:
                    self.log(f"接收错误: {e}")

    def _handle_message(self, msg_type: MessageType, data: Dict, addr: tuple):
        """处理接收到的消息"""
        try:
            if msg_type == MessageType.HELLO:
                self.log(f"收到握手消息来自 {addr}")

            elif msg_type == MessageType.LIST_FILES_RESPONSE:
                self.log(f"收到文件列表: {len(data.get('files', []))} 个文件")
                # 这里可以触发回调

            elif msg_type == MessageType.FILE_DATA:
                # 处理文件数据
                sequence = data.get('sequence')
                filename = data.get('filename')
                file_data = data.get('data')
                is_complete = data.get('complete', False)

                self.log(f"接收文件块: {filename}")

                if is_complete and self.on_file_received:
                    self.on_file_received(filename, file_data)

            elif msg_type == MessageType.CLIPBOARD_SYNC:
                # 处理剪贴板同步消息
                clipboard_data = data.get('data', '')
                self.log(f"收到剪贴板数据: {len(clipboard_data)} 字节")
                if self.on_clipboard_received:
                    self.on_clipboard_received(clipboard_data)

            elif msg_type == MessageType.ACK:
                self.log("收到确认")

            elif msg_type == MessageType.ERROR:
                error_msg = data.get('error', '未知错误')
                self.log(f"错误: {error_msg}")

        except Exception as e:
            self.log(f"处理消息错误: {e}")

    def list_files(self, path: str = ".") -> bool:
        """列出远程文件"""
        return self._send_message(
            MessageType.LIST_FILES,
            {"path": path}
        )

    def upload_file(self, local_path: str, remote_path: str) -> bool:
        """上传文件"""
        try:
            if not os.path.exists(local_path):
                self.log(f"文件不存在: {local_path}")
                return False

            # 读取文件
            with open(local_path, 'rb') as f:
                file_data = f.read()

            # 分块发送（每块 64KB）
            chunk_size = 64 * 1024
            total_chunks = (len(file_data) + chunk_size - 1) // chunk_size

            self.log(f"开始上传: {local_path} ({len(file_data)} 字节, {total_chunks} 块)")

            for i in range(0, len(file_data), chunk_size):
                chunk = file_data[i:i+chunk_size]
                is_complete = (i + chunk_size >= len(file_data))

                success = self._send_message(
                    MessageType.FILE_DATA,
                    {
                        "filename": remote_path,
                        "data": chunk.hex(),
                        "sequence": i // chunk_size,
                        "total": total_chunks,
                        "complete": is_complete
                    }
                )

                if not success:
                    self.log("上传失败")
                    return False

                self.log(f"上传进度: {min(i+chunk_size, len(file_data))}/{len(file_data)} 字节")

            self.log(f"✓ 上传完成: {remote_path}")
            return True

        except Exception as e:
            self.log(f"上传文件失败: {e}")
            return False

    def download_file(self, remote_path: str, local_path: str) -> bool:
        """下载文件"""
        return self._send_message(
            MessageType.DOWNLOAD_FILE,
            {
                "remote_path": remote_path,
                "local_path": local_path
            }
        )

    def delete_file(self, remote_path: str) -> bool:
        """删除文件"""
        return self._send_message(
            MessageType.DELETE_FILE,
            {"path": remote_path}
        )

    def create_directory(self, remote_path: str) -> bool:
        """创建目录"""
        return self._send_message(
            MessageType.CREATE_DIR,
            {"path": remote_path}
        )

    def execute_command(self, command: str) -> bool:
        """执行远程命令"""
        return self._send_message(
            MessageType.EXEC_COMMAND,
            {"command": command}
        )

    def send_clipboard_data(self, text: str) -> bool:
        """发送剪贴板数据"""
        return self._send_message(
            MessageType.CLIPBOARD_SYNC,
            {"data": text}
        )

    def close(self):
        """关闭连接"""
        self.connected = False
        if self.socket:
            self.socket.close()
        self.log("连接已关闭")


class P2PServerClient:
    """P2P 服务端模式 - 接受连接并提供文件服务"""

    def __init__(self, port: int = 5001, device_id: str = None):
        self.port = port
        self.device_id = device_id or "unknown"
        self.server_socket: Optional[socket.socket] = None
        self.running = False
        self.receive_thread: Optional[threading.Thread] = None
        self.serving_directory: str = "."
        self.peers: Dict[str, tuple] = {}
        self.relay_server: Optional[tuple] = None  # (host, port)

        # 回调
        self.on_log: Optional[Callable[[str], None]] = None

    def log(self, message: str):
        """记录日志"""
        if self.on_log:
            self.on_log(message)

    def start(self, serving_directory: str = ".", relay_server: Optional[tuple] = None) -> bool:
        """启动服务端"""
        try:
            self.serving_directory = serving_directory
            self.relay_server = relay_server
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind(('0.0.0.0', self.port))
            self.running = True

            self.log(f"✓ P2P 服务端启动: 端口 {self.port}")
            self.log(f"✓ 服务目录: {os.path.abspath(serving_directory)}")

            # 如果有中继服务器，注册到中继服务器
            if self.relay_server:
                self._register_to_relay()

            # 启动接收线程
            self.receive_thread = threading.Thread(
                target=self._receive_loop,
                daemon=True
            )
            self.receive_thread.start()

            return True

        except Exception as e:
            self.log(f"启动服务端失败: {e}")
            return False

    def _receive_loop(self):
        """接收循环"""
        while self.running:
            try:
                self.server_socket.settimeout(5)
                data, addr = self.server_socket.recvfrom(65536)

                # 解析消息
                if len(data) >= 4:
                    length = struct.unpack('!I', data[:4])[0]
                    json_data = data[4:4+length]
                    msg_dict = json.loads(json_data.decode('utf-8'))

                    msg_type = MessageType(msg_dict["type"])
                    msg_data = msg_dict["data"]

                    # 处理消息
                    self._handle_message(msg_type, msg_data, addr)

                    # 保存对等端信息
                    if addr not in self.peers.values():
                        peer_id = msg_data.get('peer_id', str(addr))
                        self.peers[peer_id] = addr
                        self.log(f"对等端连接: {peer_id} from {addr}")

            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    self.log(f"接收错误: {e}")

    def _handle_message(self, msg_type: MessageType, data: Dict, addr: tuple):
        """处理消息"""
        try:
            if msg_type == MessageType.HELLO:
                # 握手响应
                self._send_response(MessageType.ACK, {}, addr)

            elif msg_type == MessageType.LIST_FILES:
                # 列出文件
                path = data.get('path', '.')
                files = self._list_directory(path)
                self._send_response(MessageType.LIST_FILES_RESPONSE,
                                  {"files": files}, addr)

            elif msg_type == MessageType.FILE_DATA:
                # 接收上传的文件
                self._handle_file_upload(data, addr)

            elif msg_type == MessageType.DOWNLOAD_FILE:
                # 发送文件
                self._handle_file_download(data, addr)

            elif msg_type == MessageType.DELETE_FILE:
                # 删除文件
                path = data.get('path')
                file_path = os.path.join(self.serving_directory, path)
                if os.path.exists(file_path):
                    os.remove(file_path)
                    self.log(f"删除文件: {path}")

            elif msg_type == MessageType.CREATE_DIR:
                # 创建目录
                path = data.get('path')
                dir_path = os.path.join(self.serving_directory, path)
                os.makedirs(dir_path, exist_ok=True)
                self.log(f"创建目录: {path}")

        except Exception as e:
            self.log(f"处理消息错误: {e}")

    def _send_response(self, msg_type: MessageType, data: Dict, addr: tuple):
        """发送响应"""
        try:
            msg_dict = {
                "type": msg_type.value,
                "data": data,
                "sequence": 0
            }
            json_data = json.dumps(msg_dict).encode('utf-8')
            length = struct.pack('!I', len(json_data))
            self.server_socket.sendto(length + json_data, addr)
        except Exception as e:
            self.log(f"发送响应失败: {e}")

    def _list_directory(self, path: str) -> List[Dict]:
        """列出目录"""
        try:
            full_path = os.path.join(self.serving_directory, path)
            if not os.path.exists(full_path):
                full_path = self.serving_directory

            files = []
            for item in os.listdir(full_path):
                item_path = os.path.join(full_path, item)
                files.append({
                    "name": item,
                    "is_dir": os.path.isdir(item_path),
                    "size": os.path.getsize(item_path) if not os.path.isdir(item_path) else 0
                })
            return files
        except Exception as e:
            self.log(f"列出目录失败: {e}")
            return []

    def _handle_file_upload(self, data: Dict, addr: tuple):
        """处理文件上传"""
        try:
            filename = data.get('filename')
            file_data_hex = data.get('data')
            is_complete = data.get('complete', False)

            # 解码文件数据
            file_data = bytes.fromhex(file_data_hex)

            # 保存文件
            file_path = os.path.join(self.serving_directory, filename)
            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            mode = 'wb' if is_complete else 'ab'
            with open(file_path, mode) as f:
                f.write(file_data)

            if is_complete:
                self.log(f"✓ 文件上传完成: {filename}")

        except Exception as e:
            self.log(f"处理文件上传失败: {e}")

    def _handle_file_download(self, data: Dict, addr: tuple):
        """处理文件下载"""
        try:
            remote_path = data.get('remote_path')
            file_path = os.path.join(self.serving_directory, remote_path)

            if os.path.exists(file_path):
                with open(file_path, 'rb') as f:
                    file_data = f.read()

                # 分块发送
                chunk_size = 64 * 1024
                total_chunks = (len(file_data) + chunk_size - 1) // chunk_size

                for i in range(0, len(file_data), chunk_size):
                    chunk = file_data[i:i+chunk_size]
                    is_complete = (i + chunk_size >= len(file_data))

                    msg_dict = {
                        "type": MessageType.FILE_DATA.value,
                        "data": {
                            "filename": remote_path,
                            "data": chunk.hex(),
                            "sequence": i // chunk_size,
                            "total": total_chunks,
                            "complete": is_complete
                        },
                        "sequence": 0
                    }
                    json_data = json.dumps(msg_dict).encode('utf-8')
                    length = struct.pack('!I', len(json_data))
                    self.server_socket.sendto(length + json_data, addr)

                self.log(f"✓ 文件下载完成: {remote_path}")
            else:
                self.log(f"文件不存在: {remote_path}")

        except Exception as e:
            self.log(f"处理文件下载失败: {e}")

    def _register_to_relay(self):
        """注册到中继服务器"""
        try:
            if not self.relay_server:
                self.log("未配置中继服务器，跳过注册")
                return

            relay_host, relay_port = self.relay_server
            self.log(f"[REGISTRY] 向中继服务器注册设备: {self.device_id} -> {relay_host}:{relay_port}")

            # 创建UDP socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(5)

            # 创建注册消息 - 使用中继服务器期望的格式
            register_msg = {
                "type": "REGISTER",
                "data": {
                    "peer_id": self.device_id
                }
            }

            msg_json = json.dumps(register_msg).encode('utf-8')
            msg_bytes = struct.pack('!I', len(msg_json)) + msg_json

            # 发送注册消息
            sock.sendto(msg_bytes, (relay_host, relay_port))
            self.log(f"[REGISTRY] 已发送注册消息到 {relay_host}:{relay_port}")

            # 等待确认
            try:
                data, _ = sock.recvfrom(65536)
                if len(data) >= 4:
                    length = struct.unpack('!I', data[:4])[0]
                    response = json.loads(data[4:4+length].decode('utf-8'))

                    if response.get("type") == "REGISTERED":
                        self.log(f"[REGISTRY] 已注册到中继服务器: {relay_host}:{relay_port}")
                    else:
                        self.log(f"[REGISTRY] 收到未知响应: {response}")

            except socket.timeout:
                self.log("[REGISTRY] 注册中继服务器超时（未收到响应）")

            sock.close()

        except Exception as e:
            self.log(f"[REGISTRY] 注册到中继服务器失败: {e}")
            import traceback
            self.log(f"[REGISTRY] 错误详情: {traceback.format_exc()}")

    def stop(self):
        """停止服务端"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()
        self.log("服务端已停止")
