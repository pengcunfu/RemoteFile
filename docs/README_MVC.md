# 远程文件管理器 - MVC架构重构

## 项目结构

```
RemoteFileClient/
├── main.py                 # 原始版本
├── main_new.py            # 新版本启动文件
├── src/                   # 源代码目录
│   ├── __init__.py
│   ├── main_app.py        # 主应用程序
│   ├── models/            # 数据模型层
│   │   ├── __init__.py
│   │   ├── sftp_client.py     # SFTP客户端模型
│   │   ├── clipboard_monitor.py # 剪贴板监听模型
│   │   └── terminal.py        # 终端模型
│   ├── views/             # 界面视图层
│   │   ├── __init__.py
│   │   ├── main_window.py     # 主窗口
│   │   ├── file_manager_view.py # 文件管理界面
│   │   ├── clipboard_view.py    # 剪贴板界面
│   │   ├── terminal_view.py     # 终端界面
│   │   └── text_editor_dialog.py # 文本编辑器
│   ├── controllers/       # 控制器层
│   │   ├── __init__.py
│   │   ├── sftp_controller.py   # SFTP控制器
│   │   ├── clipboard_controller.py # 剪贴板控制器
│   │   └── terminal_controller.py  # 终端控制器
│   └── utils/             # 工具类
│       ├── __init__.py
│       ├── file_utils.py      # 文件工具
│       └── ui_utils.py        # UI工具
```

## MVC架构说明

### Model层 (数据模型)
- **SFTPClient**: 处理SFTP连接和文件操作
- **ClipboardMonitor**: 管理剪贴板监听和历史记录
- **Terminal**: 处理终端命令执行和历史

### View层 (用户界面)
- **MainWindow**: 主窗口，整合所有界面组件
- **FileManagerView**: 文件管理界面
- **ClipboardView**: 剪贴板监听界面
- **TerminalView**: 终端界面
- **TextEditorDialog**: 文本编辑器对话框

### Controller层 (控制逻辑)
- **SFTPController**: 协调SFTP模型和文件管理界面
- **ClipboardController**: 协调剪贴板模型和界面
- **TerminalController**: 协调终端模型和界面

### Utils层 (工具类)
- **FileUtils**: 文件相关工具函数
- **UIUtils**: UI样式和字体工具函数

## 运行方式

```bash
# 运行新版本
python main_new.py

# 运行原版本
python main.py
```

## 架构优势

1. **职责分离**: 界面、逻辑、数据各司其职
2. **易于维护**: 修改界面不影响业务逻辑
3. **可扩展性**: 容易添加新功能
4. **可测试性**: 各层可独立测试
5. **代码复用**: 工具类可在多处使用
