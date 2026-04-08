from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
import json
import time
import os
from collections import defaultdict
from ai_engine import LSTMPredictor, EnergyOptimizer, FederatedLearningNode
from iot_bridge import iot_manager

# 导入现有的智能家居系统类
class SmartDevice:
    def __init__(self, device_type, device_id, power_consumption=0, protocol='virtual', name=None):
        self.device_type = device_type
        self.device_id = str(device_id)  # 强制转换为字符串，避免类型不一致导致的重复问题
        self.name = name if name else self.device_id
        self.status = False
        self.power_consumption = power_consumption
        self.on_time = 0
        self.last_status_change_time = time.time()
        self.protocol = protocol  # virtual, mqtt, harmony, zigbee, tuya, xiaomi
        self.provider = 'system' # system, tuya, xiaomi

    def turn_on(self):
        if not self.status:
            self.status = True
            self.last_status_change_time = time.time()

    def turn_off(self):
        if self.status:
            self.status = False
            self.on_time += time.time() - self.last_status_change_time
            self.last_status_change_time = time.time()

    def get_power_consumption(self):
        if self.status:
            return self.power_consumption
        return 0

    def to_dict(self):
        return {
            'id': self.device_id,
            'name': self.name,
            'type': self.device_type,
            'status': self.status,
            'power_consumption': self.power_consumption,
            'protocol': self.protocol,
            'provider': self.provider
        }


class HarmonyOSDevice(SmartDevice):
    """鸿蒙生态设备（模拟）"""
    def __init__(self, device_id, power_consumption=8):
        super().__init__('鸿蒙智联设备', device_id, power_consumption, protocol='harmony')
        self.connection_type = "SoftBus"  # 模拟软总线

    def to_dict(self):
        data = super().to_dict()
        data['connection_type'] = self.connection_type
        return data


class SmartBulb(SmartDevice):
    def __init__(self, device_id, power_consumption=10):
        super().__init__('智能灯泡', device_id, power_consumption)
        self.brightness = 0

    def set_brightness(self, brightness):
        if 0 <= brightness <= 99:
            self.brightness = brightness
            if brightness > 0:
                self.turn_on()
            else:
                self.turn_off()
        else:
            raise ValueError("亮度值无效，请输入0到99之间的数值。")

    def to_dict(self):
        data = super().to_dict()
        data['brightness'] = self.brightness
        return data


class SmartSocket(SmartDevice):
    def __init__(self, device_id, power_consumption=5):
        super().__init__('智能插座', device_id, power_consumption)


class SmartLock(SmartDevice):
    def __init__(self, device_id, power_consumption=2):
        super().__init__('智能门锁', device_id, power_consumption)
        self.locked = True
        self.status = True  # 智能门锁默认为开启状态（在线）

    def lock(self):
        self.locked = True

    def unlock(self):
        self.locked = False

    def to_dict(self):
        data = super().to_dict()
        data['locked'] = self.locked
        return data


class SmartAirConditioner(SmartDevice):
    def __init__(self, device_id, power_consumption=20):
        super().__init__('智能空调', device_id, power_consumption)
        self.temperature = 25
        self.mode = "制冷"  # 制冷、制热、除湿、自动
        self.fan_speed = "中"  # 低、中、高、自动

    def set_temperature(self, temperature):
        if 16 <= temperature <= 30:
            self.temperature = temperature
        else:
            raise ValueError("温度设置范围为16-30℃")

    def set_mode(self, mode):
        valid_modes = ["制冷", "制热", "除湿", "自动"]
        if mode in valid_modes:
            self.mode = mode
        else:
            raise ValueError(f"无效的模式，有效选项: {', '.join(valid_modes)}")

    def set_fan_speed(self, speed):
        valid_speeds = ["低", "中", "高", "自动"]
        if speed in valid_speeds:
            self.fan_speed = speed
        else:
            raise ValueError(f"无效的风速，有效选项: {', '.join(valid_speeds)}")

    def to_dict(self):
        data = super().to_dict()
        data['temperature'] = self.temperature
        data['mode'] = self.mode
        data['fan_speed'] = self.fan_speed
        return data


