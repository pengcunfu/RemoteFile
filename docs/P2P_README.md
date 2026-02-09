# P2P 远程文件管理器

支持 **NAT 打洞直连** 和 **中继服务器转发** 两种模式的 P2P 文件传输系统。

## 架构说明

### 方案对比

```
┌─────────────────────────────────────────────────────────────┐
│  场景 A: 云服务器 ↔ 内网电脑                                 │
│  [公网服务器] ←→ [内网电脑 A]                                │
│  ✓ 不需要中继，直接连接                                      │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  场景 B: 内网电脑 ↔ 内网电脑 (推荐方案)                      │
│                                                             │
│  尝试 1: NAT 打洞直连 (失败率 ~70%)                          │
│  [内网电脑 A] ← 🕳️ NAT 打洞 🕳️ → [内网电脑 B]              │
│                                                             │
│  尝试 2: 中继服务器转发 (成功率 100%)                        │
│  [内网电脑 A] ←→ [中继服务器] ←→ [内网电脑 B]               │
└─────────────────────────────────────────────────────────────┘
```

## 快速开始

### 1. 启动中继服务器（在公网服务器上）

```bash
# 在您的云服务器上运行
python relay_server.py --host 0.0.0.0 --port 5000
```

**输出示例：**
```
🚀 P2P 中继服务器启动
📍 监听地址: 0.0.0.0:5000
🕐 启动时间: 2024-01-15 10:30:00
============================================================
```

### 2. 使用 P2P 客户端

#### 电脑 A（客户端模式）

```python
from app.models.p2p_client import P2PClient

# 创建客户端
client = P2PClient()

# 连接到对等端（优先尝试 NAT 打洞，失败则使用中继）
success = client.connect(
    peer_id="computer-b",
    target_ip="电脑B的公网IP",
    target_port=5001,
    relay_server=("您的中继服务器IP", 5000)  # 可选
)

if success:
    # 上传文件
    client.upload_file("local_file.txt", "remote_file.txt")

    # 下载文件
    client.download_file("remote_file.txt", "downloaded_file.txt")

    # 列出文件
    client.list_files("/path/to/directory")

    # 执行命令
    client.execute_command("ls -la")

client.close()
```

#### 电脑 B（服务端模式）

```python
from app.models.p2p_client import P2PServerClient

# 创建服务端
server = P2PServerClient(port=5001)

# 启动服务端，指定共享目录
server.start(serving_directory="/path/to/share")

# 保持运行
input("按 Enter 停止服务...")
server.stop()
```

## 完整示例

### 场景：家里电脑和公司电脑互传文件

#### 步骤 1：准备中继服务器

假设您有一台云服务器（IP: `115.190.251.253`）：

```bash
# SSH 登录到云服务器
ssh root@115.190.251.253

# 启动中继服务器
python3 relay_server.py --port 5000
```

#### 步骤 2：家里电脑（服务端模式）

```python
# home_server.py
from app.models.p2p_client import P2PServerClient

server = P2PServerClient(port=5001)
server.start(serving_directory="/home/user/files")

print("家里电脑服务端已启动，等待连接...")
input("按 Enter 停止...")
server.stop()
```

#### 步骤 3：公司电脑（客户端模式）

```python
# office_client.py
from app.models.p2p_client import P2PClient

client = P2PClient()
client.on_log = print

# 连接到家里电脑
success = client.connect(
    peer_id="home-computer",
    target_ip="115.190.251.253",  # 使用中继服务器
    target_port=5000,
    relay_server=("115.190.251.253", 5000)
)

if success:
    print("✓ 连接成功！")

    # 列出家里电脑的文件
    client.list_files()

    # 下载文件
    client.download_file("photos/vacation.jpg", "/tmp/vacation.jpg")

    # 上传文件
    client.upload_file("/tmp/work.docx", "documents/work.docx")

client.close()
```

## NAT 打洞原理

### 什么是 NAT 打洞？

NAT（网络地址转换）让多个内网设备共享一个公网 IP，但也阻止了外部直接连接。

**NAT 打洞** 技术让两个内网设备通过公网 IP 建立直接连接。

### 打洞流程

