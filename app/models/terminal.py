from typing import List, Optional, Callable
from .sftp_client import SFTPClient

class Terminal:
    def __init__(self, sftp_client: Optional[SFTPClient] = None):
        self.sftp_client = sftp_client
        self.command_history: List[str] = []
        self.history_index: int = -1
        self.on_output: Optional[Callable[[str], None]] = None
        
        # 交互式命令列表
        self.interactive_commands = [
            'vim', 'vi', 'nano', 'emacs', 'less', 'more', 
            'top', 'htop', 'man', 'ssh', 'su', 'sudo -i'
        ]

    def set_sftp_client(self, sftp_client: SFTPClient):
        """设置SFTP客户端"""
        self.sftp_client = sftp_client

    def execute_command(self, command: str) -> bool:
        """执行命令"""
        if not command.strip():
            return False

        if not self.sftp_client:
            self._output("错误: 未连接到服务器")
            return False

        # 检查是否为交互式命令
        command_parts = command.split()
        if command_parts and any(cmd in command_parts[0] for cmd in self.interactive_commands):
            self._handle_interactive_command(command)
            return False

        # 添加到命令历史
        if command not in self.command_history:
            self.command_history.append(command)
        self.history_index = len(self.command_history)

        # 显示命令提示符
        current_dir = getattr(self.sftp_client, 'current_dir', '~')
        self._output(f"root@server:{current_dir}$ {command}")

        try:
            # 执行命令
            results = self.sftp_client.exec_command(command)
            for result in results:
                self._output(result)
            return True
        except Exception as e:
            if "timeout" in str(e).lower():
                self._output("命令执行超时 (30秒)，可能是交互式命令或长时间运行的程序")
            else:
                self._output(f"命令执行失败: {e}")
            return False

    def _handle_interactive_command(self, command: str):
        """处理交互式命令"""
        current_dir = getattr(self.sftp_client, 'current_dir', '~')
        self._output(f"root@server:{current_dir}$ {command}")
        self._output("警告: 检测到交互式命令，此类命令可能导致终端挂起")
        self._output("建议使用以下替代方案:")
        
        if 'vim' in command or 'vi' in command:
            self._output("  - 使用文件管理器的编辑功能")
            self._output("  - 使用 'cat filename' 查看文件内容")
            self._output("  - 使用 'echo \"content\" > filename' 写入简单内容")
        elif 'less' in command or 'more' in command:
            self._output("  - 使用 'cat filename' 直接显示文件内容")
            self._output("  - 使用 'head -n 20 filename' 显示前20行")
            self._output("  - 使用 'tail -n 20 filename' 显示后20行")
        elif 'top' in command or 'htop' in command:
            self._output("  - 使用 'ps aux' 查看进程列表")
            self._output("  - 使用 'free -h' 查看内存使用")
            self._output("  - 使用 'df -h' 查看磁盘使用")

    def get_previous_command(self) -> Optional[str]:
        """获取历史记录中的上一个命令"""
        if self.command_history and self.history_index > 0:
            self.history_index -= 1
            return self.command_history[self.history_index]
        return None

    def get_next_command(self) -> Optional[str]:
        """获取历史记录中的下一个命令"""
        if self.command_history and self.history_index < len(self.command_history) - 1:
            self.history_index += 1
            return self.command_history[self.history_index]
        elif self.history_index >= len(self.command_history) - 1:
            self.history_index = len(self.command_history)
            return ""
        return None

    def clear_output(self):
        """清空输出"""
        if self.on_output:
            self.on_output("终端已清空")

    def _output(self, text: str):
        """输出文本"""
        if self.on_output:
            self.on_output(text)