class SmartRobot(SmartDevice):
    def __init__(self, device_id, power_consumption=15):
        super().__init__('扫地机器人', device_id, power_consumption)
        self.cleaning_mode = "自动"  # 自动、局部、沿边、深度
        self.battery_level = 100
        self.is_charging = False

    def set_cleaning_mode(self, mode):
        valid_modes = ["自动", "局部", "沿边", "深度"]
        if mode in valid_modes:
            self.cleaning_mode = mode
        else:
            raise ValueError(f"无效的清扫模式，有效选项: {', '.join(valid_modes)}")

    def start_charging(self):
        self.is_charging = True
        self.status = False  # 充电时停止清扫

    def stop_charging(self):
        self.is_charging = False

    def simulate_battery_usage(self):
        # 模拟电池使用
        if self.status and not self.is_charging and self.battery_level > 0:
            self.battery_level = max(0, self.battery_level - 1)
        elif self.is_charging and self.battery_level < 100:
            self.battery_level = min(100, self.battery_level + 2)

    def to_dict(self):
        data = super().to_dict()
        data['cleaning_mode'] = self.cleaning_mode
        data['battery_level'] = self.battery_level
        data['is_charging'] = self.is_charging
        return data


class TuyaSmartPlug(SmartDevice):
    """涂鸦智能插座"""
    def __init__(self, device_id, power_consumption=12):
        super().__init__('涂鸦智能插座', device_id, power_consumption, protocol='tuya')
        self.provider = 'tuya'


class XiaomiAirPurifier(SmartDevice):
    """小米空气净化器"""
    def __init__(self, device_id, power_consumption=25):
        super().__init__('小米空气净化器', device_id, power_consumption, protocol='xiaomi')
        self.provider = 'xiaomi'
        self.mode = "auto" # auto, silent, favorite
        self.aqi = 35 # 空气质量指数

    def set_mode(self, mode):
        self.mode = mode
    
    def to_dict(self):
        data = super().to_dict()
        data['mode'] = self.mode
        data['aqi'] = self.aqi
        return data



