import platform
from typing import Tuple

class UIUtils:
    """UI相关工具类"""
    
    @staticmethod
    def get_system_font() -> str:
        """根据操作系统获取合适的字体"""
        system = platform.system()
        if system == "Windows":
            return "'Microsoft YaHei', 'SimHei', 'Arial', sans-serif"
        elif system == "Darwin":  # macOS
            return "'PingFang SC', 'Helvetica Neue', 'Arial', sans-serif"
        else:  # Linux and others
            return "'Noto Sans CJK SC', 'DejaVu Sans', 'Liberation Sans', sans-serif"

    @staticmethod
    def get_monospace_font() -> str:
        """根据操作系统获取合适的等宽字体"""
        system = platform.system()
        if system == "Windows":
            return "'Consolas', 'Courier New', monospace"
        elif system == "Darwin":  # macOS
            return "'SF Mono', 'Monaco', 'Menlo', monospace"
        else:  # Linux and others
            return "'DejaVu Sans Mono', 'Liberation Mono', 'Courier New', monospace"

    @staticmethod
    def get_button_style(color: str = "primary") -> str:
        """获取按钮样式"""
        styles = {
            "primary": {
                "background": "#2196F3",
                "hover": "#1976D2",
                "pressed": "#0D47A1"
            },
            "success": {
                "background": "#4CAF50",
                "hover": "#45a049",
                "pressed": "#3d8b40"
            },
            "warning": {
                "background": "#FF9800",
                "hover": "#F57C00",
                "pressed": "#E65100"
            },
            "danger": {
                "background": "#f44336",
                "hover": "#da190b",
                "pressed": "#c62828"
            }
        }
        
        style_config = styles.get(color, styles["primary"])
        return f"""
            QPushButton {{
                background-color: {style_config["background"]};
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 13px;
                font-weight: bold;
                min-height: 20px;
            }}
            QPushButton:hover {{
                background-color: {style_config["hover"]};
            }}
            QPushButton:pressed {{
                background-color: {style_config["pressed"]};
            }}
        """

    @staticmethod
    def get_input_style() -> str:
        """获取输入框样式"""
        return """
            QLineEdit {
                border: 2px solid #e0e0e0;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 13px;
                background-color: #ffffff;
            }
            QLineEdit:focus {
                border-color: #2196F3;
                background-color: #f8f9fa;
            }
        """

    @staticmethod
    def get_table_style() -> str:
        """获取表格样式"""
        return """
            QTableWidget {
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                background-color: #ffffff;
                gridline-color: #f0f0f0;
                font-size: 13px;
                selection-background-color: #e3f2fd;
            }
            QTableWidget::item {
                padding: 8px;
                border-bottom: 1px solid #f0f0f0;
            }
            QTableWidget::item:selected {
                background-color: #e3f2fd;
                color: #1976D2;
            }
            QHeaderView::section {
                background-color: #f5f5f5;
                padding: 10px;
                border: none;
                border-bottom: 2px solid #e0e0e0;
                font-weight: bold;
                color: #333;
                font-size: 13px;
            }
            QHeaderView::section:first {
                border-top-left-radius: 6px;
            }
            QHeaderView::section:last {
                border-top-right-radius: 6px;
            }
        """

    @staticmethod
    def get_text_edit_style(monospace: bool = False, dark_theme: bool = False) -> str:
        """获取文本编辑器样式"""
        font_family = UIUtils.get_monospace_font() if monospace else UIUtils.get_system_font()
        
        if dark_theme:
            return f"""
                QTextEdit {{
                    background-color: #1e1e1e;
                    color: #ffffff;
                    font-family: {font_family};
                    font-size: 13px;
                    border: 2px solid #333;
                    border-radius: 8px;
                    padding: 15px;
                    line-height: 1.3;
                }}
                QScrollBar:vertical {{
                    background-color: #2d2d2d;
                    width: 12px;
                    border-radius: 6px;
                }}
                QScrollBar::handle:vertical {{
                    background-color: #555;
                    border-radius: 6px;
                    min-height: 20px;
                }}
                QScrollBar::handle:vertical:hover {{
                    background-color: #666;
                }}
            """
        else:
            return f"""
                QTextEdit {{
                    border: 2px solid #e0e0e0;
                    border-radius: 8px;
                    background-color: #ffffff;
                    font-family: {font_family};
                    font-size: 12px;
                    padding: 15px;
                    color: #333;
                    line-height: 1.4;
                }}
            """

    @staticmethod
    def get_tab_style() -> str:
        """获取选项卡样式"""
        return """
            QTabWidget::pane {
                border: 2px solid #c0c0c0;
                border-radius: 8px;
                background-color: #ffffff;
            }
            QTabBar::tab {
                background-color: #f0f0f0;
                border: 1px solid #c0c0c0;
                border-bottom-color: #c0c0c0;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                min-width: 120px;
                padding: 8px 16px;
                margin-right: 2px;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background-color: #ffffff;
                border-bottom-color: #ffffff;
                color: #2196F3;
            }
            QTabBar::tab:hover {
                background-color: #e3f2fd;
            }
        """
