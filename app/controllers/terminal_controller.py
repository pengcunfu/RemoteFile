from typing import Optional, Callable
from ..models.terminal import Terminal
from ..models.sftp_client import SFTPClient

class TerminalController:
    """终端控制器"""
    
    def __init__(self):
        self.terminal = Terminal()
        
        # 回调函数
        self.on_output: Optional[Callable[[str], None]] = None
        self.on_status_changed: Optional[Callable[[str], None]] = None
        
        # 设置终端输出回调
        self.terminal.on_output = self._on_terminal_output

    def set_sftp_client(self, sftp_client: SFTPClient):
        """设置SFTP客户端"""
        self.terminal.set_sftp_client(sftp_client)
        
        if sftp_client:
            status_text = f"终端状态: 已连接到 {sftp_client.username}@{sftp_client.host}"
            if self.on_status_changed:
                self.on_status_changed(status_text)
            
            self._output(f"\n已连接到服务器 {sftp_client.username}@{sftp_client.host}")
            self._output(f"当前目录: {sftp_client.base_dir}")
        else:
            if self.on_status_changed:
                self.on_status_changed("终端状态: 未连接")

    def execute_command(self, command: str) -> bool:
        """执行命令"""
        return self.terminal.execute_command(command)

    def get_previous_command(self) -> Optional[str]:
        """获取上一个命令"""
        return self.terminal.get_previous_command()

    def get_next_command(self) -> Optional[str]:
        """获取下一个命令"""
        return self.terminal.get_next_command()

    def clear_terminal(self):
        """清空终端"""
        self.terminal.clear_output()

    def _on_terminal_output(self, text: str):
        """终端输出回调"""
        if self.on_output:
            self.on_output(text)

    def _output(self, text: str):
        """输出文本到终端"""
        if self.on_output:
            self.on_output(text)