class SmartHomeSystem:
    def __init__(self):
        self.devices = {}
        self.scenes = {}
        self.behavior_data = defaultdict(list)

    def add_device(self, device):
        self.devices[device.device_id] = device
        
    def remove_device(self, device_id):
        if device_id in self.devices:
            del self.devices[device_id]
            return True
        return False

    def collect_behavior_data(self, user_id, device_id, action, timestamp):
        self.behavior_data[user_id].append({
            'device_id': device_id,
            'action': action,
            'timestamp': timestamp
        })

    def predict_user_action(self, user_id):
        if user_id not in self.behavior_data or len(self.behavior_data[user_id]) == 0:
            return None, None
        
        # 简单的预测逻辑：返回最常用的设备和操作
        actions = self.behavior_data[user_id]
        device_action_count = defaultdict(int)
        
        for action in actions:
            key = (action['device_id'], action['action'])
            device_action_count[key] += 1
        
        if device_action_count:
            most_common = max(device_action_count.items(), key=lambda x: x[1])
            return most_common[0]
        
        return None, None

    def get_device_by_id(self, device_id):
        return self.devices.get(device_id)

    def execute_action(self, device_id, action):
        device = self.get_device_by_id(device_id)
        if not device:
            return False, f"设备 {device_id} 不存在"

        try:
            if action == 'turn_on':
                device.turn_on()
            elif action == 'turn_off':
                device.turn_off()
            elif action.startswith('set_brightness:'):
                if isinstance(device, SmartBulb):
                    brightness = int(action.split(':')[1])
                    device.set_brightness(brightness)
                else:
                    return False, "该设备不支持亮度调节"
            elif action == 'lock':
                if isinstance(device, SmartLock):
                    device.lock()
                else:
                    return False, "该设备不支持锁定操作"
            elif action == 'unlock':
                if isinstance(device, SmartLock):
                    device.unlock()
                else:
                    return False, "该设备不支持解锁操作"
            else:
                return False, f"不支持的操作: {action}"
            
            # 硬件指令下发
            if device.protocol != 'virtual':
                iot_manager.send_command(device.device_id, action, device.protocol)
            
            return True, "操作成功"
        except Exception as e:
            return False, str(e)

    def create_scene(self, scene_name, device_actions):
        self.scenes[scene_name] = device_actions

    def remove_scene(self, scene_name):
        if scene_name in self.scenes:
            del self.scenes[scene_name]
            return True
        return False

    def activate_scene(self, scene_name):
        if scene_name not in self.scenes:
            return False, f"场景 {scene_name} 不存在"
        
        results = []
        for device_id, action in self.scenes[scene_name]:
            success, message = self.execute_action(device_id, action)
            results.append({
                'device_id': device_id,
                'action': action,
                'success': success,
                'message': message
            })
        
        return True, results

    def calculate_energy_consumption(self):
        total_consumption = 0
        device_consumption = {}
        
        for device_id, device in self.devices.items():
            consumption = device.get_power_consumption()
            device_consumption[device_id] = consumption
            total_consumption += consumption
        
        return total_consumption, device_consumption

    def get_all_devices(self):
        return [device.to_dict() for device in self.devices.values()]

    def get_all_scenes(self):
        scenes_list = []
        for scene_name, actions in self.scenes.items():
            scenes_list.append({
                'id': scene_name,
                'name': scene_name,
                'actions': [{'device_id': device_id, 'action': action} for device_id, action in actions]
            })
        return scenes_list


# 创建Flask应用
app = Flask(__name__, static_folder='.')
CORS(app)  # 允许跨域请求

# JWT 配置
app.config["JWT_SECRET_KEY"] = "super-secret-key-change-this-in-production"  # 生产环境请修改
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = 3600  # Token 有效期 1 小时
jwt = JWTManager(app)

# 模拟用户数据库
users_db = {
    "admin": "admin123",  # 用户名: 密码
    "user": "password"
}

# 创建智能家居系统实例
smart_home = SmartHomeSystem()

# 初始化 AI 模块
ai_predictor = LSTMPredictor()
energy_optimizer = EnergyOptimizer()
fl_node = FederatedLearningNode()

# 初始化一些示例设备
bulb1 = SmartBulb('001')
socket1 = SmartSocket('002')
lock1 = SmartLock('003')
harmony_dev = HarmonyOSDevice('harmony_001')
tuya_plug = TuyaSmartPlug('tuya_001')
xiaomi_air = XiaomiAirPurifier('xiaomi_001')

smart_home.add_device(bulb1)
smart_home.add_device(socket1)
smart_home.add_device(lock1)
smart_home.add_device(harmony_dev)
smart_home.add_device(tuya_plug)
smart_home.add_device(xiaomi_air)

# 创建示例场景
smart_home.create_scene('回家场景', [('001', 'turn_on'), ('002', 'turn_on'), ('003', 'unlock')])
smart_home.create_scene('离家场景', [('001', 'turn_off'), ('002', 'turn_off'), ('003', 'lock')])


@app.route('/')
def index():
    """主页面"""
    return render_template('index.html')


@app.route('/<path:filename>')
def static_files(filename):
    """提供静态文件服务"""
    return send_from_directory('.', filename)


@app.route('/api/devices', methods=['GET'])
@jwt_required()
def get_devices():
    """获取所有设备"""
    try:
        devices = smart_home.get_all_devices()
        return jsonify(devices)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/devices/<device_id>', methods=['GET', 'DELETE'])
