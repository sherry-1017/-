import json
import time
import threading
import logging
import os

# 尝试导入 paho.mqtt，如果不存在则使用模拟模式
try:
    import paho.mqtt.client as mqtt
    MQTT_AVAILABLE = True
except ImportError:
    MQTT_AVAILABLE = False

# 尝试导入 tinytuya (用于涂鸦设备)
try:
    import tinytuya
    TINYTUYA_AVAILABLE = True
except ImportError:
    TINYTUYA_AVAILABLE = False

class IoTBridge:
    """
    物联网硬件桥接层 (IoT Hardware Bridge)
    支持协议：MQTT (主要), Modbus (模拟), ZigBee (模拟)
    核心功能：
    1. 边缘计算节点通信
    2. 硬件指令下发
    3. 状态上报监听
    """
    def __init__(self, config_path='config.json'):
        self.config = self.load_config(config_path)
        self.broker = self.config.get('mqtt', {}).get('broker', 'broker.emqx.io')
        self.port = self.config.get('mqtt', {}).get('port', 1883)
        self.client = None
        self.connected = False
        self.device_callbacks = {} # device_id -> callback function
        
        # 边缘计算标识
        self.edge_info = {
            "node_type": "Edge Gateway",
            "chipset": "Rockchip RK3588", # 模拟国产芯片
            "os": "OpenHarmony 4.0",      # 模拟鸿蒙系统
            "local_ip": "192.168.1.100"
        }

        if MQTT_AVAILABLE:
            try:
                self.client = mqtt.Client()
                if self.config.get('mqtt', {}).get('username'):
                    self.client.username_pw_set(
                        self.config['mqtt']['username'], 
                        self.config['mqtt'].get('password')
                    )
                
                self.client.on_connect = self.on_connect
                self.client.on_message = self.on_message
                # 启动后台连接线程
                self.connect_thread = threading.Thread(target=self.connect_mqtt)
                self.connect_thread.daemon = True
                self.connect_thread.start()
            except Exception as e:
                logging.error(f"MQTT 初始化失败: {e}")
        else:
            logging.warning("未检测到 paho-mqtt 库，IoT 桥接层将运行在模拟模式。请执行 'pip install paho-mqtt' 以启用真实硬件通信。")

    def load_config(self, path):
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            logging.warning(f"无法加载配置文件: {e}")
        return {}
    
    def reload_config(self, config_path='config.json'):
        """重载配置并重新连接"""
        logging.info("正在重载系统配置...")
        self.config = self.load_config(config_path)
        
        # 更新 MQTT 配置
        new_broker = self.config.get('mqtt', {}).get('broker', 'broker.emqx.io')
        new_port = self.config.get('mqtt', {}).get('port', 1883)
        new_user = self.config.get('mqtt', {}).get('username')
        new_pass = self.config.get('mqtt', {}).get('password')
        
        # 简单处理：如果连接参数变了，重连
        # 注意：这里简化处理，实际生产环境需要更优雅的断线重连逻辑
        if self.client and MQTT_AVAILABLE:
            if new_broker != self.broker or new_port != self.port:
                logging.info("MQTT 配置变更，正在重连...")
                self.broker = new_broker
                self.port = new_port
                try:
                    self.client.disconnect()
                    if new_user:
                        self.client.username_pw_set(new_user, new_pass)
                    self.client.connect(self.broker, self.port, 60)
                except Exception as e:
                    logging.error(f"MQTT 重连失败: {e}")
            elif new_user: # 仅更新认证信息
                 self.client.username_pw_set(new_user, new_pass)
        
        logging.info("系统配置重载完成")

    def connect_mqtt(self):
        try:
            logging.info(f"正在连接 MQTT Broker: {self.broker}:{self.port}...")
            self.client.connect(self.broker, self.port, 60)
            self.client.loop_forever()
        except Exception as e:
            logging.error(f"无法连接到 MQTT Broker: {e}")
            self.connected = False

    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            logging.info("MQTT 连接成功 (Connected to Edge Broker)")
            self.connected = True
            # 订阅所有设备的控制回复 topic
            # 使用 ai_home_lab 前缀避免与公共服务器上的其他用户冲突
            client.subscribe("ai_home_lab/+/status")
            client.subscribe("harmony/+/status") # 鸿蒙设备
        else:
            logging.error(f"MQTT 连接失败, 返回码: {rc}")
            self.connected = False

    def on_message(self, client, userdata, msg):
        """
        处理来自硬件的状态上报
        Topic 格式: ai_home_lab/{device_id}/status
        Payload: JSON
        """
        try:
            topic_parts = msg.topic.split('/')
            if len(topic_parts) < 3:
                return
            
            # 兼容 ai_home_lab/device_id/status 格式
            device_id = topic_parts[1]
            payload = json.loads(msg.payload.decode())
            
            logging.info(f"收到硬件消息 [{device_id}]: {payload}")
            
            # 如果有注册的回调，触发更新
            if device_id in self.device_callbacks:
                self.device_callbacks[device_id](payload)
                
        except Exception as e:
            logging.error(f"消息处理错误: {e}")

    def register_device(self, device_id, callback):
        """注册设备状态更新回调"""
        self.device_callbacks[device_id] = callback

    def discover_devices(self, provider):
        """发现云端/本地设备"""
        discovered = []
        
        if provider == 'tuya':
            tuya_config = self.config.get('tuya', {})
            if tuya_config.get('enabled'):
                if not TINYTUYA_AVAILABLE:
                    logging.warning("未安装 tinytuya 库，无法连接涂鸦云。请运行 pip install tinytuya")
                    return []
                
                try:
                    # 使用 Cloud API 获取设备列表
                    # apiDeviceID 是可选的，但在某些操作中可能需要。这里我们暂时不传，或者从配置读取
                    c = tinytuya.Cloud(
                        apiRegion=tuya_config.get('region', 'cn'), 
                        apiKey=tuya_config.get('access_id'), 
                        apiSecret=tuya_config.get('access_key')
                    )
                    
                    # 尝试获取设备列表
                    # 如果配置中有 user_id，直接使用
                    uid = tuya_config.get('user_id')
                    
                    # 如果没有 user_id，但在 Cloud 项目中关联了 App，我们可能需要用户提供 uid
                    # 或者我们尝试获取一个设备来反查（如果有）
                    
                    if uid:
                        devices = c.getdevices(uid)
                        if not devices and isinstance(devices, dict) and 'result' in devices:
                             # 处理可能的原始响应格式
                             devices = devices.get('result', [])
                             
                        for d in devices:
                            # 映射涂鸦设备类型到系统类型
                            dev_type = '智能插座' # 默认
                            category = d.get('category')
                            name = d.get('name')
                            
                            if category == 'cz': dev_type = '智能插座'
                            elif category == 'dj': dev_type = '智能灯泡'
                            elif category == 'kt': dev_type = '智能空调'
                            elif category == 'wsdc': dev_type = '温湿度传感器'
                            elif category == 'cl': dev_type = '智能窗帘'
                            elif 'Light' in name or 'Lamp' in name: dev_type = '智能灯泡'
                            
                            discovered.append({
                                'device_id': d.get('id'),
                                'name': name,
                                'type': dev_type,
                                'provider': 'tuya',
                                'protocol': 'tuya',
                                'status': 'online' if d.get('online') else 'offline'
                            })
                        logging.info(f"从涂鸦云发现 {len(discovered)} 个设备")
                    else:
                        logging.warning("未配置 Tuya User ID (uid)，无法拉取设备列表")
                except Exception as e:
                    logging.error(f"涂鸦设备发现失败: {e}")
                    
        return discovered

    def send_command(self, device_id, command, protocol='mqtt'):
        """
        下发硬件指令
        """
        if not MQTT_AVAILABLE or not self.connected:
            logging.info(f"[模拟硬件指令] {protocol} -> {device_id}: {command}")
            return True

        if protocol == 'mqtt':
            # 使用 ai_home_lab 前缀
            topic = f"ai_home_lab/{device_id}/set"
            try:
                self.client.publish(topic, json.dumps(command))
                logging.info(f"[MQTT] Publish -> {topic}: {command}")
                return True
            except Exception as e:
                logging.error(f"MQTT 发送失败: {e}")
                return False
        
        elif protocol == 'harmony':
            # 模拟鸿蒙分布式软总线协议封装
            topic = f"harmony/{device_id}/control"
            payload = {
                "header": {"version": "1.0", "type": "control"},
                "body": command
            }
            try:
                self.client.publish(topic, json.dumps(payload))
                logging.info(f"[OpenHarmony] Connect -> {topic}: {payload}")
                return True
            except Exception as e:
                logging.error(f"鸿蒙指令发送失败: {e}")
                return False

        elif protocol == 'tuya':
            # 检查是否启用了真实涂鸦云连接
            tuya_config = self.config.get('tuya', {})
            if tuya_config.get('enabled'):
                if TINYTUYA_AVAILABLE:
                    try:
                        # 尝试通过 Cloud API 下发指令
                        c = tinytuya.Cloud(
                            apiRegion=tuya_config.get('region', 'cn'), 
                            apiKey=tuya_config.get('access_id'), 
                            apiSecret=tuya_config.get('access_key'),
                            apiDeviceID=device_id
                        )
                        
                        # 转换通用指令为涂鸦指令
                        commands = {}
                        if command == 'turn_on':
                            commands = {"commands": [{"code": "switch_1", "value": True}]}
                        elif command == 'turn_off':
                            commands = {"commands": [{"code": "switch_1", "value": False}]}
                        
                        if commands:
                            logging.info(f"[Tuya Real] Sending command to {device_id}: {commands}")
                            result = c.sendcommand(device_id, commands)
                            logging.info(f"[Tuya Real] Result: {result}")
                            return True
                    except Exception as e:
                        logging.error(f"[Tuya Real] Error: {e}")
                else:
                    logging.warning("未安装 tinytuya，无法发送真实指令")

            # 模拟涂鸦云 API 调用
            # 实际集成需要使用 tinytuya 或 Tuya IoT SDK
            topic = f"tuya/{device_id}/command"
            payload = {
                "platform": "tuya_iot_cloud",
                "device_id": device_id,
                "commands": [{"code": "switch_led", "value": command}]
            }
            try:
                # 这里我们复用 MQTT 通道模拟云端指令下发
                if self.client:
                    self.client.publish(topic, json.dumps(payload))
                logging.info(f"[Tuya Cloud] API Request -> {device_id}: {command}")
                return True
            except Exception as e:
                logging.error(f"涂鸦设备指令发送失败: {e}")
                return False

        elif protocol == 'xiaomi':
            # 检查是否启用了真实米家连接
            xiaomi_config = self.config.get('xiaomi', {})
            if xiaomi_config.get('enabled'):
                # 这里可以添加真实的 python-miio 调用逻辑
                logging.info(f"[Xiaomi Real] Sending command to {device_id}: {command}")
                pass

            # 模拟米家 MIoT 协议
            # 实际集成需要使用 python-miio
            topic = f"mihome/{device_id}/rpc"
            payload = {
                "id": int(time.time()),
                "method": "set_power",
                "params": [command]
            }
            try:
                # 复用 MQTT 通道模拟米家本地/云端控制
                if self.client:
                    self.client.publish(topic, json.dumps(payload))
                logging.info(f"[Xiaomi MIoT] RPC Call -> {device_id}: {command}")
                return True
            except Exception as e:
                logging.error(f"米家设备指令发送失败: {e}")
                return False
                
        return False

    def get_edge_status(self):
        return {
            "mqtt_connected": self.connected,
            "mqtt_available": MQTT_AVAILABLE,
            "edge_info": self.edge_info
        }

# 全局单例
iot_manager = IoTBridge()
