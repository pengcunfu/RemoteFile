from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QTextEdit)
from PySide6.QtCore import Qt
from ..utils.ui_utils import UIUtils

class TerminalView(QWidget):
    """终端界面"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # 连接状态显示
        self.status_label = QLabel("终端状态: 未连接")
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
        
        # 终端输出标签
        output_label = QLabel("终端输出:")
        output_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #333; margin-top: 10px;")
        layout.addWidget(output_label)
        
        # 终端输出显示区域
        self.output_display = QTextEdit()
        self.output_display.setReadOnly(True)
        self.output_display.setStyleSheet(UIUtils.get_text_edit_style(monospace=True, dark_theme=True))
        self.output_display.setPlainText("欢迎使用远程终端\n请先在文件管理选项卡中连接服务器\n")
        layout.addWidget(self.output_display, 1)
        
        # 命令输入标签
        input_label = QLabel("命令输入:")
        input_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #333; margin-top: 10px;")
        layout.addWidget(input_label)
        
        # 命令输入区域
        input_layout = self._create_input_layout()
        layout.addLayout(input_layout)
        
        self.setLayout(layout)
    
    def _create_input_layout(self):
        """创建输入区域"""
        input_layout = QHBoxLayout()
        input_layout.setSpacing(10)
        
        # 提示符
        self.prompt_label = QLabel("$")
        monospace_font = UIUtils.get_monospace_font()
        self.prompt_label.setStyleSheet(f"""
            QLabel {{
                font-family: {monospace_font};
                font-weight: bold;
                color: #00ff00;
                background-color: #2d2d2d;
                border: 2px solid #555;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 13px;
            }}
        """)
        
        # 命令输入框
        self.command_input = QLineEdit()
        self.command_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: #2d2d2d;
                color: #ffffff;
                font-family: {monospace_font};
                font-size: 13px;
                border: 2px solid #555;
                border-radius: 6px;
                padding: 8px 12px;
            }}
            QLineEdit:focus {{
                border-color: #00ff00;
                background-color: #333;
            }}
        """)
        self.command_input.setPlaceholderText("输入命令并按回车执行...")
        
        # 按钮
        terminal_btn_style = UIUtils.get_button_style("success")
        clear_btn_style = UIUtils.get_button_style("warning")
        
        self.execute_btn = QPushButton("执行")
        self.execute_btn.setStyleSheet(terminal_btn_style)
        
        self.clear_btn = QPushButton("清屏")
        self.clear_btn.setStyleSheet(clear_btn_style)
        
        input_layout.addWidget(self.prompt_label)
        input_layout.addWidget(self.command_input, 1)
        input_layout.addWidget(self.execute_btn)
        input_layout.addWidget(self.clear_btn)
        
        return input_layout
    
    def update_status(self, status: str):
        """更新状态显示"""
        self.status_label.setText(status)
        if "已连接" in status:
            self.status_label.setStyleSheet("""
                QLabel {
                    background-color: #f5f5f5;
                    border: 2px solid #e0e0e0;
                    border-radius: 6px;
                    padding: 10px 15px;
                    font-size: 14px;
                    font-weight: bold;
                    color: #00aa00;
                }
            """)
        elif "连接失败" in status:
            self.status_label.setStyleSheet("""
                QLabel {
                    background-color: #f5f5f5;
                    border: 2px solid #e0e0e0;
                    border-radius: 6px;
                    padding: 10px 15px;
                    font-size: 14px;
                    font-weight: bold;
                    color: #aa0000;
                }
            """)
    
    def append_output(self, text: str):
        """添加输出文本"""
        self.output_display.append(text)
        # 滚动到底部
        from PySide6.QtGui import QTextCursor
        cursor = self.output_display.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.output_display.setTextCursor(cursor)
    
    def clear_output(self):
        """清空输出"""
        self.output_display.clear()
    
    def get_command(self) -> str:
        """获取命令输入"""
        return self.command_input.text().strip()
    
    def clear_command(self):
        """清空命令输入"""
        self.command_input.clear()
    
    def set_command(self, command: str):
        """设置命令输入"""
        self.command_input.setText(command)
