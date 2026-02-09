import sys
import json
import os
from PySide6.QtWidgets import QApplication, QDialog
from PySide6.QtCore import Qt
from app.views.main_window import MainWindow
from app.views.connection_dialog import ConnectionDialog


class RelayConfig:
    """中继服务器配置"""

    def __init__(self):
        # 获取项目根目录
        self.project_dir = os.path.dirname(os.path.abspath(__file__))
        self.config_dir = os.path.join(self.project_dir, "resources")
        os.makedirs(self.config_dir, exist_ok=True)

        self.config_file = os.path.join(self.config_dir, "relay_config.json")
        self.config = self._load_config()

    def _load_config(self) -> dict:
        """加载配置"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"加载中继服务器配置失败: {e}")
        return {}

    def get_relay_server(self) -> tuple:
        """获取中继服务器地址 (host, port)"""
        host = self.config.get('relay_host')
        port = self.config.get('relay_port', 5000)
        if host:
            return (host, port)
        return None

    def save_config(self, host: str, port: int):
        """保存配置"""
        try:
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            self.config['relay_host'] = host
            self.config['relay_port'] = port
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
            print(f"中继服务器配置已保存: {host}:{port}")
        except Exception as e:
            print(f"保存中继服务器配置失败: {e}")

class RemoteFileApp:
    """远程文件管理应用程序"""

    def __init__(self):
        self.app = QApplication(sys.argv)

        # 设置 Windows Vista 样式
        self.app.setStyle("windowsvista")

        # 加载中继服务器配置
        self.relay_config = RelayConfig()

        # 设置应用程序属性
        self.app.setApplicationName("远程文件管理器")
        self.app.setApplicationVersion("2.0")
        self.app.setOrganizationName("RemoteFile")

        # 先创建主窗口但不显示
        self.main_window = MainWindow()

        # 自动连接中继服务器
        self._auto_connect_relay()

    def run(self):
        """运行应用程序"""
        # 先显示连接对话框
        connection_dialog = ConnectionDialog()

        # 设置P2P控制器
        p2p_controller = self.main_window.p2p_transfer_view.p2p_controller
        connection_dialog.set_p2p_controller(p2p_controller)
        connection_dialog.main_window = self.main_window

        # 设置对话框中的中继服务器
        relay_server = self.relay_config.get_relay_server()
        if relay_server:
            p2p_controller.relay_server = relay_server

        # 显示对话框并等待用户操作
        dialog_result = connection_dialog.exec()

        # 如果用户点击退出按钮或关闭对话框（且未成功连接），则退出程序
        if dialog_result == QDialog.DialogCode.Accepted:
            # 连接成功，显示主窗口
            self.main_window.show()
            return self.app.exec()
        else:
            # 用户选择退出，直接退出程序
            print("用户取消连接，退出程序")
            return 0

    def _auto_connect_relay(self):
        """自动连接中继服务器"""
        relay_server = self.relay_config.get_relay_server()
        if relay_server:
            host, port = relay_server
            print(f"发现中继服务器配置: {host}:{port}")

            # 设置到P2P控制器
            p2p_controller = self.main_window.p2p_transfer_view.p2p_controller
            if p2p_controller:
                p2p_controller.relay_server = relay_server
                print(f"已设置中继服务器到P2P控制器")

                # 更新状态栏
                self.main_window.update_relay_status(True, host, port)
        else:
            print("未配置中继服务器")
            self.main_window.update_relay_status(False)

def main():
    """主函数"""
    app = RemoteFileApp()
    sys.exit(app.run())

if __name__ == '__main__':
    main()
