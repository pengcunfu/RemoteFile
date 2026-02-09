"""
远程中继服务器管理器
通过 SSH 在远程服务器上启动/停止/管理中继服务器
"""

import os
from typing import Optional, Callable


class RemoteRelayManager:
    """远程中继服务器管理器"""

    def __init__(self):
        self.on_log: Optional[Callable[[str], None]] = None

    def log(self, message: str):
        """记录日志"""
        # 过滤掉可能导致编码问题的 emoji
        try:
            # 在 Windows 上测试是否能编码
            message.encode('gbk')
        except UnicodeEncodeError:
            # 如果失败，移除 emoji
            import re
            message = re.sub(r'[^\x00-\x7F]+', '', message)

        if self.on_log:
            self.on_log(message)
        try:
            print(message)
        except:
            pass  # 忽略打印错误

    def _get_relay_script_path(self) -> str:
        """获取中继服务器脚本路径"""
        # 获取当前文件所在目录
        current_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        relay_script_path = os.path.join(current_dir, 'server', 'relay_server.py')
        return relay_script_path

    def _read_relay_script(self) -> str:
        """读取中继服务器脚本内容"""
        script_path = self._get_relay_script_path()
        try:
            with open(script_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            self.log(f"读取脚本失败: {e}")
            raise

    def deploy_and_start(self, ssh_client, host: str, port: int = 5000) -> bool:
        """通过 SSH 部署并启动中继服务器"""
        try:
            self.log("开始部署远程中继服务器...")

            # 1. 读取本地脚本文件
            relay_script = self._read_relay_script()
            self.log("✓ 已读取本地脚本文件")

            # 2. 通过 SFTP 上传脚本到远程服务器
            self.log("上传中继服务器脚本...")

            # 使用 SFTP 上传
            sftp = ssh_client.open_sftp()
            remote_script_path = '/tmp/p2p_relay_server.py'

            try:
                # 直接上传脚本内容
                with sftp.file(remote_script_path, 'w') as f:
                    f.write(relay_script)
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
                start_command = f'''nohup python3 {remote_script_path} --host 0.0.0.0 --port {port} > /tmp/p2p_relay.log 2>&1 & echo $! > /tmp/p2p_relay.pid
echo "STARTED"'''

                stdin, stdout, stderr = ssh_client.exec_command(start_command)
                result = stdout.read().decode().strip()

                if 'STARTED' in result:
                    self.log(f"✓ 中继服务器已启动!")
                    self.log(f"  监听地址: 0.0.0.0:{port}")
                    self.log(f"  日志文件: /tmp/p2p_relay.log")

                    # 等待服务器启动
                    import time
                    time.sleep(2)

                    # 检查进程是否运行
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
