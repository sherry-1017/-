import random
import time
from collections import defaultdict
import tkinter as tk
from tkinter import messagebox


# 定义智能家居设备的基类
class SmartDevice:
    def __init__(self, device_type, device_id, power_consumption=0):
        self.device_type = device_type
        self.device_id = device_id
        self.status = False
        self.power_consumption = power_consumption

    def turn_on(self):
        self.status = True

    def turn_off(self):
        self.status = False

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
        else:
            raise ValueError("亮度值无效，请输入0到100之间的数值。")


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

    def unlock(self):
        if self.status:
            self.status = False


# 智能家居系统类
class SmartHomeSystem:
    def __init__(self):
        self.devices = []
        self.user_behavior_data = defaultdict(list)
        self.scenes = {}
        self.total_energy_consumed = 0

    def add_device(self, device):
        self.devices.append(device)

    def collect_behavior_data(self, user_id, device_id, action, timestamp):
        self.user_behavior_data[user_id].append((device_id, action, timestamp))

    def predict_user_action(self, user_id):
        if not self.user_behavior_data[user_id]:
            return None, None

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
                try:
                    brightness = int(action.split(':')[1])
                    if isinstance(device, SmartBulb):
                        device.set_brightness(brightness)
                    else:
                        raise ValueError(f"{device.device_type} 不支持设置亮度操作。")
                except (IndexError, ValueError) as e:
                    messagebox.showerror("操作错误", str(e))
            elif action == 'lock':
                if isinstance(device, SmartLock):
                    device.lock()
                else:
                    raise ValueError(f"{device.device_type} 不支持锁定操作。")
            elif action == 'unlock':
                if isinstance(device, SmartLock):
                    device.unlock()
                else:
                    raise ValueError(f"{device.device_type} 不支持解锁操作。")
            else:
                raise ValueError(f"未知操作: {action}")
            self.calculate_energy_consumption()
        else:
            messagebox.showerror("设备未找到", f"未找到ID为 {device_id} 的设备。")

    def create_scene(self, scene_name, device_actions):
        self.scenes[scene_name] = device_actions

    def activate_scene(self, scene_name):
        if scene_name in self.scenes:
            for device_id, action in self.scenes[scene_name]:
                try:
                    self.execute_action(device_id, action)
                except ValueError as e:
                    messagebox.showerror("场景执行错误", str(e))
        else:
            messagebox.showerror("场景未找到", f"未找到名为 {scene_name} 的场景。")

    def calculate_energy_consumption(self):
        current_energy = sum(device.get_power_consumption() for device in self.devices)
        self.total_energy_consumed += current_energy


# 创建主窗口
root = tk.Tk()
root.title("智能家居管理界面")
root.geometry("600x400")

system = SmartHomeSystem()


# 添加设备函数
def add_device():
    device_type = device_type_entry.get()
    device_id = device_id_entry.get()
    if device_type == "智能灯泡":
        system.add_device(SmartBulb(device_id))
    elif device_type == "智能插座":
        system.add_device(SmartSocket(device_id))
    elif device_type == "智能门锁":
        system.add_device(SmartLock(device_id))
    else:
        messagebox.showerror("设备类型错误", "无效的设备类型，请选择智能灯泡、智能插座或智能门锁。")
    update_device_listbox()


# 控制设备函数
def control_device():
    selected_device = device_listbox.get(tk.ACTIVE)
    if selected_device:
        device_id = selected_device.split(' ')[-1]
        action = action_entry.get()
        try:
            system.execute_action(device_id, action)
        except ValueError as e:
            messagebox.showerror("操作错误", str(e))


# 创建场景函数
def create_scene():
    scene_name = scene_name_entry.get()
    device_actions = []
    for device in device_listbox.get(0, tk.END):
        device_id = device.split(' ')[-1]
        action = f"turn_on"  # 这里简单默认打开操作，实际可扩展
        device_actions.append((device_id, action))
    system.create_scene(scene_name, device_actions)
    messagebox.showinfo("场景创建成功", f"场景 {scene_name} 创建成功。")


# 激活场景函数
def activate_scene():
    selected_scene = scene_listbox.get(tk.ACTIVE)
    if selected_scene:
        system.activate_scene(selected_scene)


# 查看能耗函数
def view_energy_consumption():
    system.calculate_energy_consumption()
    messagebox.showinfo("能耗信息", f"当前总能耗: {system.total_energy_consumed} 瓦")


# 显示设备列表
device_listbox = tk.Listbox(root)
device_listbox.pack(pady=10)

# 设备类型选择和ID输入
device_type_label = tk.Label(root, text="设备类型:")
device_type_label.pack()
device_type_options = ["智能灯泡", "智能插座", "智能门锁"]
device_type_variable = tk.StringVar(root)
device_type_variable.set(device_type_options[0])
device_type_menu = tk.OptionMenu(root, device_type_variable, *device_type_options)
device_type_menu.pack()

device_id_label = tk.Label(root, text="设备ID:")
device_id_label.pack()
device_id_entry = tk.Entry(root)
device_id_entry.pack()

add_device_button = tk.Button(root, text="添加设备", command=add_device)
add_device_button.pack(pady=10)


# 设备操作输入
action_label = tk.Label(root, text="操作:")
action_label.pack()
action_entry = tk.Entry(root)
action_entry.pack()

control_device_button = tk.Button(root, text="控制设备", command=control_device)
control_device_button.pack(pady=10)


# 场景管理
scene_name_label = tk.Label(root, text="场景名称:")
scene_name_label.pack()
scene_name_entry = tk.Entry(root)
scene_name_entry.pack()

create_scene_button = tk.Button(root, text="创建场景", command=create_scene)
create_scene_button.pack(pady=10)

scene_listbox = tk.Listbox(root)
scene_listbox.pack(pady=10)

activate_scene_button = tk.Button(root, text="激活场景", command=activate_scene)
activate_scene_button.pack(pady=10)


# 查看能耗按钮
view_energy_button = tk.Button(root, text="查看能耗", command=view_energy_consumption)
view_energy_button.pack(pady=10)


# 更新设备列表框
def update_device_listbox():
    device_listbox.delete(0, tk.END)
    for device in system.devices:
        device_listbox.insert(tk.END, f"{device.device_type} (ID: {device.device_id})")


# 更新场景列表框
def update_scene_listbox():
    scene_listbox.delete(0, tk.END)
    for scene in system.scenes:
        scene_listbox.insert(tk.END, scene)


root.mainloop()
