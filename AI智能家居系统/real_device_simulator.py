import paho.mqtt.client as mqtt
import json
import time
import sys

# 配置参数
BROKER = "broker.emqx.io"
PORT = 1883
DEVICE_ID = "real_light_001" # 必须与网页添加的设备ID一致
TOPIC_SET = f"ai_home_lab/{DEVICE_ID}/set"
TOPIC_STATUS = f"ai_home_lab/{DEVICE_ID}/status"

# 设备当前状态
current_status = {
    "status": False, # False=关, True=开
    "brightness": 0  # 亮度
}

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"✅ 已连接到物联网云端 (Broker: {BROKER})")
        print(f"📡 正在监听指令 Topic: {TOPIC_SET}")
        print(f"📝 状态上报 Topic: {TOPIC_STATUS}")
        print(f"💡 模拟设备: 智能灯泡 (ID: {DEVICE_ID})")
        print("-" * 50)
        client.subscribe(TOPIC_SET)
    else:
        print(f"❌ 连接失败，返回码: {rc}")

def on_message(client, userdata, msg):
    global current_status
    try:
        payload = msg.payload.decode()
        print(f"📩 收到指令: {payload}")
        
        # 解析指令
        # 简单处理：turn_on, turn_off
        # 实际情况可能是 JSON: {"action": "turn_on"}
        # 但目前系统下发的是字符串 "turn_on" 或 "turn_off" 
        # (根据 app.py 的 execute_action，如果 protocol != virtual，直接发送 action 字符串)
        # 等等，app.py 的 execute_action 调用 iot_manager.send_command
        # iot_manager.send_command 会 json.dumps(command)
        # 所以收到的 payload 应该是 "turn_on" (带引号的字符串) 或者只是纯字符串？
        # 让我们看 iot_bridge.py: self.client.publish(topic, json.dumps(command))
        # command 是字符串 "turn_on", json.dumps("turn_on") -> "\"turn_on\""
        
        command = json.loads(payload)
        
        action_performed = False
        
        if command == "turn_on":
            current_status["status"] = True
            current_status["brightness"] = 100
            print("🟢 [动作] 灯光已打开！")
            action_performed = True
        elif command == "turn_off":
            current_status["status"] = False
            current_status["brightness"] = 0
            print("🔴 [动作] 灯光已关闭！")
            action_performed = True
        elif command.startswith("set_brightness:"):
            # 格式 set_brightness:50
            try:
                val = int(command.split(":")[1])
                current_status["status"] = True
                current_status["brightness"] = val
                print(f"🔆 [动作] 亮度调节为: {val}%")
                action_performed = True
            except:
                print("⚠️ 无法解析亮度值")
        
        # 如果执行了动作，上报最新状态
        if action_performed:
            report_status(client)
            
    except Exception as e:
        print(f"❌ 解析错误: {e}")

def report_status(client):
    # 构建状态 JSON
    payload = {
        "status": current_status["status"],
        "brightness": current_status["brightness"],
        "timestamp": time.time()
    }
    client.publish(TOPIC_STATUS, json.dumps(payload))
    print(f"📤 状态已上报: {payload}")

def main():
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message

    print("🔌 正在启动物理设备模拟器...")
    try:
        client.connect(BROKER, PORT, 60)
        client.loop_forever()
    except KeyboardInterrupt:
        print("\n👋 模拟器已停止")
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")

if __name__ == "__main__":
    main()
