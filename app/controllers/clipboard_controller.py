from PySide6.QtCore import QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QMessageBox, QFileDialog
from datetime import datetime
from typing import Optional, Callable
from ..models.clipboard_monitor import ClipboardMonitor

class ClipboardController:
    """剪贴板控制器"""
    
    def __init__(self):
        self.clipboard_monitor = ClipboardMonitor()
        self.clipboard = QGuiApplication.clipboard()
        self.timer = QTimer()
        self.timer.timeout.connect(self._check_clipboard)
        
        # 回调函数
        self.on_status_changed: Optional[Callable[[str], None]] = None
        self.on_history_updated: Optional[Callable[[str], None]] = None
        
        # 设置监听器回调
        self.clipboard_monitor.on_content_changed = self._on_content_changed

    def start_monitoring(self):
        """开始监听剪贴板"""
        self.clipboard_monitor.last_content = self.clipboard.text()
        self.clipboard_monitor.start()
        self.timer.start(500)  # 每500ms检查一次
        
        if self.on_status_changed:
            self.on_status_changed("监听状态: 正在监听")

    def stop_monitoring(self):
        """停止监听剪贴板"""
        self.clipboard_monitor.stop()
        self.timer.stop()
        
        if self.on_status_changed:
            self.on_status_changed("监听状态: 已停止")

    def clear_history(self):
        """清空剪贴板历史"""
        self.clipboard_monitor.clear_history()
        if self.on_history_updated:
            self.on_history_updated("")

    def save_history(self, parent_widget=None) -> bool:
        """保存剪贴板历史到文件"""
        if not self.clipboard_monitor.history:
            if parent_widget:
                QMessageBox.information(parent_widget, "提示", "没有剪贴板历史记录")
            return False
            
        default_filename = f"clipboard_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        file_path, _ = QFileDialog.getSaveFileName(
            parent_widget, 
            "保存剪贴板历史", 
            default_filename, 
            "文本文件 (*.txt)"
        )
        
        if file_path:
            try:
                self.clipboard_monitor.save_history(file_path)
                if parent_widget:
                    QMessageBox.information(parent_widget, "成功", f"剪贴板历史已保存到: {file_path}")
                return True
            except Exception as e:
                if parent_widget:
                    QMessageBox.critical(parent_widget, "错误", f"保存失败: {e}")
                return False
        return False

    def get_history_display(self) -> str:
        """获取历史记录显示文本"""
        history = self.clipboard_monitor.get_recent_history(20)
        if not history:
            return ""
        return "\n" + "="*50 + "\n".join(history)

    def _check_clipboard(self):
        """检查剪贴板内容变化"""
        current_text = self.clipboard.text()
        self.clipboard_monitor.check_content(current_text)

    def _on_content_changed(self, entry_text: str):
        """当剪贴板内容变化时的回调"""
        if self.on_history_updated:
            display_text = self.get_history_display()
            self.on_history_updated(display_text)
