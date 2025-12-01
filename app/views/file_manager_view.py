from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, 
                             QHeaderView, QTextEdit, QMenu)
from PySide6.QtCore import Qt
from ..utils.ui_utils import UIUtils

class FileManagerView(QWidget):
    """文件管理界面"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)
        
        # 服务器配置区域
        config_layout = self._create_config_layout()
        layout.addLayout(config_layout)
        
        # 主体区域
        main_layout = self._create_main_layout()
        layout.addLayout(main_layout)
        
        self.setLayout(layout)
    
    def _create_config_layout(self):
        """创建配置区域"""
        config_layout = QHBoxLayout()
        config_layout.setSpacing(8)
        
        # 输入框样式
        input_style = UIUtils.get_input_style()
        button_style = UIUtils.get_button_style("primary")
        success_button_style = UIUtils.get_button_style("success")
        
        # 创建输入控件
        self.ip_input = QLineEdit()
        self.ip_input.setPlaceholderText("服务器IP")
        self.ip_input.setText("8.155.40.179")
        self.ip_input.setStyleSheet(input_style)
        
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("用户名")
        self.user_input.setText("root")
        self.user_input.setStyleSheet(input_style)
        
        self.pwd_input = QLineEdit()
        self.pwd_input.setPlaceholderText("密码")
        self.pwd_input.setEchoMode(QLineEdit.Password)
        self.pwd_input.setText("Bing2003")
        self.pwd_input.setStyleSheet(input_style)
        
        self.temp_dir_input = QLineEdit()
        self.temp_dir_input.setPlaceholderText("临时目录")
        self.temp_dir_input.setText("/root/temp")
        self.temp_dir_input.setStyleSheet(input_style)
        
        # 创建按钮
        self.connect_btn = QPushButton("连接")
        self.connect_btn.setStyleSheet(button_style)
        
        self.upload_btn = QPushButton("上传文件")
        self.upload_btn.setStyleSheet(success_button_style)
        
        self.refresh_btn = QPushButton("刷新")
        self.refresh_btn.setStyleSheet(success_button_style)
        
        self.parent_dir_btn = QPushButton("返回上级")
        self.parent_dir_btn.setStyleSheet(success_button_style)
        
        # 标签样式
        label_style = "font-weight: bold; color: #333; font-size: 13px;"
        
        # 添加到布局
        config_layout.addWidget(QLabel("IP:"))
        config_layout.addWidget(self.ip_input, 2)
        config_layout.addWidget(QLabel("用户名:"))
        config_layout.addWidget(self.user_input, 1)
        config_layout.addWidget(QLabel("密码:"))
        config_layout.addWidget(self.pwd_input, 1)
        config_layout.addWidget(QLabel("临时目录:"))
        config_layout.addWidget(self.temp_dir_input, 2)
        config_layout.addWidget(self.connect_btn, 1)
        config_layout.addWidget(self.upload_btn, 1)
        config_layout.addWidget(self.refresh_btn, 1)
        config_layout.addWidget(self.parent_dir_btn, 1)
        
        return config_layout
    
    def _create_main_layout(self):
        """创建主体区域"""
        main_layout = QHBoxLayout()
        main_layout.setSpacing(15)
        
        # 文件表格
        self.file_table = QTableWidget()
        self.file_table.setColumnCount(6)
        self.file_table.setHorizontalHeaderLabels(["类型", "权限", "所有者:组", "大小", "修改时间", "文件名"])
        self.file_table.horizontalHeader().setStretchLastSection(True)
        self.file_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.file_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.file_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.file_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.file_table.setMinimumWidth(700)
        self.file_table.setMinimumHeight(400)
        self.file_table.setStyleSheet(UIUtils.get_table_style())
        
        # 日志输出
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMinimumWidth(350)
        self.log_output.setStyleSheet(UIUtils.get_text_edit_style(monospace=True))
        
        main_layout.addWidget(self.file_table, 3)
        main_layout.addWidget(self.log_output, 2)
        
        return main_layout
    
    def get_connection_info(self):
        """获取连接信息"""
        return {
            'host': self.ip_input.text(),
            'username': self.user_input.text(),
            'password': self.pwd_input.text(),
            'base_dir': self.temp_dir_input.text() or "/root/temp"
        }
    
    def add_log(self, message: str):
        """添加日志"""
        self.log_output.append(message)
    
    def clear_file_table(self):
        """清空文件表格"""
        self.file_table.setRowCount(0)
    
    def add_file_item(self, row: int, file_type: str, permissions: str, 
                     owner_group: str, size: str, mtime: str, name: str):
        """添加文件项到表格"""
        self.file_table.insertRow(row)
        self.file_table.setItem(row, 0, QTableWidgetItem(file_type))
        self.file_table.setItem(row, 1, QTableWidgetItem(permissions))
        self.file_table.setItem(row, 2, QTableWidgetItem(owner_group))
        self.file_table.setItem(row, 3, QTableWidgetItem(size))
        self.file_table.setItem(row, 4, QTableWidgetItem(mtime))
        self.file_table.setItem(row, 5, QTableWidgetItem(name))
    
    def get_selected_file(self):
        """获取选中的文件"""
        current_row = self.file_table.currentRow()
        if current_row < 0:
            return None
        
        name_item = self.file_table.item(current_row, 5)
        type_item = self.file_table.item(current_row, 0)
        
        if name_item and type_item:
            return {
                'name': name_item.text(),
                'is_dir': type_item.text() == "目录"
            }
        return None
