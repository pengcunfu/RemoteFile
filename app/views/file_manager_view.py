from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QTableWidget, QTableWidgetItem,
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
        """创建工具栏区域"""
        config_layout = QHBoxLayout()
        config_layout.setSpacing(8)

        # 创建按钮
        self.connect_btn = QPushButton("连接服务器")
        self.upload_btn = QPushButton("上传文件")
        self.refresh_btn = QPushButton("刷新")
        self.parent_dir_btn = QPushButton("返回上级")

        # 添加到布局
        config_layout.addWidget(self.connect_btn)
        config_layout.addWidget(self.upload_btn)
        config_layout.addWidget(self.refresh_btn)
        config_layout.addWidget(self.parent_dir_btn)
        config_layout.addStretch()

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
                
        # 日志输出
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMinimumWidth(350)
                
        main_layout.addWidget(self.file_table, 3)
        main_layout.addWidget(self.log_output, 2)
        
        return main_layout
    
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
