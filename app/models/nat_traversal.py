"""
NAT 穿透和 P2P 连接管理器
支持 NAT 打洞和服务器中继两种模式
"""

import socket
import threading
import time
from typing import Optional, Callable, Tuple, Dict
from dataclasses import dataclass
from enum import Enum


class NATType(Enum):
    """NAT 类型"""
    PUBLIC_IP = "公网IP"
    FULL_CONE = "完全锥形NAT"
    RESTRICTED_CONE = "受限锥形NAT"
    PORT_RESTRICTED_CONE = "端口受限锥形NAT"
    SYMMETRIC = "对称NAT"
    UNKNOWN = "未知"


class ConnectionType(Enum):
    """连接类型"""
    P2P_DIRECT = "P2P直连"
    RELAY_SERVER = "服务器中继"


@dataclass
class PeerInfo:
    """对等端信息"""
    peer_id: str
    public_ip: str
    public_port: int
    local_ip: str
    local_port: int
    nat_type: NATType


@dataclass
class ConnectionInfo:
    """连接信息"""
    connection_type: ConnectionType
    local_addr: Tuple[str, int]
    remote_addr: Tuple[str, int]
    relay_server: Optional[Tuple[str, int]] = None


class NATTraversal:
    """NAT 穿透管理器"""

    def __init__(self):
        self.local_socket: Optional[socket.socket] = None
        self.local_port: int = 0
        self.public_ip: str = ""
        self.public_port: int = 0
        self.nat_type: NATType = NATType.UNKNOWN
        self.on_connected: Optional[Callable] = None
        self.on_failed: Optional[Callable] = None
        self.on_log: Optional[Callable[[str], None]] = None

    def log(self, message: str):
        """记录日志"""
        if self.on_log:
            self.on_log(message)

    def create_socket(self, port: int = 0) -> socket.socket:
        """创建 UDP socket"""
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        except:
            pass
        sock.bind(('0.0.0.0', port))
        return sock

    def get_local_info(self) -> Tuple[str, int]:
        """获取本地信息"""
        try:
            # 获取本地 IP
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)

            # 创建 socket 并获取端口
            self.local_socket = self.create_socket(0)
            self.local_port = self.local_socket.getsockname()[1]

            self.log(f"本地地址: {local_ip}:{self.local_port}")
            return local_ip, self.local_port
        except Exception as e:
            self.log(f"获取本地信息失败: {e}")
            raise

    def detect_nat_type(self, stun_server: str, stun_port: int = 3478) -> NATType:
        """检测 NAT 类型"""
        try:
            # 这里简化实现，实际应该使用 STUN 协议
            # 为了演示，我们假设是对称 NAT（最严格的情况）
            self.log("正在检测 NAT 类型...")

            # 尝试连接 STUN 服务器
            stun_sock = self.create_socket(0)

            # 发送 STUN 请求（简化版）
            try:
                stun_sock.settimeout(5)
                stun_sock.sendto(b"STUN_REQUEST", (stun_server, stun_port))

                # 接收响应
                data, addr = stun_sock.recvfrom(1024)
                if data:
                    self.public_ip, self.public_port = addr
                    self.log(f"公网地址: {self.public_ip}:{self.public_port}")

                    # 简单判断：如果公网地址和本地地址不同
                    local_ip = socket.gethostbyname(socket.gethostname())
                    if self.public_ip != local_ip:
                        self.nat_type = NATType.SYMMETRIC
                        self.log(f"NAT 类型: {self.nat_type.value}")
                    else:
                        self.nat_type = NATType.PUBLIC_IP
                        self.log(f"NAT 类型: {self.nat_type.value}")
                else:
                    self.nat_type = NATType.UNKNOWN
                    self.log("无法检测 NAT 类型，假设为对称 NAT")
                    self.nat_type = NATType.SYMMETRIC

            except socket.timeout:
                self.log("STUN 服务器超时，无法检测 NAT 类型")
                self.nat_type = NATType.SYMMETRIC
            finally:
                stun_sock.close()

            return self.nat_type

        except Exception as e:
            self.log(f"检测 NAT 类型失败: {e}")
            self.nat_type = NATType.SYMMETRIC
            return self.nat_type

    def attempt_hole_punching(self, peer_info: PeerInfo,
                            on_success: Callable,
                            on_fail: Callable) -> bool:
        """尝试 NAT 打洞直连"""
        try:
            self.log("开始 NAT 打洞...")
            self.log(f"目标对等端: {peer_info.public_ip}:{peer_info.public_port}")

            # 创建打洞 socket
            punch_socket = self.create_socket(self.local_port)

            # NAT 打洞步骤
            # 1. 发送打洞包到对等端的公网地址
            for i in range(5):
                try:
                    punch_socket.sendto(b"PUNCH", (peer_info.public_ip, peer_info.public_port))
                    self.log(f"发送打洞包 {i+1}/5")
                    time.sleep(0.1)
                except Exception as e:
                    self.log(f"发送打洞包失败: {e}")

            # 2. 等待对等端的响应
            punch_socket.settimeout(10)
            self.log("等待对等端响应...")

            try:
                data, addr = punch_socket.recvfrom(1024)
                if data == b"PUNCH_ACK":
                    self.log(f"打洞成功！收到来自 {addr} 的响应")
                    peer_info.public_ip, peer_info.public_port = addr

                    if on_success:
                        on_success(punch_socket, addr)

                    return True
            except socket.timeout:
                self.log("打洞超时：未收到对等端响应")
                if on_fail:
                    on_fail("打洞超时")
                return False

        except Exception as e:
            self.log(f"NAT 打洞失败: {e}")
            if on_fail:
                on_fail(str(e))
            return False

    def connect_via_relay(self,
                         relay_server: str,
                         relay_port: int,
                         peer_id: str,
                         on_success: Callable,
                         on_fail: Callable) -> bool:
        """通过中继服务器连接"""
        try:
            self.log(f"通过中继服务器连接: {relay_server}:{relay_port}")

            # 创建 socket
            relay_socket = self.create_socket(0)

            # 向中继服务器注册
            register_msg = f"REGISTER:{peer_id}".encode()
            relay_socket.sendto(register_msg, (relay_server, relay_port))
            self.log(f"已向中继服务器注册，Peer ID: {peer_id}")

            # 等待服务器确认
            relay_socket.settimeout(10)
            try:
                data, addr = relay_socket.recvfrom(1024)
                if data.startswith(b"REGISTERED:"):
                    self.log("中继服务器注册成功")

                    if on_success:
                        on_success(relay_socket, addr)

                    return True
            except socket.timeout:
                self.log("中继服务器注册超时")
                if on_fail:
                    on_fail("中继服务器超时")
                return False

        except Exception as e:
            self.log(f"中继连接失败: {e}")
            if on_fail:
                on_fail(str(e))
            return False

    def p2p_connect(self,
                   peer_info: PeerInfo,
                   relay_server: Optional[Tuple[str, int]] = None,
                   timeout: int = 30) -> Optional[ConnectionInfo]:
        """P2P 连接（优先尝试直连，失败则使用中继）"""
        self.log("=" * 50)
        self.log("开始 P2P 连接流程")

        # 获取本地信息
        local_ip, local_port = self.get_local_info()

        # 检测 NAT 类型
        nat_type = self.detect_nat_type("stun.l.google.com", 19302)

        # 创建对等端信息（如果没有提供）
        if not peer_info.public_ip:
            peer_info.public_ip = self.public_ip
            peer_info.public_port = self.public_port
            peer_info.nat_type = nat_type

        connection_info = None

        # 尝试 1: NAT 打洞直连
        self.log("\n[尝试 1/2] NAT 打洞直连")
        punch_success = self.attempt_hole_punching(
            peer_info,
            on_success=lambda sock, addr: self.log("✓ NAT 打洞成功！"),
            on_fail=lambda err: self.log(f"✗ NAT 打洞失败: {err}")
        )

        if punch_success:
            connection_info = ConnectionInfo(
                connection_type=ConnectionType.P2P_DIRECT,
                local_addr=(local_ip, local_port),
                remote_addr=(peer_info.public_ip, peer_info.public_port)
            )
            self.log("✓ 使用 P2P 直连模式")
            return connection_info

        # 尝试 2: 中继服务器
        if relay_server:
            self.log("\n[尝试 2/2] 中继服务器模式")
            relay_success = self.connect_via_relay(
                relay_server[0],
                relay_server[1],
                peer_info.peer_id,
                on_success=lambda sock, addr: self.log("✓ 中继连接成功！"),
                on_fail=lambda err: self.log(f"✗ 中继连接失败: {err}")
            )

            if relay_success:
                connection_info = ConnectionInfo(
                    connection_type=ConnectionType.RELAY_SERVER,
                    local_addr=(local_ip, local_port),
                    remote_addr=(peer_info.public_ip, peer_info.public_port),
                    relay_server=relay_server
                )
                self.log("✓ 使用中继服务器模式")
                return connection_info

        self.log("✗ 所有连接方式均失败")
        return None


