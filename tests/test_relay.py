import socket
import json
import struct

# 创建测试消息
query_msg = {
    'type': 'QUERY',
    'device_id': 'TEST'
}
msg_json = json.dumps(query_msg).encode('utf-8')
msg_bytes = struct.pack('!I', len(msg_json)) + msg_json

# 发送测试
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.settimeout(3)
try:
    print('发送UDP查询到 192.168.1.4:5000...')
    sock.sendto(msg_bytes, ('192.168.1.4', 5000))
    data, addr = sock.recvfrom(65536)
    print(f'收到响应: {addr}')
    print(f'数据长度: {len(data)}')
except socket.timeout:
    print('超时: 无响应')
except Exception as e:
    print(f'错误: {e}')
finally:
    sock.close()
