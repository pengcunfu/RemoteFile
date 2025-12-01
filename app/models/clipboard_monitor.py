from datetime import datetime
from typing import List, Optional, Callable

class ClipboardEntry:
    def __init__(self, content: str, timestamp: datetime):
        self.content = content
        self.timestamp = timestamp

    def __str__(self):
        return f"[{self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}] {self.content}"

class ClipboardMonitor:
    def __init__(self):
        self.history: List[ClipboardEntry] = []
        self.last_content: Optional[str] = None
        self.is_monitoring: bool = False
        self.on_content_changed: Optional[Callable[[str], None]] = None

    def start(self):
        """开始监听"""
        self.is_monitoring = True

    def stop(self):
        """停止监听"""
        self.is_monitoring = False

    def check_content(self, current_content: str) -> bool:
        """检查剪贴板内容是否发生变化"""
        if not self.is_monitoring:
            return False

        if current_content and current_content != self.last_content:
            self.last_content = current_content
            entry = ClipboardEntry(current_content, datetime.now())
            self.history.append(entry)
            if self.on_content_changed:
                self.on_content_changed(str(entry))
            return True
        return False

    def clear_history(self):
        """清空历史记录"""
        self.history.clear()

    def get_recent_history(self, limit: int = 20) -> List[str]:
        """获取最近的历史记录"""
        return [str(entry) for entry in reversed(self.history[-limit:])]

    def save_history(self, file_path: str):
        """保存历史记录到文件"""
        if not self.history:
            raise ValueError("没有剪贴板历史记录")

        with open(file_path, 'w', encoding='utf-8-sig') as f:
            f.write("\n" + "="*50 + "\n")
            f.write(("\n" + "="*50 + "\n").join(str(entry) for entry in self.history))
