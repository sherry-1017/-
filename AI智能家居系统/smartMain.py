import random
import time
from collections import defaultdict
import tkinter as tk
from tkinter import ttk, messagebox
import re


class SmartDevice:
    def __init__(self, device_type, device_id, power_consumption=0):
        self.device_type = device_type
        self.device_id = device_id
        self.status = False
        self.power_consumption = power_consumption
        self.on_time = 0
        self.last_status_change_time = time.time()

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


class SmartBulb(SmartDevice):
    def __init__(self, device_id, power_consumption=10):
        super().__init__('智能灯泡', device_id, power_consumption)
        self.brightness = 0

    def set_brightness(self, brightness):
        if 0 <= brightness <= 99:
            self.brightness = brightness
        else:
            raise ValueError("亮度值无效，请输入0到99之间的数值。")


class SmartSocket(SmartDevice):
    def __init__(self, device_id, power_consumption=5):
        super().__init__('智能插座', device_id, power_consumption)


class SmartLock(SmartDevice):
    def __init__(self, device_id):
        super().__init__('智能门锁', device_id)

    def lock(self):
        if not self.status:
            self.status = True
            self.last_status_change_time = time.time()

    def unlock(self):
        if self.status:
            self.status = False
            self.on_time += time.time() - self.last_status_change_time
            self.last_status_change_time = time.time()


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

        # 简单的AI预测逻辑：统计最近5次操作中同一设备的最频繁操作
        recent_actions = [action for (d_id, action, _) in self.user_behavior_data[user_id][-5:] if d_id == self.user_behavior_data[user_id][-1][0]]
        if recent_actions:
            most_common_action = max(set(recent_actions), key=recent_actions.count)
            return self.user_behavior_data[user_id][-1][0], most_common_action
        else:
            return self.user_behavior_data[user_id][-1][0], random.choice(['turn_on', 'turn_off'])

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
                self.collect_behavior_data('user1', device_id, 'turn_on', time.time())
            elif action == 'turn_off':
                device.turn_off()
                self.collect_behavior_data('user1', device_id, 'turn_off', time.time())
            elif action.startswith('set_brightness:'):
                try:
                    brightness = int(action.split(':')[1])
                    if isinstance(device, SmartBulb):
                        device.set_brightness(brightness)
                        self.collect_behavior_data('user1', device_id, f'set_brightness:{brightness}', time.time())
                    else:
                        raise ValueError(f"{device.device_type} 不支持设置亮度操作。")
                except (IndexError, ValueError) as e:
                    messagebox.showerror("操作错误", str(e))
                    return
            elif action == 'lock':
                if isinstance(device, SmartLock):
                    device.lock()
                    self.collect_behavior_data('user1', device_id, 'lock', time.time())
                else:
                    raise ValueError(f"{device.device_type} 不支持锁定操作。")
            elif action == 'unlock':
                if isinstance(device, SmartLock):
                    device.unlock()
                    self.collect_behavior_data('user1', device_id, 'unlock', time.time())
                else:
                    raise ValueError(f"{device.device_type} 不支持解锁操作。")
            else:
                raise ValueError(f"未知操作: {action}")
            self.calculate_energy_consumption()
            status_info = f"当前状态: {'开' if device.status else '关'}"
            if isinstance(device, SmartBulb):
                status_info += f"，亮度: {device.brightness}%"
            messagebox.showinfo("操作成功", f"{device.device_type} (ID: {device.device_id}) 操作成功。{status_info}")
        else:
            messagebox.showerror("设备未找到", f"未找到ID为 {device_id} 的设备。")

    def create_scene(self, scene_name, device_actions):
        self.scenes[scene_name] = device_actions
        scene_status = ""
        for device_id, _ in device_actions:
            device = self.get_device_by_id(device_id)
            if device:
                status_info = f"状态: {'开' if device.status else '关'}"
                if isinstance(device, SmartBulb):
                    status_info += f"，亮度: {device.brightness}%"
                scene_status += f"{device.device_type} (ID: {device.device_id}) {status_info}\n"
        messagebox.showinfo("场景创建成功", f"场景 {scene_name} 创建成功，场景中设备状态:\n{scene_status}")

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
        current_energy = 0
        energy_detail = ""
        for device in self.devices:
            device_energy = device.get_power_consumption() * (time.time() - device.last_status_change_time + device.on_time) / 3600
            current_energy += device_energy
            energy_detail += f"{device.device_type} (ID: {device.device_id}) 功耗: {device_energy:.2f} 瓦时，开启时长: {device.on_time + (time.time() - device.last_status_change_time):.2f} 秒\n"
        self.total_energy_consumed += current_energy
        messagebox.showinfo("能耗信息", f"当前总能耗: {current_energy:.2f} 瓦时\n详细计算过程:\n{energy_detail}")


