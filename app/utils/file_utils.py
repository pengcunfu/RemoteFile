import platform
import os
from typing import List

class FileUtils:
    """文件相关工具类"""
    
    @staticmethod
    def is_text_file(filename: str) -> bool:
        """判断是否为文本文件"""
        text_extensions = [
            '.txt', '.py', '.js', '.html', '.css', '.json', '.xml', '.md', '.yml', '.yaml', 
            '.ini', '.cfg', '.conf', '.log', '.sh', '.bat', '.sql', '.csv', '.cc', '.cpp', 
            '.c', '.h', '.hpp', '.java', '.php', '.rb', '.go', '.rs', '.swift', '.kt', 
            '.scala', '.pl', '.r', '.m', '.mm', '.cs', '.vb', '.fs', '.clj', '.hs', '.lua', 
            '.dart', '.ts', '.jsx', '.tsx', '.vue', '.svelte', '.sass', '.scss', '.less', 
            '.styl', '.coffee', '.pug', '.jade', '.ejs', '.hbs', '.mustache', '.twig', 
            '.blade', '.erb', '.haml', '.slim', '.liquid', '.njk', '.j2', '.jinja', 
            '.jinja2', '.tmpl', '.template', '.tpl', '.dockerfile', '.gitignore', 
            '.gitattributes', '.editorconfig', '.env', '.properties', '.toml', '.lock', 
            '.makefile', '.cmake', '.gradle', '.sbt', '.pom', '.package', '.composer', 
            '.gemfile', '.podfile', '.cartfile', '.brewfile'
        ]
        return any(filename.lower().endswith(ext) for ext in text_extensions)

    @staticmethod
    def decode_file_content(content_bytes: bytes) -> str:
        """尝试使用多种编码格式解码文件内容"""
        encodings = [
            'utf-8', 'utf-8-sig', 'gbk', 'gb2312', 'big5', 'shift_jis',
            'euc-kr', 'iso-8859-1', 'cp1252', 'latin-1'
        ]

        for encoding in encodings:
            try:
                return content_bytes.decode(encoding)
            except (UnicodeDecodeError, LookupError):
                continue

        # 如果所有编码都失败，使用错误处理模式
        try:
            return content_bytes.decode('utf-8', errors='replace')
        except:
            return content_bytes.decode('latin-1', errors='replace')

    @staticmethod
    def encode_file_content(content: str) -> bytes:
        """将字符串内容编码为字节数组"""
        try:
            return content.encode('utf-8')
        except UnicodeEncodeError:
            return content.encode('utf-8', errors='replace')

    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """格式化文件大小显示"""
        if size_bytes < 1024:
            return f"{size_bytes} 字节"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.2f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.2f} MB"
        else:
            return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"

    @staticmethod
    def get_default_temp_dir() -> str:
        """获取跨平台兼容的默认临时目录"""
        system = platform.system()
        if system == "Windows":
            return "/root/temp"  # 远程Linux服务器路径
        else:
            return "/tmp/remote_files"  # Linux/macOS本地临时目录
