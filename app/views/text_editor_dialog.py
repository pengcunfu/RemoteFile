from PySide6.QtWidgets import (QDialog, QVBoxLayout, QTextEdit, 
                             QDialogButtonBox, QMessageBox)
from ..utils.ui_utils import UIUtils
from ..utils.file_utils import FileUtils

class TextEditorDialog(QDialog):
    """文本编辑器对话框"""
    
    def __init__(self, filename: str, content: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"编辑文件: {filename}")
        self.setModal(True)
        self.resize(800, 600)
        
        self.init_ui(content)
    
    def init_ui(self, content: str):
        layout = QVBoxLayout()
        
        # 文件内容编辑区
        self.text_edit = QTextEdit()
        self.text_edit.setPlainText(content)
        
        # 设置等宽字体样式
        monospace_font = UIUtils.get_monospace_font()
        self.text_edit.setStyleSheet(f"font-family: {monospace_font}; font-size: 12px;")
        layout.addWidget(self.text_edit)
        
        # 按钮区域
        button_box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
    
    def get_content(self) -> str:
        """获取编辑后的内容"""
        return self.text_edit.toPlainText()
    
    @staticmethod
    def edit_file_content(filename: str, content_bytes: bytes, parent=None) -> tuple[bool, bytes]:
        """编辑文件内容的静态方法"""
        try:
            # 解码文件内容
            content = FileUtils.decode_file_content(content_bytes)
            
            # 打开编辑对话框
            editor = TextEditorDialog(filename, content, parent)
            if editor.exec() == QDialog.Accepted:
                # 获取修改后的内容并编码
                new_content = editor.get_content()
                try:
                    encoded_content = new_content.encode('utf-8')
                except UnicodeEncodeError:
                    encoded_content = new_content.encode('utf-8', errors='replace')
                
                return True, encoded_content
            return False, content_bytes
            
        except Exception as e:
            if parent:
                QMessageBox.critical(parent, "错误", f"编辑文件失败: {e}")
            return False, content_bytes
