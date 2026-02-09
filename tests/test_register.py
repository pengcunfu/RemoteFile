"""
测试设备注册功能
模拟一个设备注册到中继服务器
"""
import socket
import json
import struct

# 中继服务器配置
RELAY_HOST = "192.168.1.4"
RELAY_PORT = 5000
TEST_DEVICE_ID = "TEST1234"

def test_register():
    """测试注册"""
    print(f"=== 测试设备注册 ===")
    print(f"中继服务器: {RELAY_HOST}:{RELAY_PORT}")
    print(f"设备ID: {TEST_DEVICE_ID}")

    # 创建UDP socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(5)

    # 创建注册消息
    register_msg = {
        "type": "REGISTER",
        "data": {
            "peer_id": TEST_DEVICE_ID
        }
    }

    msg_json = json.dumps(register_msg).encode('utf-8')
    msg_bytes = struct.pack('!I', len(msg_json)) + msg_json

    print(f"\n发送注册消息...")
    print(f"消息内容: {register_msg}")

    # 发送注册消息
    sock.sendto(msg_bytes, (RELAY_HOST, RELAY_PORT))

    # 等待确认
    try:
        data, addr = sock.recvfrom(65536)
        print(f"\n收到响应: {addr}")
        print(f"数据长度: {len(data)} 字节")

        if len(data) >= 4:
            length = struct.unpack('!I', data[:4])[0]
            response = json.loads(data[4:4+length].decode('utf-8'))
            print(f"响应内容: {response}")

            if response.get("type") == "REGISTERED":
                peer_id = response.get("data", {}).get("peer_id")
                print(f"\n[OK] 注册成功! 设备ID: {peer_id}")
            else:
                print(f"\n[ERROR] 未知响应类型: {response.get('type')}")
        else:
            print(f"\n[ERROR] 响应格式错误")

    except socket.timeout:
        print(f"\n[TIMEOUT] 超时: 未收到中继服务器响应")
    except Exception as e:
        print(f"\n[ERROR] 错误: {e}")
    finally:
        sock.close()

def test_query():
    """测试查询"""
    print(f"\n\n=== 测试设备查询 ===")

    # 创建UDP socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(5)

    # 创建查询消息
    query_msg = {
        "type": "QUERY",
        "device_id": TEST_DEVICE_ID
    }

    msg_json = json.dumps(query_msg).encode('utf-8')
    msg_bytes = struct.pack('!I', len(msg_json)) + msg_json

    print(f"查询设备: {TEST_DEVICE_ID}")

    # 发送查询消息
    sock.sendto(msg_bytes, (RELAY_HOST, RELAY_PORT))

    # 等待响应
    try:
        data, addr = sock.recvfrom(65536)
        print(f"收到响应: {addr}")

        if len(data) >= 4:
            length = struct.unpack('!I', data[:4])[0]
            response = json.loads(data[4:4+length].decode('utf-8'))
            print(f"响应内容: {response}")

            if response.get("type") == "QUERY_RESPONSE":
                if response.get("found"):
                    ip = response.get("ip")
                    port = response.get("port")
                    print(f"\n[OK] 找到设备: {TEST_DEVICE_ID} -> {ip}:{port}")
                else:
                    print(f"\n[NOT FOUND] 设备未找到: {TEST_DEVICE_ID}")

    except socket.timeout:
        print(f"[TIMEOUT] 超时: 未收到中继服务器响应")
    except Exception as e:
        print(f"[ERROR] 错误: {e}")
    finally:
        sock.close()

if __name__ == "__main__":
    # 先注册
    test_register()

    # 再查询
    test_query()

    input("\n按回车键退出...")