@jwt_required()
def device_operations(device_id):
    """获取或删除指定设备"""
    if request.method == 'GET':
        device = smart_home.get_device_by_id(device_id)
        if device:
            return jsonify(device.to_dict())
        else:
            return jsonify({'error': '设备未找到'}), 404
    elif request.method == 'DELETE':
        success = smart_home.remove_device(device_id)
        if success:
            return jsonify({'message': '设备已成功删除'})
        else:
            return jsonify({'error': '设备未找到或删除失败'}), 404


@app.route('/api/devices', methods=['POST'])
@jwt_required()
def add_device():
    """添加新设备"""
    try:
        data = request.get_json()
        device_type = data.get('device_type')
        device_id = data.get('device_id')
        
        if device_id is not None:
            device_id = str(device_id)

        protocol = data.get('protocol', 'virtual') # 默认虚拟
        provider = data.get('provider', 'system')
        
        if not device_type or not device_id:
            return jsonify({'error': '设备类型和设备ID不能为空'}), 400
        
        # 检查设备ID是否已存在
        if smart_home.get_device_by_id(device_id):
            return jsonify({'error': '设备ID已存在'}), 400
        
        # 创建设备
        if device_type == '智能灯泡':
            device = SmartBulb(device_id)
        elif device_type == '智能插座':
            device = SmartSocket(device_id)
        elif device_type == '智能门锁':
            device = SmartLock(device_id)
        elif device_type == '智能空调':
            device = SmartAirConditioner(device_id)
        elif device_type == '扫地机器人':
            device = SmartRobot(device_id)
        elif device_type == '鸿蒙设备':
            device = HarmonyOSDevice(device_id)
            protocol = 'harmony' # 强制鸿蒙协议
        else:
            return jsonify({'error': '不支持的设备类型'}), 400
        
        # 设置协议
        device.protocol = protocol
        device.provider = provider
        
        smart_home.add_device(device)
        return jsonify(device.to_dict()), 201
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/devices/control', methods=['POST'])
@jwt_required()
def control_device():
    """控制设备"""
    try:
        data = request.get_json()
        device_id = data.get('device_id')
        action = data.get('action')
        value = data.get('value')
        
        if not device_id or not action:
            return jsonify({'error': '设备ID和操作不能为空'}), 400
        
        # 处理带参数的操作
        if action == 'set_brightness' and value is not None:
            action = f'set_brightness:{value}'
        elif action == 'set_temperature' and value is not None:
            action = f'set_temperature:{value}'
        elif action == 'set_mode' and value is not None:
            action = f'set_mode:{value}'
        elif action == 'set_fan_speed' and value is not None:
            action = f'set_fan_speed:{value}'
        elif action == 'set_cleaning_mode' and value is not None:
            action = f'set_cleaning_mode:{value}'
        
        success, message = smart_home.execute_action(device_id, action)
        
        if success:
            device = smart_home.get_device_by_id(device_id)
            return jsonify({
                'success': True,
                'message': message,
                'device': device.to_dict() if device else None
            })
        else:
            return jsonify({'success': False, 'error': message}), 400
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/scenes', methods=['GET'])
@jwt_required()
def get_scenes():
    """获取所有场景"""
    try:
        scenes = smart_home.get_all_scenes()
        return jsonify(scenes)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/scenes', methods=['POST'])