class P2PServer:
    """P2P 中继服务器"""

    def __init__(self, host: str = "0.0.0.0", port: int = 5000):
        self.host = host
        self.port = port
        self.server_socket: Optional[socket.socket] = None
        self.peers: Dict[str, Tuple[str, int]] = {}
        self.running = False

    def start(self):
        """启动中继服务器"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.running = True

            print(f"P2P 中继服务器启动: {self.host}:{self.port}")
            print("等待对等端连接...")

            # 启动接收线程
            threading.Thread(target=self._receive_loop, daemon=True).start()

        except Exception as e:
            print(f"启动服务器失败: {e}")

    def _receive_loop(self):
        """接收数据循环"""
        while self.running:
            try:
                data, addr = self.server_socket.recvfrom(4096)
                self._handle_message(data, addr)
            except Exception as e:
                if self.running:
                    print(f"接收数据错误: {e}")

    def _handle_message(self, data: bytes, addr: Tuple[str, int]):
        """处理消息"""
        try:
            message = data.decode()

            if message.startswith("REGISTER:"):
                # 对等端注册
                peer_id = message.split(":")[1]
                self.peers[peer_id] = addr
                print(f"对等端注册: {peer_id} -> {addr}")

                # 发送确认
                response = f"REGISTERED:{peer_id}".encode()
                self.server_socket.sendto(response, addr)

            elif message.startswith("CONNECT:"):
                # 对等端请求连接
                parts = message.split(":")
                peer_id = parts[1]

                if peer_id in self.peers:
                    target_addr = self.peers[peer_id]
                    print(f"转发连接: {addr} -> {target_addr}")

                    # 通知目标对等端
                    forward_msg = f"INCOMING:{addr[0]}:{addr[1]}".encode()
                    self.server_socket.sendto(forward_msg, target_addr)

        except Exception as e:
            print(f"处理消息错误: {e}")

    def stop(self):
        """停止服务器"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()


# 测试代码
if __name__ == "__main__":
    # 测试 NAT 检测
    nat = NATTraversal()
    nat.on_log = print

    nat_type = nat.detect_nat_type("stun.l.google.com", 19302)
    print(f"\n检测到 NAT 类型: {nat_type.value}")

    # 测试启动中继服务器
    # server = P2PServer()
    # server.start()
    # input("按 Enter 停止服务器...")
    # server.stop()
