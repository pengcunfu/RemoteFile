import re
from typing import List, Optional, Callable
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
                             QLineEdit, QPushButton, QLabel, QScrollArea,
                             QFrame, QSizePolicy)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QTextCursor, QFont, QColor, QPalette, QTextCharFormat, QPainter, QMouseEvent


class TerminalOutput(QTextEdit):
    """自定义终端输出组件 - 支持直接输入"""

    command_entered = Signal(str)  # 命令输入信号

    def __init__(self):
        super().__init__()
        self.setReadOnly(False)  # 允许编辑以支持直接输入
        self._setup_appearance()
        self.command_history = []
        self.history_index = -1
        self.current_input = ""
        self.prompt_marker = "$ "  # 提示符
        self.is_at_end = True  # 是否在文档末尾

    def _setup_appearance(self):
        """设置终端外观"""
        # 设置等宽字体
        font = QFont("Consolas", 10)
        if not font.exactMatch():
            font = QFont("Courier New", 10)
        self.setFont(font)

        # 设置深色主题样式
        self.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #ffffff;
                border: 1px solid #3c3c3c;
                border-radius: 4px;
                selection-background-color: #264f78;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 10pt;
                line-height: 1.2;
            }
            QTextEdit:focus {
                border-color: #007acc;
                outline: none;
            }
        """)

        # 设置滚动条样式
        self.verticalScrollBar().setStyleSheet("""
            QScrollBar:vertical {
                background-color: #2d2d2d;
                width: 12px;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background-color: #555;
                border-radius: 6px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #666;
            }
        """)

    def append_text(self, text: str, color: str = None, is_command: bool = False, is_error: bool = False):
        """添加文本到终端"""
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.End)

        # 保存当前格式
        original_format = cursor.charFormat()

        # 设置文本格式
        if color:
            text_format = QTextCharFormat()
            text_format.setForeground(QColor(color))
            cursor.setCharFormat(text_format)
        elif is_error:
            text_format = QTextCharFormat()
            text_format.setForeground(QColor("#ff6b6b"))
            cursor.setCharFormat(text_format)
        elif is_command:
            text_format = QTextCharFormat()
            text_format.setForeground(QColor("#4ec9b0"))
            cursor.setCharFormat(text_format)

        # 插入文本
        cursor.insertText(text)

        # 恢复原始格式
        cursor.setCharFormat(original_format)

        # 移动光标到末尾
        self.moveCursor(QTextCursor.End)
        self.is_at_end = True
        self.current_input = ""  # 清空当前输入

    def keyPressEvent(self, event):
        """处理键盘事件"""
        cursor = self.textCursor()
        text = self.toPlainText()

        # 检查是否有文本选中
        if cursor.hasSelection():
            # 如果有选中文本，允许正常的编辑行为
            super().keyPressEvent(event)
            self._update_cursor_state()
            return

        # 检查是否在最后一行
        if '\n' in text:
            last_newline_pos = text.rfind('\n')
            current_pos = cursor.position()
            if current_pos <= last_newline_pos:
                # 如果不在最后一行，移动光标到末尾
                self.moveCursor(QTextCursor.End)
                self.is_at_end = True
                self.current_input = ""
                return

        cursor.movePosition(QTextCursor.End)
        self._update_cursor_state()

        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            # 处理回车键
            text = self.toPlainText()
            lines = text.split('\n')
            if lines:
                last_line = lines[-1]
                # 提取命令（移除提示符）
                if self.prompt_marker in last_line:
                    prompt_pos = last_line.find(self.prompt_marker) + len(self.prompt_marker)
                    command = last_line[prompt_pos:].strip()

                    # 添加换行并执行命令
                    self.append_text('\n')

                    if command:
                        self.command_history.append(command)
                        self.history_index = len(self.command_history)
                        self.command_entered.emit(command)
                    else:
                        # 空命令，直接显示新提示符
                        self.append_prompt()
                else:
                    # 没有找到提示符，添加新提示符
                    self.append_text('\n')
                    self.append_prompt()

        elif event.key() == Qt.Key_Up:
            # 历史命令上一条
            if self.command_history and self.history_index > 0:
                self.history_index -= 1
                self._replace_current_input(self.command_history[self.history_index])

        elif event.key() == Qt.Key_Down:
            # 历史命令下一条
            if self.history_index < len(self.command_history) - 1:
                self.history_index += 1
                self._replace_current_input(self.command_history[self.history_index])
            else:
                self.history_index = len(self.command_history)
                self._replace_current_input("")

        elif event.key() == Qt.Key_Left:
            # 处理左箭头，不能越过提示符
            cursor = self.textCursor()
            text = self.toPlainText()
            current_line_pos = text.rfind('\n') + 1 if '\n' in text else 0
            prompt_end_pos = current_line_pos + len(self.prompt_marker)

            if cursor.position() > prompt_end_pos:
                super().keyPressEvent(event)
            else:
                event.accept()

        elif event.key() == Qt.Key_Backspace:
            # 处理退格键
            cursor = self.textCursor()
            text = self.toPlainText()
            current_line_pos = text.rfind('\n') + 1 if '\n' in text else 0
            prompt_end_pos = current_line_pos + len(self.prompt_marker)

            if cursor.position() > prompt_end_pos:
                super().keyPressEvent(event)
            else:
                event.accept()

        elif event.key() == Qt.Key_Delete:
            # 处理删除键
            cursor = self.textCursor()
            text = self.toPlainText()
            current_line_pos = text.rfind('\n') + 1 if '\n' in text else 0
            prompt_end_pos = current_line_pos + len(self.prompt_marker)

            if cursor.position() >= prompt_end_pos:
                super().keyPressEvent(event)
            else:
                event.accept()

        elif event.key() == Qt.Key_Home:
            # Home键移动到提示符后
            cursor = self.textCursor()
            text = self.toPlainText()
            current_line_pos = text.rfind('\n') + 1 if '\n' in text else 0
            prompt_end_pos = current_line_pos + len(self.prompt_marker)
            cursor.setPosition(prompt_end_pos)
            self.setTextCursor(cursor)
            event.accept()

        elif event.key() == Qt.Key_C and event.modifiers() == Qt.ControlModifier:
            # Ctrl+C 清屏
            self.clear()
            event.accept()

        elif event.key() == Qt.Key_Tab:
            # Tab补全
            event.accept()
            # 这里可以实现命令补全逻辑
            self._handle_completion()

        else:
            # 普通按键
            super().keyPressEvent(event)
            # 更新光标和输入状态
            self._update_cursor_state()

    def _replace_current_input(self, new_input: str):
        """替换当前输入"""
        text = self.toPlainText()
        if text.rfind('\n') != -1:
            lines = text.split('\n')
            lines[-1] = f"{self.prompt_marker}{new_input}"
            self.setPlainText('\n'.join(lines))
        else:
            self.setPlainText(f"{self.prompt_marker}{new_input}")
        self.current_input = new_input
        self.moveCursor(QTextCursor.End)

    def _handle_completion(self):
        """处理Tab补全"""
        # 简单的命令补全
        if self.current_input.startswith("ls"):
            self._replace_current_input("ls -la")
        elif self.current_input.startswith("cd"):
            self._replace_current_input("cd ")
        elif self.current_input.startswith("cat"):
            self._replace_current_input("cat ")
        elif self.current_input.startswith("pwd"):
            self._replace_current_input("pwd")
        elif self.current_input.startswith("echo"):
            self._replace_current_input("echo ")

    def _update_cursor_state(self):
        """更新光标状态和当前输入"""
        cursor = self.textCursor()
        text = self.toPlainText()

        # 更新是否在末尾的状态
        self.is_at_end = cursor.position() >= len(text)

        # 更新当前输入内容
        if text.rfind('\n') != -1:
            last_line = text.split('\n')[-1]
            if self.prompt_marker in last_line:
                prompt_pos = last_line.find(self.prompt_marker) + len(self.prompt_marker)
                self.current_input = last_line[prompt_pos:]
            else:
                self.current_input = last_line
        else:
            if self.prompt_marker in text:
                prompt_pos = text.find(self.prompt_marker) + len(self.prompt_marker)
                self.current_input = text[prompt_pos:]
            else:
                self.current_input = text

    def mousePressEvent(self, event: QMouseEvent):
        """处理鼠标按下事件"""
        # 允许文字选择
        super().mousePressEvent(event)
        self._update_cursor_state()

    def mouseReleaseEvent(self, event: QMouseEvent):
        """处理鼠标释放事件"""
        # 允许文字选择
        super().mouseReleaseEvent(event)
        self._update_cursor_state()

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        """处理鼠标双击事件"""
        # 允许文字选择
        super().mouseDoubleClickEvent(event)
        self._update_cursor_state()

    def mouseMoveEvent(self, event: QMouseEvent):
        """处理鼠标移动事件"""
        # 允许文字选择
        super().mouseMoveEvent(event)

    def focusInEvent(self, event):
        """处理焦点进入事件"""
        super().focusInEvent(event)
        self._update_cursor_state()

    def focusOutEvent(self, event):
        """处理焦点离开事件"""
        super().focusOutEvent(event)
        self._update_cursor_state()

    def append_command(self, command: str):
        """添加命令到终端历史"""
        self.append_text(f"\n$ {command}", is_command=True)

    def append_output(self, output: str, is_error: bool = False):
        """添加命令输出"""
        if output.strip():
            for line in output.split('\n'):
                if line.strip():
                    self.append_text(f"{line}\n", is_error=is_error)

    def append_prompt(self, current_dir: str = "~"):
        """添加提示符"""
        # 使用CMD风格的提示符格式
        prompt_text = f"[{current_dir}]{self.prompt_marker}"
        self.append_text(prompt_text, color="#4ec9b0")

    def get_current_input(self):
        """获取当前输入内容"""
        text = self.toPlainText()
        if text.rfind('\n') != -1:
            last_line = text.split('\n')[-1]
            if last_line.startswith(self.prompt_marker):
                return last_line[len(self.prompt_marker):].strip()
        return ""

    def clear_input(self):
        """清空当前输入"""
        self._replace_current_input("")

    def set_prompt(self, directory: str):
        """设置提示符和目录"""
        self.prompt_marker = f"[{directory}]"  # 改变提示符格式
        self.current_directory = directory
        # 更新最后一行的提示符
        text = self.toPlainText()
        if text.rfind('\n') != -1:
            lines = text.split('\n')
            current_last = lines[-1]
            # 找到旧的提示符位置
            old_prompt_pos = current_last.rfind("$ ")
            if old_prompt_pos != -1:
                # 替换提示符
                lines[-1] = f"{self.prompt_marker}{current_last[old_prompt_pos+2:]}"
            else:
                lines[-1] = f"{self.prompt_marker}"
            self.setPlainText('\n'.join(lines))
        else:
            self.setPlainText(f"{self.prompt_marker}")
        self.current_input = ""
        self.moveCursor(QTextCursor.End)


class StatusBar(QLabel):
    """状态栏组件"""

    def __init__(self):
        super().__init__()
        self.setStyleSheet("""
            QLabel {
                background-color: #2d2d2d;
                color: #cccccc;
                border: 1px solid #3c3c3c;
                border-radius: 3px;
                padding: 4px 8px;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 9pt;
            }
        """)
        self.setText("就绪")
        self.setMinimumHeight(20)


class AdvancedTerminal(QWidget):
    """高级终端组件 - 支持CMD风格的终端操作"""

    # 定义信号用于与外部通信
    command_executed = Signal(str)  # 命令执行信号
    terminal_cleared = Signal()      # 终端清空信号

    def __init__(self):
        super().__init__()
        self.is_connected = False
        self.current_directory = "~"
        self.command_executor = None  # 外部命令执行器回调
        self.setup_ui()
        self.setup_connections()

    def setup_ui(self):
        """设置UI布局"""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(8)

        # 标题栏
        title_layout = self._create_title_bar()
        main_layout.addLayout(title_layout)

        # 终端输出区域（现在支持直接输入）
        self.output = TerminalOutput()
        self.output.setMinimumHeight(400)
        main_layout.addWidget(self.output, 1)

        # 状态栏
        self.status_bar = StatusBar()
        main_layout.addWidget(self.status_bar)

        self.setLayout(main_layout)

    def _create_title_bar(self):
        """创建标题栏"""
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # 终端标题
        title = QLabel("高级终端")
        title.setStyleSheet("""
            QLabel {
                color: #cccccc;
                font-weight: bold;
                font-size: 11pt;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
        """)

        # 连接状态指示器
        self.connection_indicator = QLabel("● 未连接")
        self.connection_indicator.setStyleSheet("""
            QLabel {
                color: #ff6b6b;
                font-size: 9pt;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
        """)

        # 快捷操作按钮
        self.clear_btn = QPushButton("清屏")
        self.clear_btn.setFixedSize(60, 24)
        self.clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #3c3c3c;
                color: #ffffff;
                border: 1px solid #555;
                border-radius: 3px;
                font-size: 9pt;
                padding: 2px;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
            QPushButton:pressed {
                background-color: #2a2a2a;
            }
        """)

        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(self.connection_indicator)
        layout.addWidget(self.clear_btn)

        return layout

    
    def setup_connections(self):
        """设置信号连接"""
        # 直接连接到终端输出的命令输入信号
        self.output.command_entered.connect(self.on_command_entered)
        self.clear_btn.clicked.connect(self.clear_output)

    def set_command_executor(self, executor: Callable[[str], None]):
        """设置命令执行器回调函数"""
        self.command_executor = executor

    def set_connected(self, connected: bool):
        """设置连接状态"""
        self.is_connected = connected
        self.update_connection_status(connected)
        if connected:
            self.append_welcome_message()

    def set_terminal_controller(self, controller):
        """兼容旧接口的终端控制器设置方法"""
        if controller:
            # 设置连接状态
            self.set_connected(True)

            # 设置命令执行器
            def executor(command: str):
                try:
                    controller.execute_command(command)
                except Exception as e:
                    self.append_error(f"执行命令失败: {str(e)}")

                # 命令执行完成后调用command_completed
                self.command_completed()

            self.set_command_executor(executor)

            # 设置输出回调
            if hasattr(controller, 'on_output'):
                original_output = controller.on_output
                def output_handler(text: str):
                    self.append_output(text)
                    if original_output:
                        original_output(text)
                controller.on_output = output_handler

            # 设置状态回调
            if hasattr(controller, 'on_status_changed'):
                original_status = controller.on_status_changed
                def status_handler(status: str):
                    self.update_status(status)
                    if original_status:
                        original_status(status)
                controller.on_status_changed = status_handler
        else:
            self.set_connected(False)

    def on_command_entered(self, command: str):
        """处理命令输入"""
        if not self.is_connected:
            self.append_error("错误: 未连接到服务器")
            self.command_completed()
            return

        # 执行命令
        self.output.setEnabled(False)

        # 通过信号或回调执行命令
        if self.command_executor:
            try:
                self.command_executor(command)  # executor内部会调用command_completed
            except Exception as e:
                self.append_error(f"执行命令失败: {str(e)}")
                # 即使出错也要调用command_completed以显示新提示符
                self.command_completed()
        else:
            # 发射信号
            self.command_executed.emit(command)
            # 模拟命令执行完成（外部需要调用 set_command_completed）
            self.command_completed()

    def execute_current_command(self):
        """执行当前输入的命令（兼容旧接口）"""
        command = self.output.get_current_input()
        if command:
            self.on_command_entered(command)

    def append_output(self, text: str):
        """添加输出"""
        if text:
            self.output.append_output(text)

    def command_completed(self):
        """命令执行完成后的回调，自动添加新提示符"""
        self.output.append_text('\n')
        self.output.append_prompt(self.current_directory)
        self.output.setFocus()
        # 确保光标可见并设置到正确位置
        self.output.ensureCursorVisible()
        # 重置输入状态
        self.output.current_input = ""
        self.output.is_at_end = True

    def append_error(self, text: str):
        """添加错误信息"""
        self.output.append_output(text, is_error=True)

    def append_welcome_message(self):
        """添加欢迎信息"""
        welcome_text = """
╔══════════════════════════════════════════════════════════════╗
║                    高级终端 v2.0                              ║
║                支持CMD风格操作的专业终端                        ║
╚══════════════════════════════════════════════════════════════╝

输入 'help' 查看可用命令，使用方向键浏览命令历史
"""
        self.output.append_text(welcome_text.strip())
        self.output.append_prompt()

    def clear_output(self):
        """清空输出"""
        self.output.clear()
        self.output.append_prompt()
        self.status_bar.setText("已清屏")

    def update_status(self, status: str):
        """更新状态"""
        self.status_bar.setText(status)

    def update_connection_status(self, connected: bool):
        """更新连接状态"""
        if connected:
            self.connection_indicator.setText("● 已连接")
            self.connection_indicator.setStyleSheet("""
                QLabel {
                    color: #4ec9b0;
                    font-size: 9pt;
                    font-family: 'Segoe UI', Arial, sans-serif;
                }
            """)
            self.output.setEnabled(True)
        else:
            self.connection_indicator.setText("● 未连接")
            self.connection_indicator.setStyleSheet("""
                QLabel {
                    color: #ff6b6b;
                    font-size: 9pt;
                    font-family: 'Segoe UI', Arial, sans-serif;
                }
            """)
            self.output.setEnabled(False)

    def set_directory(self, directory: str):
        """设置当前目录"""
        self.current_directory = directory
        self.output.append_prompt(directory)

    def focusInput(self):
        """聚焦到终端输入区域"""
        self.output.setFocus()

    def keyPressEvent(self, event):
        """处理键盘快捷键"""
        if event.key() == Qt.Key_L and event.modifiers() == Qt.ControlModifier:
            self.clear_output()
        else:
            super().keyPressEvent(event)