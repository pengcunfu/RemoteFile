from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QTextEdit)
from ..utils.ui_utils import UIUtils

class ClipboardView(QWidget):
    """剪贴板监听界面"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # 控制区域
        control_layout = self._create_control_layout()
        layout.addLayout(control_layout)
        
        # 状态显示
        self.status_label = QLabel("监听状态: 未开始")
        self.status_label.setStyleSheet("""
            QLabel {
                background-color: #f5f5f5;
                border: 2px solid #e0e0e0;
                border-radius: 6px;
                padding: 10px 15px;
                font-size: 14px;
                font-weight: bold;
                color: #666;
            }
        """)
        layout.addWidget(self.status_label)
        
        # 历史记录标签
        history_label = QLabel("剪贴板历史:")
        history_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #333; margin-top: 10px;")
        layout.addWidget(history_label)
        
        # 剪贴板历史显示
        self.history_display = QTextEdit()
        self.history_display.setReadOnly(True)
        self.history_display.setStyleSheet(UIUtils.get_text_edit_style(monospace=True))
        layout.addWidget(self.history_display)
        
        self.setLayout(layout)
    
    def _create_control_layout(self):
        """创建控制区域"""
        control_layout = QHBoxLayout()
        control_layout.setSpacing(10)
        
        # 按钮样式
        start_btn_style = UIUtils.get_button_style("success")
        stop_btn_style = UIUtils.get_button_style("danger")
        utility_btn_style = UIUtils.get_button_style("warning")
        
        self.start_btn = QPushButton("开始监听")
        self.start_btn.setStyleSheet(start_btn_style)
        
        self.stop_btn = QPushButton("停止监听")
        self.stop_btn.setStyleSheet(stop_btn_style)
        
        self.clear_btn = QPushButton("清空历史")
        self.clear_btn.setStyleSheet(utility_btn_style)
        
        self.save_btn = QPushButton("保存历史")
        self.save_btn.setStyleSheet(utility_btn_style)
        
        control_layout.addWidget(self.start_btn)
        control_layout.addWidget(self.stop_btn)
        control_layout.addWidget(self.clear_btn)
        control_layout.addWidget(self.save_btn)
        control_layout.addStretch()
        
        return control_layout
    
    def update_status(self, status: str):
        """更新状态显示"""
        self.status_label.setText(status)
    
    def update_history(self, history_text: str):
        """更新历史显示"""
        self.history_display.setPlainText(history_text)
        # 滚动到底部
        from PySide6.QtGui import QTextCursor
        cursor = self.history_display.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.history_display.setTextCursor(cursor)
    
    def clear_history_display(self):
        """清空历史显示"""
        self.history_display.clear()
    
    def set_monitoring_state(self, is_monitoring: bool):
        """设置监听状态"""
        self.start_btn.setEnabled(not is_monitoring)
        self.stop_btn.setEnabled(is_monitoring)
