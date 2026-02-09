"""
服务管理器 - 独立的中继服务器管理程序
用于部署、监控和管理远程中继服务器
"""

import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from app.views.service_manager_view import ServiceManagerView


class ServiceManagerWindow:
    """服务管理器主窗口"""

    def __init__(self):
        self.app = QApplication(sys.argv)

        # 设置 Windows Vista 样式
        self.app.setStyle("windowsvista")

        # 创建服务管理视图
        self.service_manager = ServiceManagerView()
        self.service_manager.setWindowTitle("中继服务器管理器")
        self.service_manager.resize(1000, 700)
        self.service_manager.setMinimumSize(900, 600)

        # 设置应用程序属性
        self.app.setApplicationName("中继服务器管理器")
        self.app.setApplicationVersion("2.0")
        self.app.setOrganizationName("RemoteFile")

    def run(self):
        """运行应用程序"""
        self.service_manager.show()
        return self.app.exec()


def main():
    """主函数"""
    app = ServiceManagerWindow()
    sys.exit(app.run())


if __name__ == '__main__':
    main()
