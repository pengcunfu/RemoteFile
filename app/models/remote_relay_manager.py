"""
远程中继服务器管理器
通过 SSH 在远程服务器上启动/停止/管理中继服务器
"""

import os
import tempfile
from typing import Optional, Callable


class RemoteRelayManager:
    """远程中继服务器管理器"""

    def __init__(self):
        self.on_log: Optional[Callable[[str], None]] = None
        self.relay_script = self._get_relay_script()

    def log(self, message: str):
        """记录日志"""
        if self.on_log:
            self.on_log(message)
        print(message)

    def _get_relay_script(self) -> str:
        """获取中继服务器脚本内容"""
        return '''#!/usr/bin/env python3
"""
P2P 中继服务器 - 远程部署版本
"""

import socket
import threading
import json
import struct
from typing import Dict, Tuple
from datetime import datetime, timedelta
import sys
import signal
import atexit


class RelayServer:
    """P2P 中继服务器"""

    def __init__(self, host: str = "0.0.0.0", port: int = 5000):
        self.host = host
        self.port = port
        self.server_socket = None
        self.running = False
        self.peers = {}
        self.sessions = {}
        self.stats = {
            "total_connections": 0,
            "active_connections": 0,
            "bytes_transferred": 0
        }

    def start(self):
        """启动服务器"""
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind((self.host, self.port))
            self.running = True

            print("=" * 60)
            print(f"🚀 P2P 中继服务器启动")
            print(f"📍 监听地址: {self.host}:{self.port}")
            print(f"🕐 启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print("=" * 60)

            # 创建 PID 文件
            with open('/tmp/p2p_relay.pid', 'w') as f:
                f.write(str(os.getpid()))

            # 注册退出处理
            signal.signal(signal.SIGTERM, self._signal_handler)
            signal.signal(signal.SIGINT, self._signal_handler)
            atexit.register(self.cleanup)

            threading.Thread(target=self._receive_loop, daemon=True).start()
            threading.Thread(target=self._cleanup_loop, daemon=True).start()
            threading.Thread(target=self._stats_loop, daemon=True).start()

            # 保持运行
            while self.running:
                try:
                    import time
                    time.sleep(1)
                except KeyboardInterrupt:
                    break

        except Exception as e:
            print(f"❌ 启动失败: {e}")
            sys.exit(1)

    def _signal_handler(self, signum, frame):
        """信号处理器"""
        print(f"\\n收到信号 {signum}，正在关闭服务器...")
        self.stop()

    def _receive_loop(self):
        """接收循环"""
        while self.running:
            try:
                self.server_socket.settimeout(1)
                data, addr = self.server_socket.recvfrom(65536)
                self._handle_message(data, addr)
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    pass

    def _handle_message(self, data: bytes, addr: Tuple[str, int]):
        """处理消息"""
        try:
            if len(data) >= 4:
                length = struct.unpack('!I', data[:4])[0]
                if len(data) >= 4 + length:
                    json_data = data[4:4+length]
                    msg_dict = json.loads(json_data.decode('utf-8'))
                    self._handle_protocol_message(msg_dict, addr)
                    return

            message = data.decode('utf-8')
            self._handle_text_command(message, addr)

        except Exception:
            pass

    def _handle_protocol_message(self, msg_dict: Dict, addr: Tuple[str, int]):
        """处理协议消息"""
        msg_type = msg_dict.get("type")
        msg_data = msg_dict.get("data", {})

        if msg_type == "RELAY":
            target_peer_id = msg_data.get("target_peer_id")
            if target_peer_id in self.peers:
                target_addr = self.peers[target_peer_id]
                self.server_socket.sendto(data, target_addr)
                self.stats["bytes_transferred"] += len(data)

        elif msg_type == "REGISTER":
            peer_id = msg_data.get("peer_id")
            self.peers[peer_id] = addr
            self.stats["total_connections"] += 1
            self.stats["active_connections"] += 1
            print(f"✓ 对等端注册: {peer_id} -> {addr}")

            response = self._create_message("REGISTERED", {"peer_id": peer_id})
            self.server_socket.sendto(response, addr)

    def _handle_text_command(self, message: str, addr: Tuple[str, int]):
        """处理文本命令"""
        if message.startswith("REGISTER:"):
            parts = message.split(":")
            if len(parts) >= 2:
                peer_id = parts[1]
                self.peers[peer_id] = addr
                self.stats["total_connections"] += 1
                self.stats["active_connections"] += 1
                print(f"✓ 对等端注册: {peer_id} -> {addr}")

                response = f"REGISTERED:{peer_id}".encode()
                self.server_socket.sendto(response, addr)

        elif message == "PING":
            response = b"PONG"
            self.server_socket.sendto(response, addr)

        elif message.startswith("KEEPALIVE:"):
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

                for peer_id, session in self.sessions.items():
                    if now - session["last_seen"] > timedelta(minutes=30):
                        expired_peers.append(peer_id)

                for peer_id in expired_peers:
                    if peer_id in self.peers:
                        del self.peers[peer_id]
                        self.stats["active_connections"] -= 1
                        print(f"🗑️  清理过期对等端: {peer_id}")

                import time
                time.sleep(60)

            except Exception as e:
                pass

    def _stats_loop(self):
        """统计信息循环"""
        while self.running:
            try:
                import time
                time.sleep(300)
                if self.running:
                    print("\\n" + "=" * 60)
                    print("📊 服务器统计")
                    print(f"   总连接数: {self.stats['total_connections']}")
                    print(f"   活跃连接: {self.stats['active_connections']}")
                    print(f"   转发字节数: {self.stats['bytes_transferred']:,}")
                    print(f"   注册对等端: {len(self.peers)}")
                    print("=" * 60 + "\\n")
            except Exception:
                pass

    def stop(self):
        """停止服务器"""
        self.running = False
        if self.server_socket:
            self.server_socket.close()
        print("✓ 服务器已停止")

    def cleanup(self):
        """清理资源"""
        try:
            import os
            if os.path.exists('/tmp/p2p_relay.pid'):
                os.remove('/tmp/p2p_relay.pid')
        except:
            pass


def main():
    import argparse
    parser = argparse.ArgumentParser(description="P2P 中继服务器")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址")
    parser.add_argument("--port", type=int, default=5000, help="监听端口")
    args = parser.parse_args()

    server = RelayServer(args.host, args.port)
    server.start()


if __name__ == "__main__":
    main()
'''

    def deploy_and_start(self, ssh_client, host: str, port: int = 5000) -> bool:
        """通过 SSH 部署并启动中继服务器"""
        try:
            self.log("开始部署远程中继服务器...")

            # 1. 创建临时脚本文件
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(self.relay_script)
                temp_script_path = f.name

            try:
                # 2. 通过 SCP 上传脚本到远程服务器
                self.log("上传中继服务器脚本...")

                # 使用 SFTP 上传
                sftp = ssh_client.open_sftp()
                remote_script_path = '/tmp/p2p_relay_server.py'

                try:
                    # 上传脚本
                    sftp.put(temp_script_path, remote_script_path)
                    self.log(f"✓ 脚本已上传到: {remote_script_path}")

                    # 设置执行权限
                    stdin, stdout, stderr = ssh_client.exec_command(f'chmod +x {remote_script_path}')
                    stdout.read()

                    # 3. 停止旧的服务器（如果运行中）
                    self.log("检查是否有运行中的中继服务器...")
                    stdin, stdout, stderr = ssh_client.exec_command(
                        'if [ -f /tmp/p2p_relay.pid ]; then '
                        'pid=$(cat /tmp/p2p_relay.pid); '
                        'if ps -p $pid > /dev/null 2>&1; then '
                        f'echo "STOPPING:$pid"; '
                        'kill $pid 2>/dev/null; '
                        'sleep 1; '
                        'kill -9 $pid 2>/dev/null; '
                        'else '
                        'echo "NOT_RUNNING"; '
                        'fi; '
                        'else '
                        'echo "NOT_RUNNING"; '
                        'fi'
                    )
                    result = stdout.read().decode().strip()

                    if 'STOPPING' in result:
                        self.log("✓ 已停止旧的中继服务器")
                    elif 'NOT_RUNNING' in result:
                        self.log("没有运行中的中继服务器")

                    # 4. 在后台启动新的中继服务器
                    self.log(f"启动中继服务器 (端口 {port})...")

                    # 使用 nohup 在后台运行
                    start_command = f'''
                    nohup python3 {remote_script_path} --host 0.0.0.0 --port {port} \
                        > /tmp/p2p_relay.log 2>&1 &
                    echo $! > /tmp/p2p_relay.pid
                    echo "STARTED"
                    '''

                    stdin, stdout, stderr = ssh_client.exec_command(start_command)
                    result = stdout.read().decode().strip()

                    if 'STARTED' in result or '🚀' in result:
                        self.log(f"✓ 中继服务器已启动!")
                        self.log(f"  监听地址: 0.0.0.0:{port}")
                        self.log(f"  日志文件: /tmp/p2p_relay.log")

                        # 等待服务器启动
                        import time
                        time.sleep(2)

                        # 检查进程是否运行
                        stdin, stdout, stderr = ssh_client.exec_command(
                            f'if [ -f /tmp/p2p_relay.pid ]; then '
                            'pid=$(cat /tmp/p2p_relay.pid); '
                            'if ps -p $pid > /dev/null 2>&1; then '
                            'echo "RUNNING:$pid"; '
                            'else '
                            'echo "NOT_RUNNING"; '
                            'fi; '
                            'else '
                            'echo "NOT_RUNNING"; '
                            'fi'
                        )
                        result = stdout.read().decode().strip()

                        if 'RUNNING' in result:
                            pid = result.split(':')[1]
                            self.log(f"  进程 PID: {pid}")
                            self.log(f"✓ 部署成功!")
                            return True
                        else:
                            self.log("✗ 服务器启动失败")
                            return False
                    else:
                        self.log("✗ 启动命令执行失败")
                        error = stderr.read().decode()
                        if error:
                            self.log(f"错误: {error}")
                        return False

                finally:
                    sftp.close()

            finally:
                # 删除临时文件
                try:
                    os.unlink(temp_script_path)
                except:
                    pass

        except Exception as e:
            self.log(f"✗ 部署失败: {e}")
            return False

    def stop(self, ssh_client) -> bool:
        """停止远程中继服务器"""
        try:
            self.log("停止远程中继服务器...")

            stdin, stdout, stderr = ssh_client.exec_command(
                'if [ -f /tmp/p2p_relay.pid ]; then '
                'pid=$(cat /tmp/p2p_relay.pid); '
                'if ps -p $pid > /dev/null 2>&1; then '
                'echo "STOPPING:$pid"; '
                'kill $pid 2>/dev/null; '
                'sleep 1; '
                'kill -9 $pid 2>/dev/null; '
                'rm -f /tmp/p2p_relay.pid; '
                'echo "STOPPED"; '
                'else '
                'echo "NOT_RUNNING"; '
                'fi; '
                'else '
                'echo "NOT_RUNNING"; '
                'fi'
            )
            result = stdout.read().decode().strip()

            if 'STOPPING' in result or 'STOPPED' in result:
                self.log("✓ 中继服务器已停止")
                return True
            elif 'NOT_RUNNING' in result:
                self.log("中继服务器未运行")
                return True
            else:
                self.log("✗ 停止失败")
                return False

        except Exception as e:
            self.log(f"✗ 停止失败: {e}")
            return False

    def check_status(self, ssh_client) -> dict:
        """检查远程中继服务器状态"""
        try:
            stdin, stdout, stderr = ssh_client.exec_command(
                'if [ -f /tmp/p2p_relay.pid ]; then '
                'pid=$(cat /tmp/p2p_relay.pid); '
                'if ps -p $pid > /dev/null 2>&1; then '
                'echo "RUNNING:$pid"; '
                'else '
                'echo "NOT_RUNNING"; '
                'fi; '
                'else '
                'echo "NOT_RUNNING"; '
                'fi'
            )
            result = stdout.read().decode().strip()

            if 'RUNNING' in result:
                pid = result.split(':')[1]
                return {
                    'running': True,
                    'pid': pid,
                    'status': '运行中'
                }
            else:
                return {
                    'running': False,
                    'pid': None,
                    'status': '未运行'
                }

        except Exception as e:
            return {
                'running': False,
                'pid': None,
                'status': f'错误: {e}'
            }

    def view_logs(self, ssh_client, lines: int = 50) -> str:
        """查看远程中继服务器日志"""
        try:
            stdin, stdout, stderr = ssh_client.exec_command(
                f'if [ -f /tmp/p2p_relay.log ]; then '
                f'tail -n {lines} /tmp/p2p_relay.log; '
                'else '
                'echo "日志文件不存在"; '
                'fi'
            )
            logs = stdout.read().decode()
            return logs

        except Exception as e:
            return f"读取日志失败: {e}"