```
1. 两端同时向对方发送数据包
   [内网 A] → 包 → [公网 IP:端口 A]
   [内网 B] → 包 → [公网 IP:端口 B]

2. NAT 设备记录"会话"
   NAT A: "允许来自 公网 IP:端口 B 的响应"
   NAT B: "允许来自 公网 IP:端口 A 的响应"

3. 建立直连
   [内网 A] ← 直连 → [内网 B]
```

### 成功率

| NAT 类型 | 成功率 | 说明 |
|---------|--------|------|
| 完全锥形 | 90%+ | 最容易打洞 |
| 受限锥形 | 70%+ | 中等难度 |
| 端口受限 | 50%+ | 较难 |
| 对称 NAT | <30% | 几乎不可能（建议用中继） |

## 使用建议

### 何时使用 NAT 打洞？

✅ **推荐场景：**
- 至少一端是运营商级 NAT（Full Cone NAT）
- 对传输速度要求高
- 希望节省中继服务器带宽

❌ **不推荐场景：**
- 两端都是对称 NAT（企业网络常见）
- 需要稳定可靠的连接
- 对传输速度要求不高

### 何时使用中继服务器？

✅ **推荐场景：**
- NAT 打洞失败
- 需要保证连接成功率
- 有充足的公网服务器带宽
- 对安全性要求高（流量可监控）

### 性能对比

| 指标 | NAT 打洞 | 中继服务器 |
|-----|---------|-----------|
| 速度 | ⚡⚡⚡ 快 | ⚡⚡ 中等 |
| 成功率 | ⚠️ ~30-70% | ✅ 100% |
| 延迟 | 🟢 低 | 🟡 中等 |
| 服务器成本 | 🟢 无 | 🟡 需要 |
| 隐私性 | 🟢 高 | 🟡 中等 |

## 高级配置

### STUN 服务器

默认使用 Google 的公共 STUN 服务器：
```python
nat = NATTraversal()
nat.detect_nat_type("stun.l.google.com", 19302)
```

### 自定义 STUN 服务器

```python
# 使用其他 STUN 服务器
nat.detect_nat_type("stun.cloudflare.com", 3478)
nat.detect_nat_type("stun.qq.com", 3478)
```

### 中继服务器优化

```bash
# 指定监听地址和端口
python relay_server.py --host 0.0.0.0 --port 5000

# 使用 screen 保持后台运行
screen -S relay
python relay_server.py --port 5000
# Ctrl+A+D 分离会话
```

## 故障排查

### 问题 1：NAT 打洞总是失败

**原因：** 两端都是对称 NAT

**解决：** 使用中继服务器模式

### 问题 2：中继服务器无法启动

**检查：**
```bash
# 检查端口是否被占用
netstat -tuln | grep 5000

# 检查防火墙
sudo ufw allow 5000/udp
```

### 问题 3：连接成功但传输缓慢

**原因：** 中继服务器带宽不足

**解决：**
- 升级服务器带宽
- 优化文件分块大小
- 压缩传输数据

## 安全建议

1. **使用加密**：在传输层添加 SSL/TLS
2. **身份验证**：实现 peer 认证机制
3. **访问控制**：限制允许连接的对等端
4. **日志审计**：记录所有传输活动
5. **定期更新**：保持依赖库最新

## 部署建议

### 生产环境

```bash
# 使用 systemd 管理服务
sudo nano /etc/systemd/system/p2p-relay.service
```

```ini
[Unit]
Description=P2P Relay Server
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/path/to/RemoteFile
ExecStart=/usr/bin/python3 relay_server.py --port 5000
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# 启动服务
sudo systemctl start p2p-relay
sudo systemctl enable p2p-relay
```

## 总结

**最佳实践：**

1. **优先尝试 NAT 打洞** - 快且省资源
2. **失败则用中继** - 保证成功率
3. **监控系统状态** - 及时发现问题
4. **定期优化配置** - 提升性能

**成本估算：**

- **仅 NAT 打洞**：0 成本
- **使用中继**：云服务器 + 带宽费用（约 ¥50-200/月）

**选择建议：**

- 个人使用 → NAT 打洞 + 免费中继
- 团队使用 → 部署专用中继服务器
- 企业使用 → 完整 P2P 网络架构
