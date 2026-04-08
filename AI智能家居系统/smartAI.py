import random
import time
from collections import defaultdict


# 定义智能家居设备的基类
class SmartDevice:
    def __init__(self, device_type, device_id, power_consumption=0):
        self.device_type = device_type
        self.device_id = device_id
        self.status = False
        self.power_consumption = power_consumption

    def turn_on(self):
        self.status = True
        print(f"{self.device_type} (ID: {self.device_id}) 已打开")

    def turn_off(self):
        self.status = False
        print(f"{self.device_type} (ID: {self.device_id}) 已关闭")

    def get_power_consumption(self):
        if self.status:
            return self.power_consumption
        return 0


# 智能灯泡类，继承自SmartDevice
class SmartBulb(SmartDevice):
    def __init__(self, device_id, power_consumption=10):
        super().__init__('智能灯泡', device_id, power_consumption)
        self.brightness = 0

    def set_brightness(self, brightness):
        if 0 <= brightness <= 100:
            self.brightness = brightness
            print(f"{self.device_type} (ID: {self.device_id}) 亮度已设置为 {brightness}%")
        else:
            print("亮度值无效，请输入0到100之间的数值。")


# 智能插座类，继承自SmartDevice
class SmartSocket(SmartDevice):
    def __init__(self, device_id, power_consumption=5):
        super().__init__('智能插座', device_id, power_consumption)


# 智能门锁类，继承自SmartDevice
class SmartLock(SmartDevice):
    def __init__(self, device_id):
        super().__init__('智能门锁', device_id)

    def lock(self):
        if not self.status:
            self.status = True
            print(f"{self.device_type} (ID: {self.device_id}) 已锁定")
        else:
            print(f"{self.device_type} (ID: {self.device_id}) 已经处于锁定状态")

    def unlock(self):
        if self.status:
            self.status = False
            print(f"{self.device_type} (ID: {self.device_id}) 已解锁")
        else:
            print(f"{self.device_type} (ID: {self.device_id}) 已经处于解锁状态")


# 智能家居系统类
class SmartHomeSystem:
    def __init__(self):
        self.devices = []
        self.user_behavior_data = defaultdict(list)
        self.scenes = {}
        self.total_energy_consumed = 0

    def add_device(self, device):
        self.devices.append(device)
        print(f"{device.device_type} (ID: {device.device_id}) 已添加到系统")

    def collect_behavior_data(self, user_id, device_id, action, timestamp):
        self.user_behavior_data[user_id].append((device_id, action, timestamp))
        print(f"已收集用户 {user_id} 对设备 {device_id} 的行为数据: {action} at {timestamp}")

    def predict_user_action(self, user_id):
        if not self.user_behavior_data[user_id]:
            return None, None

        # 简单的行为预测，根据最近一次操作的设备和操作类型进行预测
        last_device_id, last_action, _ = self.user_behavior_data[user_id][-1]
        possible_actions = ['turn_on', 'turn_off']
        if isinstance(self.get_device_by_id(last_device_id), SmartLock):
            if last_action == 'lock':
                possible_actions = ['unlock']
            else:
                possible_actions = ['lock']
        predicted_action = random.choice(possible_actions)
        return last_device_id, predicted_action

    def get_device_by_id(self, device_id):
        for device in self.devices:
            if device.device_id == device_id:
                return device
        return None

    def execute_action(self, device_id, action):
        device = self.get_device_by_id(device_id)
        if device:
            if action == 'turn_on':
                device.turn_on()
            elif action == 'turn_off':
                device.turn_off()
            elif action.startswith('set_brightness:'):
                brightness = int(action.split(':')[1])
                if isinstance(device, SmartBulb):
                    device.set_brightness(brightness)
                else:
                    print(f"{device.device_type} 不支持设置亮度操作。")
            elif action == 'lock':
                if isinstance(device, SmartLock):
                    device.lock()
                else:
                    print(f"{device.device_type} 不支持锁定操作。")
            elif action == 'unlock':
                if isinstance(device, SmartLock):
                    device.unlock()
                else:
                    print(f"{device.device_type} 不支持解锁操作。")
            else:
                print(f"未知操作: {action}")
            self.calculate_energy_consumption()
        else:
            print(f"未找到ID为 {device_id} 的设备。")

    def create_scene(self, scene_name, device_actions):
        self.scenes[scene_name] = device_actions
        print(f"场景 {scene_name} 创建成功。")

    def activate_scene(self, scene_name):
        if scene_name in self.scenes:
            for device_id, action in self.scenes[scene_name]:
                self.execute_action(device_id, action)
        else:
            print(f"未找到名为 {scene_name} 的场景。")

    def calculate_energy_consumption(self):
        current_energy = sum(device.get_power_consumption() for device in self.devices)
        self.total_energy_consumed += current_energy
        print(f"当前能耗: {current_energy} 瓦，总能耗: {self.total_energy_consumed} 瓦")


# 主程序
if __name__ == "__main__":
    system = SmartHomeSystem()

    # 添加各种模拟设备
    bulb1 = SmartBulb('001')
    socket1 = SmartSocket('002')
    lock1 = SmartLock('003')
    system.add_device(bulb1)
    system.add_device(socket1)
    system.add_device(lock1)

    # 模拟收集用户行为数据
    system.collect_behavior_data('user1', '001', 'turn_on', '2024-11-18 12:00:00')
    system.collect_behavior_data('user1', '002', 'turn_on', '2024-11-18 12:05:00')
    system.collect_behavior_data('user1', '003', 'lock', '2024-11-18 12:10:00')

    # 模拟预测用户行为并执行
    predicted_device_id, predicted_action = system.predict_user_action('user1')
    if predicted_device_id and predicted_action:
        system.execute_action(predicted_device_id, predicted_action)

    # 创建并激活场景
    system.create_scene('回家场景', [('001', 'turn_on'), ('002', 'turn_on'), ('003', 'unlock')])
    system.activate_scene('回家场景')

    # 模拟设备操作和能耗计算
    system.execute_action('001','set_brightness:50')
    time.sleep(1)  # 模拟设备运行一段时间
    system.execute_action('001', 'turn_off')