def create_scene():
    """创建新场景"""
    try:
        data = request.get_json()
        scene_name = data.get('scene_name')
        device_actions = data.get('device_actions', [])
        
        if not scene_name:
            return jsonify({'error': '场景名称不能为空'}), 400
        
        if not device_actions:
            return jsonify({'error': '场景必须包含至少一个设备操作'}), 400
        
        # 转换为系统需要的格式
        actions = [(action['device_id'], action['action']) for action in device_actions]
        smart_home.create_scene(scene_name, actions)
        
        return jsonify({
            'id': scene_name,
            'name': scene_name,
            'actions': device_actions
        }), 201
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/scenes/<scene_id>', methods=['DELETE'])
def delete_scene(scene_id):
    try:
        success = smart_home.remove_scene(scene_id)
        if success:
            return jsonify({'message': '场景已成功删除'})
        else:
            return jsonify({'error': '场景未找到'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/scenes/<scene_id>/activate', methods=['POST'])
@jwt_required()
def activate_scene(scene_id):
    """激活场景"""
    try:
        success, results = smart_home.activate_scene(scene_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'场景 {scene_id} 激活成功',
                'results': results
            })
        else:
            return jsonify({'success': False, 'error': results}), 400
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/system/sync_devices', methods=['POST'])
@jwt_required()
def sync_devices():
    """同步第三方设备"""
    try:
        data = request.get_json()
        provider = data.get('provider')
        
        if not provider:
            return jsonify({'error': '未指定提供商'}), 400
            
        discovered = iot_manager.discover_devices(provider)
        
        added_count = 0
        updated_count = 0
        
        for d in discovered:
            device_id = str(d['device_id'])  # 确保ID为字符串类型
            # 检查设备是否已存在
            existing_device = smart_home.get_device_by_id(device_id)
            
            if existing_device:
                # 更新状态
                updated_count += 1
            else:
                # 添加新设备
                dev_type = d['type']
                name = d.get('name', device_id)
                
                # 创建实例
                if dev_type == '智能插座':
                    new_device = TuyaSmartPlug(device_id)
                elif dev_type == '智能灯泡':
                    new_device = SmartBulb(device_id)
                    new_device.protocol = 'tuya'
                    new_device.provider = 'tuya'
                elif dev_type == '智能空调':
                    new_device = SmartAirConditioner(device_id)
                    new_device.protocol = 'tuya'
                    new_device.provider = 'tuya'
                else:
                    new_device = SmartDevice(dev_type, device_id, protocol='tuya')
                    new_device.provider = 'tuya'
                
                new_device.name = name
                # 初始状态
                if d.get('status') == 'online':
                    new_device.status = True # 假设 online 就是开启，其实不一定，但暂且如此
                
                smart_home.add_device(new_device)
                added_count += 1
                
        return jsonify({
            'success': True,
            'message': f'同步完成: 新增 {added_count} 个设备, 更新 {updated_count} 个设备',
            'devices': discovered
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/energy', methods=['GET'])
@jwt_required()
def get_energy_data():
    """获取能耗数据"""
    try:
        total_consumption, device_consumption = smart_home.calculate_energy_consumption()
        
        energy_data = {
            'total_consumption': total_consumption,
            'devices': []
        }
        
        for device_id, device in smart_home.devices.items():
            energy_data['devices'].append({
                'device_id': device_id,
                'device_type': device.device_type,
                'status': device.status,
                'consumption': device_consumption[device_id]
            })
        
        return jsonify(energy_data)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/prediction/<user_id>', methods=['GET'])
@jwt_required()
def get_prediction(user_id):
    """获取用户行为预测"""
    try:
        device_id, action = smart_home.predict_user_action(user_id)
        
        if device_id and action:
            return jsonify({
                'predicted_device_id': device_id,
                'predicted_action': action
            })
        else:
            return jsonify({
                'predicted_device_id': None,
                'predicted_action': None,
                'message': '暂无预测数据'
            })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/behavior', methods=['POST'])
@jwt_required()
def collect_behavior():
    """收集用户行为数据"""
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        device_id = data.get('device_id')
        action = data.get('action')
        timestamp = data.get('timestamp', time.strftime('%Y-%m-%d %H:%M:%S'))
        
        if not all([user_id, device_id, action]):
            return jsonify({'error': '用户ID、设备ID和操作不能为空'}), 400
        
        smart_home.collect_behavior_data(user_id, device_id, action, timestamp)
        
        return jsonify({
            'success': True,
            'message': '行为数据收集成功'
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/ai/behavior_curve', methods=['GET'])
def get_behavior_curve():
    """获取用户行为习惯曲线（AI vs 规则引擎）"""
    try:
        data = ai_predictor.generate_behavior_curve()
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/ai/optimize', methods=['POST'])
@jwt_required()
def run_optimization():
    """运行多目标能耗优化"""
    try:
        data = request.get_json()
        # 默认参数
        user_prefs = {
            'target_temp': float(data.get('target_temp', 24)),
            'target_brightness': int(data.get('target_brightness', 80))
        }
        
        result = energy_optimizer.optimize(user_prefs)
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': '接口不存在'}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': '服务器内部错误'}), 500


@app.route('/api/system/status', methods=['GET'])
@jwt_required()
def get_system_status():
    """获取系统运行状态（边缘计算/硬件）"""
    return jsonify(iot_manager.get_edge_status())


@app.route('/api/auth/login', methods=['POST'])
def login():
    """用户登录获取 Token"""
    username = request.json.get("username", None)
    password = request.json.get("password", None)
    
    if username not in users_db or users_db[username] != password:
        return jsonify({"msg": "用户名或密码错误"}), 401

    access_token = create_access_token(identity=username)
    return jsonify(access_token=access_token)


@app.route('/api/fl/register', methods=['POST'])
@jwt_required()
def fl_register():
    """注册联邦学习客户端"""
    client_id = fl_node.register_client()
    return jsonify({"client_id": client_id})


@app.route('/api/fl/global_model', methods=['GET'])
@jwt_required()
def get_global_model():
    """获取全局模型参数"""
    return jsonify({"weights": fl_node.get_global_model()})


@app.route('/api/fl/train', methods=['POST'])
@jwt_required()
def fl_train():
    """上传本地训练后的参数 (模拟)"""
    data = request.get_json()
    client_id = data.get('client_id')
    
    # 模拟本地训练
    new_weights = fl_node.train_local(client_id)
    if new_weights:
        return jsonify({"success": True, "weights": new_weights})
    else:
        return jsonify({"error": "客户端未注册或无效"}), 400




@app.route('/api/system/config', methods=['GET', 'POST'])
@jwt_required()
def handle_config():
    """获取或更新系统配置"""
    config_path = 'config.json'
    
    if request.method == 'GET':
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    return jsonify(json.load(f))
            except Exception as e:
                return jsonify({'error': f'无法读取配置文件: {str(e)}'}), 500
        else:
            # 返回默认结构
            return jsonify({
                "system": {"mode": "simulation"},
                "mqtt": {"broker": "broker.emqx.io", "port": 1883},
                "tuya": {"enabled": False},
                "xiaomi": {"enabled": False}
            })
            
    elif request.method == 'POST':
        try:
            new_config = request.get_json()
            if not new_config:
                return jsonify({'error': '配置内容不能为空'}), 400
            
            # 写入文件
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(new_config, f, indent=4, ensure_ascii=False)
            
            # 触发 IoT 桥接层重载
            iot_manager.reload_config(config_path)
            
            return jsonify({'message': '配置已保存并生效'}), 200
        except Exception as e:
            return jsonify({'error': f'保存配置失败: {str(e)}'}), 500


@app.route('/api/fl/aggregate', methods=['POST'])
@jwt_required()
def fl_aggregate():
    """触发服务端参数聚合 (仅管理员可调用，这里简化为任意认证用户)"""
    result = fl_node.aggregate_parameters()
    return jsonify(result)


if __name__ == '__main__':
    # 设置模板文件夹为当前目录
    app.template_folder = '.'
    app.static_folder = '.'
    
    print("智能家居系统Web服务启动中...")
    print("访问地址: https://localhost:5000 (HTTPS 已启用)")
    
    # 使用 adhoc 证书启用 HTTPS (开发环境)
    # 注意：浏览器会提示证书不安全，这是正常的
    app.run(debug=True, host='0.0.0.0', port=5000, ssl_context='adhoc')
