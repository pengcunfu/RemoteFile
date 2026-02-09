import sys
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QTabWidget,
                               QMenuBar, QMenu, QMessageBox, QDialog)
from PySide6.QtGui import QGuiApplication, QAction
from PySide6.QtCore import Qt

from .file_manager_view import FileManagerView
from .clipboard_view import ClipboardView
from .p2p_transfer_view import P2PTransferView
from .service_manager_view import ServiceManagerView
from .connect_dialog import ConnectDialog
from ..controllers.sftp_controller import SFTPController
from ..controllers.clipboard_controller import ClipboardController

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
        
          
        # 初始化UI
        self._init_ui()

        # 创建菜单栏
        self._create_menu_bar()

        # 设置窗口居中
        self._center_window()
        
        # 连接控制器之间的通信
        self._connect_controllers()

  
    def _create_menu_bar(self):
        """创建菜单栏"""
        menubar = QMenuBar(self)

        # 文件菜单
        file_menu = menubar.addMenu('文件(&F)')

        # 连接菜单项
        connect_action = QAction('连接服务器(&C)', self)
        connect_action.setShortcut('Ctrl+C')
        connect_action.setStatusTip('连接到SFTP服务器')
        connect_action.triggered.connect(self._on_connect_clicked)
        file_menu.addAction(connect_action)

        file_menu.addSeparator()

        # 上传文件
        upload_action = QAction('上传文件(&U)', self)
        upload_action.setShortcut('Ctrl+U')
        upload_action.setStatusTip('上传文件到服务器')
        upload_action.triggered.connect(self._on_upload_clicked)
        file_menu.addAction(upload_action)

        file_menu.addSeparator()

        # 退出
        exit_action = QAction('退出(&X)', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.setStatusTip('退出应用程序')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # 编辑菜单
        edit_menu = menubar.addMenu('编辑(&E)')

        # 刷新
        refresh_action = QAction('刷新(&R)', self)
        refresh_action.setShortcut('F5')
        refresh_action.setStatusTip('刷新文件列表')
        refresh_action.triggered.connect(self.sftp_controller.refresh_files)
        edit_menu.addAction(refresh_action)

        # 返回上级目录
        parent_action = QAction('返回上级目录(&P)', self)
        parent_action.setShortcut('Backspace')
        parent_action.setStatusTip('返回上级目录')
        parent_action.triggered.connect(self.sftp_controller.go_to_parent_dir)
        edit_menu.addAction(parent_action)

        # 服务菜单
        service_menu = menubar.addMenu('服务(&S)')

        # 部署中继服务器
        deploy_action = QAction('部署中继服务器(&D)', self)
        deploy_action.setStatusTip('在远程服务器上部署中继服务')
        deploy_action.triggered.connect(self._on_deploy_relay)
        service_menu.addAction(deploy_action)

        service_menu.addSeparator()

        # 查看服务状态
        status_action = QAction('查看服务状态(&T)', self)
        status_action.setStatusTip('查看中继服务器运行状态')
        status_action.triggered.connect(self._on_service_status)
        service_menu.addAction(status_action)

        # 停止中继服务
        stop_service_action = QAction('停止中继服务(&S)', self)
        stop_service_action.setStatusTip('停止远程中继服务器')
        stop_service_action.triggered.connect(self._on_stop_service)
        service_menu.addAction(stop_service_action)

        # 帮助菜单
        help_menu = menubar.addMenu('帮助(&H)')

        # 关于
        about_action = QAction('关于(&A)', self)
        about_action.setStatusTip('关于应用程序')
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

        # 设置窗口的菜单栏
        self.layout().setMenuBar(menubar)

    def _show_about(self):
        """显示关于对话框"""
        QMessageBox.about(self, '关于远程文件管理器',
                         '远程文件管理器 v2.0\n\n'
                         '一个功能强大的远程文件管理工具\n'
                         '支持SFTP文件传输、剪贴板监听等功能\n\n'
                         '作者: RemoteFile Team')

    def _init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # 创建选项卡
        self.tab_widget = QTabWidget()

        # 创建各个视图
        self.file_manager_view = FileManagerView()
        self.clipboard_view = ClipboardView()
        self.p2p_transfer_view = P2PTransferView()
        self.service_manager_view = ServiceManagerView()

        # 连接视图和控制器
        self._connect_views_to_controllers()

        # 添加选项卡
        self.tab_widget.addTab(self.file_manager_view, "SFTP 文件管理")
        self.tab_widget.addTab(self.p2p_transfer_view, "P2P 文件传输")
        self.tab_widget.addTab(self.clipboard_view, "剪贴板监听")
        self.tab_widget.addTab(self.service_manager_view, "服务管理")

        layout.addWidget(self.tab_widget)
        self.setLayout(layout)

    def _connect_views_to_controllers(self):
        """连接视图和控制器"""
        # 连接文件管理视图
        self.file_manager_view.connect_btn.clicked.connect(self._on_connect_clicked)
        self.file_manager_view.upload_btn.clicked.connect(self._on_upload_clicked)
        self.file_manager_view.refresh_btn.clicked.connect(self.sftp_controller.refresh_files)
        self.file_manager_view.parent_dir_btn.clicked.connect(self.sftp_controller.go_to_parent_dir)
        self.file_manager_view.file_table.doubleClicked.connect(self.sftp_controller.enter_item)
        self.file_manager_view.file_table.customContextMenuRequested.connect(self._show_context_menu)
        
        # 连接剪贴板视图
        self.clipboard_view.start_btn.clicked.connect(self.clipboard_controller.start_monitoring)
        self.clipboard_view.stop_btn.clicked.connect(self.clipboard_controller.stop_monitoring)
        self.clipboard_view.clear_btn.clicked.connect(self.clipboard_controller.clear_history)
        self.clipboard_view.save_btn.clicked.connect(lambda: self.clipboard_controller.save_history(self))

        # 设置控制器回调
        self.sftp_controller.on_log = self.file_manager_view.add_log
        self.sftp_controller.on_files_updated = self._update_file_list
        
        self.clipboard_controller.on_status_changed = self.clipboard_view.update_status
        self.clipboard_controller.on_history_updated = self.clipboard_view.update_history

    def _on_connect_clicked(self):
        """连接按钮点击事件 - 显示连接对话框"""
        dialog = ConnectDialog(self)
        if dialog.exec() == QDialog.Accepted:
            connection_info = dialog.get_connection_info()
            self.sftp_controller.connect(**connection_info)

    def _on_upload_clicked(self):
        """上传按钮点击事件"""
        from PySide6.QtWidgets import QFileDialog
        file_path, _ = QFileDialog.getOpenFileName(self, "选择要上传的文件")
        if file_path:
            self.sftp_controller.upload_file(file_path)

    def _show_context_menu(self, position):
        """显示右键菜单"""
        self.sftp_controller.show_context_menu(position, self.file_manager_view.file_table)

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
        pass

    def _on_deploy_relay(self):
        """部署中继服务器菜单项"""
        # 切换到服务管理选项卡
        self.tab_widget.setCurrentWidget(self.service_manager_view)

    def _on_service_status(self):
        """查看服务状态菜单项"""
        # 切换到服务管理选项卡并检查状态
        self.tab_widget.setCurrentWidget(self.service_manager_view)
        self.service_manager_view._on_check_status_clicked()

    def _on_stop_service(self):
        """停止服务菜单项"""
        # 切换到服务管理选项卡并停止服务
        self.tab_widget.setCurrentWidget(self.service_manager_view)
        self.service_manager_view._on_stop_clicked()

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
