import sys
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QTabWidget,
                               QMenuBar, QMenu, QMessageBox, QStatusBar, QLabel)
from PySide6.QtGui import QGuiApplication, QAction
from PySide6.QtCore import Qt

from .clipboard_sync_view import ClipboardSyncView
from .p2p_transfer_view import P2PTransferView
from .service_manager_view import ServiceManagerView
from .connection_view import ConnectionView

class MainWindow(QWidget):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("远程文件管理器")
        self.resize(1200, 700)
        self.setMinimumSize(1000, 600)

        # 初始化控制器


        # 创建状态栏（需要在 _init_ui 之前创建）
        self._create_status_bar()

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

        # 退出
        exit_action = QAction('退出(&X)', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.setStatusTip('退出应用程序')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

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

    def _create_status_bar(self):
        """创建状态栏（但不添加到layout，等layout创建后再添加）"""
        self.status_bar = QStatusBar()
        self.status_bar.setSizeGripEnabled(False)

        # 连接状态标签
        self.connection_status_label = QLabel("未连接")
        self.connection_status_label.setStyleSheet("QLabel { color: #FF6B6B; font-weight: bold; padding: 2px 10px; }")
        self.status_bar.addWidget(self.connection_status_label)

        # 分隔符
        self.status_bar.addPermanentWidget(QLabel("|"))

        # 连接信息标签
        self.connection_info_label = QLabel("请先在「连接管理」建立连接")
        self.connection_info_label.setStyleSheet("QLabel { color: #888; padding: 2px 10px; }")
        self.status_bar.addWidget(self.connection_info_label)

    def _show_about(self):
        """显示关于对话框"""
        QMessageBox.about(self, '关于远程文件管理器',
                         '远程文件管理器 v2.0\n\n'
                         '一个功能强大的 P2P 文件传输工具\n'
                         '支持 P2P 文件传输、剪贴板同步等功能\n\n'
                         '作者: RemoteFile Team')

    def _init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        # 创建选项卡
        self.tab_widget = QTabWidget()

        # 创建各个视图
        self.connection_view = ConnectionView()
        self.clipboard_sync_view = ClipboardSyncView()
        self.p2p_transfer_view = P2PTransferView()
        self.service_manager_view = ServiceManagerView()

        # 添加选项卡
        self.tab_widget.addTab(self.connection_view, "连接管理")
        self.tab_widget.addTab(self.p2p_transfer_view, "P2P 文件传输")
        self.tab_widget.addTab(self.clipboard_sync_view, "剪贴板同步")
        self.tab_widget.addTab(self.service_manager_view, "服务管理")

        layout.addWidget(self.tab_widget)
        layout.addWidget(self.status_bar)
        self.setLayout(layout)

        # 连接视图和控制器（需要在添加选项卡之后）
        self._connect_views_to_controllers()

    def _connect_views_to_controllers(self):
        """连接视图和控制器"""
        # 所有视图共享同一个 P2P 控制器（使用 P2P 传输视图的控制器）
        p2p_controller = self.p2p_transfer_view.p2p_controller

        # 连接管理视图 - 设置主窗口引用
        self.connection_view.set_p2p_controller(p2p_controller)
        self.connection_view.main_window = self

        # 剪贴板同步视图
        self.clipboard_sync_view.set_p2p_controller(p2p_controller)

        # 当 P2P 连接状态改变时，更新各个视图的状态
        if p2p_controller:
            p2p_controller.on_connected = self._on_p2p_connected

        # 初始状态：禁用文件传输和剪贴板同步Tab
        self._update_connection_status(False)

    def _on_p2p_connected(self, client):
        """P2P 连接成功回调"""
        # 更新连接状态
        self._update_connection_status(True, client)

        # 通知剪贴板同步视图连接状态
        if hasattr(client, 'peer_id'):
            self.clipboard_sync_view.set_connected(True, client.peer_id)
        else:
            self.clipboard_sync_view.set_connected(True, "已连接")

    def _update_connection_status(self, connected: bool, client=None):
        """更新连接状态和UI启用状态"""
        if connected:
            # 已连接
            self.connection_status_label.setText("已连接")
            self.connection_status_label.setStyleSheet("QLabel { color: #51CF66; font-weight: bold; padding: 2px 10px; }")

            # 显示连接信息
            if client and hasattr(client, 'peer_id'):
                peer_id = client.peer_id
                self.connection_info_label.setText(f"对等端: {peer_id}")
            else:
                self.connection_info_label.setText("已连接到对等端")

            # 启用 P2P 文件传输和剪贴板同步 Tab
            self.tab_widget.setTabEnabled(1, True)  # P2P 文件传输
            self.tab_widget.setTabEnabled(2, True)  # 剪贴板同步
        else:
            # 未连接
            self.connection_status_label.setText("未连接")
            self.connection_status_label.setStyleSheet("QLabel { color: #FF6B6B; font-weight: bold; padding: 2px 10px; }")
            self.connection_info_label.setText("请先在「连接管理」建立连接")

            # 禁用 P2P 文件传输和剪贴板同步 Tab
            self.tab_widget.setTabEnabled(1, False)  # P2P 文件传输
            self.tab_widget.setTabEnabled(2, False)  # 剪贴板同步

            # 如果当前在这两个Tab上，切换到连接管理Tab
            current_index = self.tab_widget.currentIndex()
            if current_index in [1, 2]:
                self.tab_widget.setCurrentIndex(0)

    def _on_connect_clicked(self):
        """连接按钮点击事件 - 保留以便菜单使用"""
        pass

    def _on_upload_clicked(self):
        """上传按钮点击事件 - 保留以便菜单使用"""
        pass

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
        event.accept()


def main():
    """主函数"""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
