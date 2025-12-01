import paramiko
from stat import S_ISDIR
import posixpath

class SFTPClient:
    def __init__(self, host, username, password, base_dir="."):
        self.host = host
        self.username = username
        self.password = password
        self.base_dir = base_dir
        self.transport = None
        self.sftp = None
        self.current_dir = base_dir
        self._ssh_client = None

    def connect(self):
        """连接到SFTP服务器"""
        self.transport = paramiko.Transport((self.host, 22))
        self.transport.connect(username=self.username, password=self.password)
        self.sftp = paramiko.SFTPClient.from_transport(self.transport)

        # 检查并创建 base_dir
        try:
            # 先尝试检查目录是否存在
            self.sftp.stat(self.base_dir)
            print(f"目录 {self.base_dir} 已存在")
        except IOError as e:
            print(f"目录 {self.base_dir} 不存在，尝试创建: {e}")
            try:
                # 尝试创建父目录
                parent_dir = posixpath.dirname(self.base_dir)
                if parent_dir and parent_dir != '/':
                    try:
                        self.sftp.stat(parent_dir)
                    except IOError:
                        # 递归创建父目录
                        self._mkdir_recursive(parent_dir)

                # 创建目标目录
                self.sftp.mkdir(self.base_dir)
                print(f"成功创建目录: {self.base_dir}")
            except Exception as create_error:
                print(f"创建目录失败: {create_error}")
                # 如果创建失败，使用用户主目录
                self.base_dir = "."
                print(f"使用用户主目录作为基础目录")

        self.current_dir = self.base_dir
        print(f"当前工作目录设置为: {self.current_dir}")

    def _mkdir_recursive(self, path):
        """递归创建目录"""
        if path == '/' or path == '.':
            return

        parent = posixpath.dirname(path)
        if parent and parent != '/' and parent != '.':
            self._mkdir_recursive(parent)

        try:
            self.sftp.stat(path)
        except IOError:
            try:
                self.sftp.mkdir(path)
                print(f"创建目录: {path}")
            except Exception as e:
                print(f"创建目录 {path} 失败: {e}")

    def get_ssh_client(self):
        """获取或创建SSH客户端"""
        if not self._ssh_client:
            self._ssh_client = paramiko.SSHClient()
            self._ssh_client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            self._ssh_client.connect(
                hostname=self.host,
                username=self.username,
                password=self.password
            )
        return self._ssh_client

    def listdir(self, path=None):
        """列出目录内容"""
        if path is None:
            path = self.current_dir

        try:
            print(f"尝试列出目录: {path}")
            files = self.sftp.listdir_attr(path)
            print(f"成功获取 {len(files)} 个文件/目录")
            return files
        except Exception as e:
            print(f"列出目录失败: {e}")
            # 尝试使用当前工作目录
            if path != self.current_dir:
                print(f"尝试使用当前目录: {self.current_dir}")
                return self.sftp.listdir_attr(self.current_dir)
            # 如果还是失败，尝试使用用户主目录
            elif path != ".":
                print(f"尝试使用用户主目录")
                self.current_dir = "."
                return self.sftp.listdir_attr(".")
            else:
                raise e

    def chdir(self, path):
        """切换目录"""
        abs_path = posixpath.normpath(posixpath.join(self.current_dir, path))
        if not abs_path.startswith(self.base_dir):
            raise Exception("禁止访问指定目录以外的路径")
        self.current_dir = abs_path

    def upload(self, local_path, remote_path):
        """上传文件"""
        abs_path = posixpath.normpath(posixpath.join(self.current_dir, remote_path))
        if not abs_path.startswith(self.base_dir):
            raise Exception("禁止上传到指定目录以外的路径")
        self.sftp.put(local_path, abs_path)

    def download(self, remote_path, local_path):
        """下载文件"""
        abs_path = posixpath.normpath(posixpath.join(self.current_dir, remote_path))
        if not abs_path.startswith(self.base_dir):
            raise Exception("禁止下载指定目录以外的路径")
        self.sftp.get(abs_path, local_path)

    def download_dir(self, remote_dir, local_dir):
        """递归下载整个目录"""
        abs_dir = posixpath.normpath(posixpath.join(self.current_dir, remote_dir))
        if not abs_dir.startswith(self.base_dir):
            raise Exception("禁止下载指定目录以外的路径")
        
        import os
        os.makedirs(local_dir, exist_ok=True)
        for entry in self.sftp.listdir_attr(abs_dir):
            remote_path = posixpath.join(abs_dir, entry.filename)
            local_path = os.path.join(local_dir, entry.filename)
            if S_ISDIR(entry.st_mode):
                self.download_dir(remote_path, local_path)
            else:
                self.sftp.get(remote_path, local_path)

    def exec_command(self, command, timeout=30):
        """执行远程命令"""
        if command.startswith("cd "):
            self._handle_cd_command(command)
            return ["目录已切换"]
        
        # 创建完整命令（包含目录切换）
        full_command = f"cd {self.current_dir} && timeout {timeout} {command}"
        ssh_client = self.get_ssh_client()
        stdin, stdout, stderr = ssh_client.exec_command(full_command, timeout=timeout)
        
        output = stdout.read().decode('utf-8', errors='ignore')
        error = stderr.read().decode('utf-8', errors='ignore')
        
        result = []
        if output:
            result.append(output.rstrip())
        if error and "Terminated" not in error:
            result.append(f"错误: {error.rstrip()}")
        
        return result

    def _handle_cd_command(self, command):
        """处理cd命令"""
        _, path = command.split(maxsplit=1)
        ssh_client = self.get_ssh_client()
        stdin, stdout, stderr = ssh_client.exec_command(f"cd {self.current_dir} && cd {path} && pwd")
        new_dir = stdout.read().decode('utf-8').strip()
        
        if new_dir.startswith(self.base_dir):
            self.current_dir = new_dir
        else:
            raise Exception("禁止切换到指定目录以外的路径")

    def create_file(self, filename, content=""):
        """创建新文件"""
        remote_path = posixpath.join(self.current_dir, filename)
        if not remote_path.startswith(self.base_dir):
            raise Exception("禁止在指定目录以外创建文件")
        with self.sftp.open(remote_path, 'w') as f:
            f.write(content)

    def create_directory(self, dirname):
        """创建新目录"""
        remote_path = posixpath.join(self.current_dir, dirname)
        if not remote_path.startswith(self.base_dir):
            raise Exception("禁止在指定目录以外创建目录")
        self.sftp.mkdir(remote_path)

    def read_file(self, filename):
        """读取文件内容"""
        remote_path = posixpath.join(self.current_dir, filename)
        if not remote_path.startswith(self.base_dir):
            raise Exception("禁止读取指定目录以外的文件")
        with self.sftp.open(remote_path, 'rb') as f:
            return f.read()

    def write_file(self, filename, content):
        """写入文件内容"""
        remote_path = posixpath.join(self.current_dir, filename)
        if not remote_path.startswith(self.base_dir):
            raise Exception("禁止写入指定目录以外的文件")
        with self.sftp.open(remote_path, 'wb') as f:
            if isinstance(content, str):
                content = content.encode('utf-8')
            f.write(content)

    def close(self):
        """关闭连接"""
        if self._ssh_client:
            self._ssh_client.close()
        if self.sftp:
            self.sftp.close()
        if self.transport:
            self.transport.close()
