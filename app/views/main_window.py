import sys
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QTabWidget
from PySide6.QtGui import QGuiApplication
from PySide6.QtCore import Qt

from .file_manager_view import FileManagerView
from .clipboard_view import ClipboardView
from .terminal_view import TerminalView
from ..controllers.sftp_controller import SFTPController
from ..controllers.clipboard_controller import ClipboardController
from ..controllers.terminal_controller import TerminalController
from ..utils.ui_utils import UIUtils

class MainWindow(QWidget):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("远程文件管理器")
        self.resize(1200, 700)
        self.setMinimumSize(1000, 600)
        
        # 初始化控制器
        self.sftp_controller = SFTPController()
        self.clipboard_controller = ClipboardController()
        self.terminal_controller = TerminalController()
        
        # 设置应用程序样式
        self._setup_styles()
        
        # 初始化UI
        self._init_ui()
        
        # 设置窗口居中
        self._center_window()
        
        # 连接控制器之间的通信
        self._connect_controllers()

    def _setup_styles(self):
        """设置应用程序样式"""
        font_family = UIUtils.get_system_font()
        self.setStyleSheet(f"""
            QWidget {{
                background-color: #f8f9fa;
                font-family: {font_family};
            }}
            QDialog {{
                background-color: #ffffff;
            }}
            QMessageBox {{
                background-color: #ffffff;
            }}
        """)

    def _init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # 创建选项卡
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet(UIUtils.get_tab_style())
        
        # 创建各个视图
        self.file_manager_view = FileManagerView()
        self.clipboard_view = ClipboardView()
        self.terminal_view = TerminalView()
        
        # 连接视图和控制器
        self._connect_views_to_controllers()
        
        # 添加选项卡
        self.tab_widget.addTab(self.file_manager_view, "文件管理")
        self.tab_widget.addTab(self.clipboard_view, "剪贴板监听")
        self.tab_widget.addTab(self.terminal_view, "终端")
        
        layout.addWidget(self.tab_widget)
        self.setLayout(layout)

    def _connect_views_to_controllers(self):
        """连接视图和控制器"""
        # 连接文件管理视图
        self.file_manager_view.connect_btn.clicked.connect(self._on_connect_clicked)
        self.file_manager_view.upload_btn.clicked.connect(self.sftp_controller.upload_file)
        self.file_manager_view.refresh_btn.clicked.connect(self.sftp_controller.refresh_files)
        self.file_manager_view.parent_dir_btn.clicked.connect(self.sftp_controller.go_to_parent_dir)
        self.file_manager_view.file_table.doubleClicked.connect(self.sftp_controller.enter_item)
        self.file_manager_view.file_table.customContextMenuRequested.connect(self.sftp_controller.show_context_menu)
        
        # 连接剪贴板视图
        self.clipboard_view.start_btn.clicked.connect(self.clipboard_controller.start_monitoring)
        self.clipboard_view.stop_btn.clicked.connect(self.clipboard_controller.stop_monitoring)
        self.clipboard_view.clear_btn.clicked.connect(self.clipboard_controller.clear_history)
        self.clipboard_view.save_btn.clicked.connect(lambda: self.clipboard_controller.save_history(self))
        
        # 连接终端视图
        self.terminal_view.execute_btn.clicked.connect(self._on_terminal_execute)
        self.terminal_view.clear_btn.clicked.connect(self.terminal_controller.clear_terminal)
        self.terminal_view.command_input.returnPressed.connect(self._on_terminal_execute)
        
        # 设置控制器回调
        self.sftp_controller.on_log = self.file_manager_view.add_log
        self.sftp_controller.on_files_updated = self._update_file_list
        
        self.clipboard_controller.on_status_changed = self.clipboard_view.update_status
        self.clipboard_controller.on_history_updated = self.clipboard_view.update_history
        
        self.terminal_controller.on_output = self.terminal_view.append_output
        self.terminal_controller.on_status_changed = self.terminal_view.update_status

    def _on_connect_clicked(self):
        """连接按钮点击事件"""
        connection_info = self.file_manager_view.get_connection_info()
        self.sftp_controller.connect(**connection_info)

    def _on_terminal_execute(self):
        """终端执行命令"""
        command = self.terminal_view.get_command()
        if command:
            self.terminal_controller.execute_command(command)
            self.terminal_view.clear_command()

    def _update_file_list(self, files):
        """更新文件列表"""
        self.file_manager_view.clear_file_table()
        
        for idx, file_info in enumerate(files):
            # files 现在是格式化后的字典列表
            self.file_manager_view.add_file_item(
                idx, 
                file_info['type'], 
                file_info['permissions'], 
                file_info['owner_group'], 
                file_info['size'], 
                file_info['modified_time'], 
                file_info['filename']
            )

    def _center_window(self):
        """将窗口居中显示"""
        screen = QGuiApplication.primaryScreen()
        if screen:
            screen_geometry = screen.geometry()
            window_geometry = self.geometry()
            x = (screen_geometry.width() - window_geometry.width()) // 2
            y = (screen_geometry.height() - window_geometry.height()) // 2
            self.move(x, y)

    def _connect_controllers(self):
        """连接控制器之间的通信"""
        # 当SFTP连接成功时，更新终端控制器
        def on_sftp_connected(sftp_client):
            self.terminal_controller.set_sftp_client(sftp_client)
        
        self.sftp_controller.on_connected = on_sftp_connected

    def closeEvent(self, event):
        """窗口关闭事件"""
        # 停止剪贴板监听
        self.clipboard_controller.stop_monitoring()
        
        # 关闭SFTP连接
        self.sftp_controller.disconnect()
        
        event.accept()


def main():
    """主函数"""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
