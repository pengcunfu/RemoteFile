"""
P2P 中继服务器
用于在 NAT 打洞失败时转发数据
"""

import socket
import threading
import json
import struct
from typing import Dict, Tuple
from datetime import datetime, timedelta


class RelayServer:
    """P2P 中继服务器"""

    def __init__(self, host: str = "0.0.0.0", port: int = 5000):
        self.host = host
        self.port = port
        self.server_socket: socket.socket = None
        self.running = False

        # 对等端注册表
        self.peers: Dict[str, Tuple[str, int]] = {}

        # 连接会话
        self.sessions: Dict[str, Dict] = {}

        # 统计信息
        self.stats = {
            "total_connections": 0,
            "active_connections": 0,
            "bytes_transferred": 0
        }

    def start(self):
        """启动服务器"""
        try:
            # 创建 UDP socket
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.running = True

            print("=" * 60)
            print(f"[START] P2P Relay Server Started")
            print(f"[ADDR] Listening: {self.host}:{self.port}")
            print(f"[TIME] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print("=" * 60)

            # 启动接收线程
            receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
            receive_thread.start()

            # 启动清理线程
            cleanup_thread = threading.Thread(target=self._cleanup_loop, daemon=True)
            cleanup_thread.start()

            # 启动统计线程
            stats_thread = threading.Thread(target=self._stats_loop, daemon=True)
            stats_thread.start()

        except Exception as e:
            print(f"[ERROR] Start failed: {e}")

    def _receive_loop(self):
        """接收循环"""
        while self.running:
            try:
                # 接收数据
                self.server_socket.settimeout(1)
                data, addr = self.server_socket.recvfrom(65536)

                # 处理消息
                self._handle_message(data, addr)

            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    print(f"[ERROR] Receive error: {e}")

    def _handle_message(self, data: bytes, addr: Tuple[str, int]):
        """处理消息"""
        try:
            # 尝试解析为 JSON 消息
            if len(data) >= 4:
                length = struct.unpack('!I', data[:4])[0]
                if len(data) >= 4 + length:
                    json_data = data[4:4+length]
                    msg_dict = json.loads(json_data.decode('utf-8'))
                    self._handle_protocol_message(msg_dict, addr)
                    return

            # 尝试解析为简单文本命令
            message = data.decode('utf-8')
            self._handle_text_command(message, addr)

        except Exception as e:
            print(f"[WARN] Handle message error: {e}")

    def _handle_protocol_message(self, msg_dict: Dict, addr: Tuple[str, int]):
        """处理协议消息"""
        msg_type = msg_dict.get("type")
        msg_data = msg_dict.get("data", {})

        if msg_type == "RELAY":
            # 转发消息到目标对等端
            target_peer_id = msg_data.get("target_peer_id")
            if target_peer_id in self.peers:
                target_addr = self.peers[target_peer_id]
                self.server_socket.sendto(data, target_addr)
                self.stats["bytes_transferred"] += len(data)
                print(f"[RELAY] Forward: {addr} -> {target_addr}")

        elif msg_type == "REGISTER":
            # 对等端注册
            peer_id = msg_data.get("peer_id")
            self.peers[peer_id] = addr
            self.stats["total_connections"] += 1
            self.stats["active_connections"] += 1
            print(f"[REGISTER] Peer registered: {peer_id} -> {addr}")

            # 发送确认
            response = self._create_message("REGISTERED", {"peer_id": peer_id})
            self.server_socket.sendto(response, addr)

        elif msg_type == "QUERY":
            # 查询对等端地址
            device_id = msg_dict.get("device_id")
            if device_id in self.peers:
                peer_addr = self.peers[device_id]
                response = self._create_message("QUERY_RESPONSE", {
                    "found": True,
                    "device_id": device_id,
                    "ip": peer_addr[0],
                    "port": peer_addr[1]
                })
                print(f"[QUERY] Device found: {device_id} -> {peer_addr}")
            else:
                response = self._create_message("QUERY_RESPONSE", {
                    "found": False,
                    "device_id": device_id
                })
                print(f"[QUERY] Device not found: {device_id}")

            self.server_socket.sendto(response, addr)

    def _handle_text_command(self, message: str, addr: Tuple[str, int]):
        """处理文本命令"""
        if message.startswith("REGISTER:"):
            # 注册命令: REGISTER:peer_id
            parts = message.split(":")
            if len(parts) >= 2:
                peer_id = parts[1]
                self.peers[peer_id] = addr
                self.stats["total_connections"] += 1
                self.stats["active_connections"] += 1
                print(f"[REGISTER] Peer registered: {peer_id} -> {addr}")

                # 发送确认
                response = f"REGISTERED:{peer_id}".encode()
                self.server_socket.sendto(response, addr)

        elif message.startswith("CONNECT:"):
            # 连接命令: CONNECT:target_peer_id
            parts = message.split(":")
            if len(parts) >= 2:
                target_peer_id = parts[1]
                if target_peer_id in self.peers:
                    target_addr = self.peers[target_peer_id]
                    print(f"[CONNECT] Forward connection: {addr} -> {target_addr}")

                    # 通知目标对等端
                    forward_msg = f"INCOMING:{addr[0]}:{addr[1]}".encode()
                    self.server_socket.sendto(forward_msg, target_addr)
                else:
                    print(f"[WARN] Target peer not found: {target_peer_id}")

        elif message == "PING":
            # 心跳检测
            response = b"PONG"
            self.server_socket.sendto(response, addr)

        elif message.startswith("KEEPALIVE:"):
            # 保持连接
            peer_id = message.split(":")[1]
            if peer_id in self.peers:
                self.sessions[peer_id] = {
                    "last_seen": datetime.now(),
                    "addr": addr
                }

    def _create_message(self, msg_type: str, data: Dict) -> bytes:
        """创建消息"""
        msg_dict = {
            "type": msg_type,
            "data": data
        }
        json_data = json.dumps(msg_dict).encode('utf-8')
        length = struct.pack('!I', len(json_data))
        return length + json_data

    def _cleanup_loop(self):
        """清理过期会话"""
        while self.running:
            try:
                now = datetime.now()
                expired_peers = []

                # 清理 30 分钟未活动的对等端
                for peer_id, session in self.sessions.items():
                    if now - session["last_seen"] > timedelta(minutes=30):
                        expired_peers.append(peer_id)

                for peer_id in expired_peers:
                    if peer_id in self.peers:
                        del self.peers[peer_id]
                        self.stats["active_connections"] -= 1
                        print(f"[CLEANUP] Expired peer: {peer_id}")

                threading.Event().wait(60)  # 每分钟检查一次

            except Exception as e:
                print(f"[WARN] Cleanup error: {e}")

    def _stats_loop(self):
        """统计信息循环"""
        while self.running:
            try:
                threading.Event().wait(300)  # 每 5 分钟输出一次
                if self.running:
                    print("\n" + "=" * 60)
                    print("[STATS] Server Statistics")
                    print(f"   Total connections: {self.stats['total_connections']}")
                    print(f"   Active connections: {self.stats['active_connections']}")
                    print(f"   Bytes transferred: {self.stats['bytes_transferred']:,}")
                    print(f"   Registered peers: {len(self.peers)}")
                    print("=" * 60 + "\n")
            except Exception as e:
                print(f"[WARN] Stats error: {e}")

    def stop(self):
        """Stop server"""
        print("\n[STOP] Stopping server...")
        self.running = False
        if self.server_socket:
            self.server_socket.close()
        print("[STOP] Server stopped")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="P2P 中继服务器")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址")
    parser.add_argument("--port", type=int, default=5000, help="监听端口")

    args = parser.parse_args()

    server = RelayServer(args.host, args.port)
    server.start()

    try:
        print("\n按 Ctrl+C 停止服务器...")
        while True:
            threading.Event().wait(1)
    except KeyboardInterrupt:
        server.stop()


if __name__ == "__main__":
    main()