class SmartHomeGUI:
    def __init__(self, master, system):
        self.master = master
        self.system = system
        master.title("智能家居管理界面")
        master.geometry("1200x900")

        self.style = ttk.Style()
        self.style.theme_use('clam')

        self.create_widgets()

    def create_widgets(self):
        # 设备管理框架
        device_frame = ttk.LabelFrame(self.master, text="设备管理")
        device_frame.pack(pady=20, padx=20, fill='both', expand=True)

        self.device_listbox = tk.Listbox(device_frame, height=10)
        self.device_listbox.pack(side='left', fill='both', expand=True)

        device_type_frame = ttk.Frame(device_frame)
        device_type_frame.pack(side='right', padx=20)

        device_type_label = ttk.Label(device_type_frame, text="设备类型:")
        device_type_label.pack()

        self.device_type_options = ["智能灯泡", "智能灯泡","智能插座", "智能门锁"]
        self.device_type_variable = tk.StringVar()
        device_type_menu = ttk.OptionMenu(device_type_frame, self.device_type_variable, *self.device_type_options)
        device_type_menu.pack()

        device_id_label = ttk.Label(device_type_frame, text="设备ID:")
        device_id_label.pack()

        self.device_id_entry = ttk.Entry(device_type_frame)
        self.device_id_entry.pack()

        add_device_button = ttk.Button(device_type_frame, text="添加设备", command=self.add_device)
        add_device_button.pack(pady=10)

        action_label = ttk.Label(device_type_frame, text="操作:")
        action_label.pack()

        self.action_variable = tk.StringVar()
        self.update_action_menu()
        action_menu = ttk.OptionMenu(device_type_frame, self.action_variable, *self.get_action_options())
        action_menu.pack()

        control_device_button = ttk.Button(device_type_frame, text="控制设备", command=self.control_device)
        control_device_button.pack(pady=10)

        # 预测结果显示
        self.prediction_label = ttk.Label(self.master, text="")
        self.prediction_label.pack(pady=10)
        predict_button = ttk.Button(self.master, text="预测用户操作", command=self.show_prediction)
        predict_button.pack(pady=10)

        # 场景管理框架
        scene_frame = ttk.LabelFrame(self.master, text="场景管理")
        scene_frame.pack(pady=20, padx=20, fill='both', expand=True)

        self.scene_listbox = tk.Listbox(scene_frame, height=10)
        self.scene_listbox.pack(side='left', fill='both', expand=True)

        scene_name_frame = ttk.Frame(scene_frame)
        scene_name_frame.pack(side='right', padx=20)

        scene_name_label = ttk.Label(scene_name_frame, text="场景名称:")
        scene_name_label.pack()

        self.scene_name_entry = ttk.Entry(scene_name_frame)
        self.scene_name_entry.pack()

        create_scene_button = ttk.Button(scene_name_frame, text="创建场景", command=self.create_scene)
        create_scene_button.pack(pady=10)

        activate_scene_button = ttk.Button(scene_name_frame, text="激活场景", command=self.activate_scene)
        activate_scene_button.pack(pady=10)

        # 能耗查看按钮
        view_energy_button = ttk.Button(self.master, text="查看能耗", command=self.view_energy_consumption)
        view_energy_button.pack(pady=20)

        self.update_device_listbox()
        self.update_scene_listbox()

    def update_action_menu(self):
        selected_device = self.device_listbox.get(tk.ACTIVE)
        if selected_device:
            device_type = selected_device.split(' ')[0]
            if device_type == "智能灯泡":
                self.action_variable.set('其他操作')
                self.action_options = ['其他操作', 'turn_on', 'turn_off']
            elif device_type == "智能插座":
                self.action_variable.set('turn_on')
                self.action_options = ['turn_on', 'turn_off']
            elif device_type == "智能门锁":
                self.action_variable.set('lock')
                self.action_options = ['lock', 'unlock']
        else:
            self.action_options = ['turn_on', 'turn_off','turn_on','lock', 'unlock']

    def get_action_options(self):
        return self.action_options

    def add_device(self):
        device_type = self.device_type_variable.get()
        device_id = self.device_id_entry.get()
        if not re.fullmatch('[a-zA-Z0-9]+', device_id):
            messagebox.showerror("设备ID错误", "设备ID只能包含字母和数字。")
            return
        if device_type == "智能灯泡":
            self.system.add_device(SmartBulb(device_id))
        elif device_type == "智能插座":
            self.system.add_device(SmartSocket(device_id))
        elif device_type == "智能门锁":
            self.system.add_device(SmartLock(device_id))
        else:
            messagebox.showerror("设备类型错误", "无效的设备类型，请选择智能灯泡、智能插座或智能门锁。")
        self.update_device_listbox()

    def control_device(self):
        selected_device = self.device_listbox.get(tk.ACTIVE)
        if selected_device:
            try:
                device_id = selected_device.split('ID: ')[1].strip(')')
            except IndexError:
                messagebox.showerror("设备ID获取错误", "无法正确获取设备ID，请检查设备列表显示。")
                return
            action = self.action_variable.get()
            if action == '其他操作':
                self.open_brightness_window(device_id)
            else:
                try:
                    self.system.execute_action(device_id, action)
                except ValueError as e:
                    messagebox.showerror("操作错误", str(e))
            self.update_action_menu()

    def open_brightness_window(self, device_id):
        brightness_window = tk.Toplevel(self.master)
        brightness_window.title("设置灯泡亮度")
        brightness_window.geometry("300x200")

        brightness_label = ttk.Label(brightness_window, text="请输入亮度值(0 - 99):")
        brightness_label.pack(pady=10)

        brightness_entry = ttk.Entry(brightness_window)
        brightness_entry.pack(pady=10)

        def set_selected_brightness():
            try:
                brightness = int(brightness_entry.get())
                if 0 <= brightness <= 99:
                    self.system.execute_action(device_id, f'set_brightness:{brightness}')
                else:
                    messagebox.showerror("亮度值错误", "请输入0到99之间的数值。")
            except ValueError:
                messagebox.showerror("输入错误", "请输入有效的数字。")
            brightness_window.destroy()

        set_brightness_button = ttk.Button(brightness_window, text="设置亮度", command=set_selected_brightness)
        set_brightness_button.pack(pady=10)

    def create_scene(self):
        scene_name = self.scene_name_entry.get()
        if not scene_name:
            messagebox.showerror("场景名称错误", "场景名称不能为空。")
            return
        device_actions = []
        for device in self.device_listbox.get(0, tk.END):
            try:
                device_id = device.split('ID: ')[1].strip(')')
            except IndexError:
                continue
            action = 'turn_on'
            device_actions.append((device_id, action))
        self.system.create_scene(scene_name, device_actions)
        self.update_scene_listbox()

    def activate_scene(self):
        selected_scene = self.scene_listbox.get(tk.ACTIVE)
        if selected_scene:
            self.system.activate_scene(selected_scene)

    def view_energy_consumption(self):
        self.system.calculate_energy_consumption()

    def update_device_listbox(self):
        self.device_listbox.delete(0, tk.END)
        for device in self.system.devices:
            self.device_listbox.insert(tk.END, f"{device.device_type} (ID: {device.device_id})")

    def update_scene_listbox(self):
        self.scene_listbox.delete(0, tk.END)
        for scene in self.system.scenes:
            self.scene_listbox.insert(tk.END, scene)

    def show_prediction(self):
        user_id = 'user1'
        device_id, action = self.system.predict_user_action(user_id)
        device = self.system.get_device_by_id(device_id)
        if device:
            device_type = device.device_type
            prediction_text = f"预测结果: {device_type} (ID: {device_id}) 可能的操作是 {action}"
            if action.startswith('set_brightness:'):
                brightness = action.split(':')[1]
                prediction_text += f"，亮度设置为 {brightness}%"
            self.prediction_label.config(text=prediction_text)
        else:
            self.prediction_label.config(text="无法进行预测，行为数据不足。")


if __name__ == "__main__":
    system = SmartHomeSystem()
    root = tk.Tk()
    app = SmartHomeGUI(root, system)
    root.mainloop()
