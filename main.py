import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from app.views.main_window import MainWindow

class RemoteFileApp:
    """远程文件管理应用程序"""
    
    def __init__(self):
        self.app = QApplication(sys.argv)

        # 设置 Windows Vista 样式
        self.app.setStyle("windowsvista")

        self.main_window = MainWindow()

        # 设置应用程序属性
        self.app.setApplicationName("远程文件管理器")
        self.app.setApplicationVersion("2.0")
        self.app.setOrganizationName("RemoteFile")
    
    def run(self):
        """运行应用程序"""
        self.main_window.show()
        return self.app.exec()

def main():
    """主函数"""
    app = RemoteFileApp()
    sys.exit(app.run())

if __name__ == '__main__':
    main()
