import numpy as np
import random
from collections import defaultdict
import uuid

class FederatedLearningNode:
    """
    联邦学习节点模拟器
    包含：本地训练器 (Client) 和 参数聚合器 (Server)
    """
    def __init__(self):
        # 模拟全局模型参数 (权重)
        self.global_model_weights = np.random.normal(0, 0.1, (5, 5))
        self.clients = {} # 注册的客户端
        self.round = 0
    
    def register_client(self):
        client_id = str(uuid.uuid4())[:8]
        # 初始时客户端下载全局模型
        self.clients[client_id] = {
            "weights": np.copy(self.global_model_weights),
            "status": "idle" # idle, training, uploaded
        }
        return client_id

    def get_global_model(self):
        return self.global_model_weights.tolist()

    def train_local(self, client_id):
        """
        模拟客户端本地训练
        特点：数据不出本地，仅更新权重
        """
        if client_id not in self.clients:
            return None
        
        # 模拟基于本地数据的梯度下降
        # 假设每个用户的本地数据会导致权重向不同方向微调
        current_weights = self.clients[client_id]["weights"]
        
        # 模拟训练过程：添加一些噪声作为"学习到的新知识"
        # 实际上这里应该是 loss.backward()
        noise = np.random.normal(0, 0.05, (5, 5))
        new_weights = current_weights + noise
        
        self.clients[client_id]["weights"] = new_weights
        self.clients[client_id]["status"] = "uploaded"
        
        return new_weights.tolist()

    def aggregate_parameters(self):
        """
        服务端聚合参数 (FedAvg 算法)
        """
        uploaded_weights = []
        for client_id, data in self.clients.items():
            if data["status"] == "uploaded":
                uploaded_weights.append(data["weights"])
        
        if not uploaded_weights:
            return {
                "success": False,
                "message": "没有待聚合的更新"
            }
        
        # 计算平均权重
        new_global_weights = np.mean(uploaded_weights, axis=0)
        self.global_model_weights = new_global_weights
        
        # 更新轮次
        self.round += 1
        
        # 广播更新给所有客户端 (重置状态)
        for client_id in self.clients:
            self.clients[client_id]["weights"] = np.copy(self.global_model_weights)
            self.clients[client_id]["status"] = "idle"
            
        return {
            "success": True,
            "round": self.round,
            "clients_aggregated": len(uploaded_weights),
            "new_weights_sample": new_global_weights[0][:3].tolist() # 返回部分权重用于展示
        }

class LSTMPredictor:
    """
    简化的 LSTM (长短期记忆网络) 模拟器
    用于展示 AI 如何学习用户行为序列
    """
    def __init__(self):
        # 模拟 LSTM 权重 (在实际应用中这些是通过训练得到的)
        self.hidden_size = 10
        
    def generate_behavior_curve(self):
        """
        生成用户行为习惯曲线对比数据
        对比：传统规则引擎 vs LSTM 学习模型
        加入每日随机扰动，模拟真实生活中的不确定性
        """
        hours = list(range(24))
        
        # 随机化关键时间点 (模拟不同日子的作息变化)
        wake_up_time = random.randint(5, 8)  # 5点到8点起床
        come_home_time = random.randint(17, 19) # 17点到19点回家
        sleep_time = random.randint(22, 23)  # 22点到23点睡觉

        # 传统规则引擎：仍然是僵硬的固定阈值 (作为对比基准)
        rule_based = []
        for h in hours:
            if 18 <= h <= 23:
                rule_based.append(1.0) # 固定规则：晚上6点后开灯
            else:
                rule_based.append(0.0)
        
        # LSTM 模型：基于上下文动态调整预测
        lstm_data = []
        for h in hours:
            prob = 0.0
            
            # 早上时段 (动态)
            if wake_up_time <= h < wake_up_time + 2:
                # 起床高峰
                prob = 0.8 + random.uniform(-0.1, 0.1)
            elif wake_up_time + 2 <= h < come_home_time: 
                # 白天/上班 (低活跃)
                prob = 0.05 + random.uniform(0, 0.05)
            elif come_home_time <= h < come_home_time + 2: 
                # 刚回家高峰
                prob = 0.9 + random.uniform(-0.05, 0.05)
            elif come_home_time + 2 <= h < sleep_time: 
                # 晚间活动 (持续活跃)
                prob = 0.8 + random.uniform(-0.1, 0.1)
            elif h >= sleep_time:
                # 睡觉 (逐渐降低)
                decay = (h - sleep_time) * 0.3
                prob = max(0.02, 0.6 - decay)
            else:
                # 深夜 (凌晨)
                prob = 0.02 + random.uniform(0, 0.01)
            
            # 添加整体平滑噪声
            prob += random.uniform(-0.02, 0.02)
            lstm_data.append(max(0, min(1, prob)))
            
        return {
            "hours": hours,
            "rule_based": rule_based,
            "lstm_predicted": lstm_data,
            "simulated_day_info": { # 可选：返回当前模拟的场景描述
                "wake_up": f"{wake_up_time}:00",
                "home": f"{come_home_time}:00"
            }
        }

class EnergyOptimizer:
    """
    多目标能耗优化模块
    目标函数: Min(Energy_Cost) + Max(User_Comfort)
    """
    def __init__(self):
        pass

    def calculate_power(self, temp, brightness):
        # 简化的功率模型
        # 空调：基准功率 + 温差损耗
        # 假设环境温度 30度
        env_temp = 30
        ac_power = 500 + abs(env_temp - temp) * 50 # 瓦特
        
        # 灯光：线性关系
        light_power = brightness * 0.5 # 瓦特
        
        return ac_power + light_power

    def calculate_comfort(self, temp, target_temp, brightness, target_brightness):
        """
        计算舒适度指数 (0-1)
        基于高斯分布的思想，偏离目标越远舒适度下降越快
        """
        temp_diff = abs(temp - target_temp)
        bright_diff = abs(brightness - target_brightness)
        
        # 温度舒适度衰减系数
        c_temp = np.exp(-(temp_diff ** 2) / 10)
        
        # 亮度舒适度衰减系数
        c_bright = np.exp(-(bright_diff ** 2) / 500)
        
        return 0.6 * c_temp + 0.4 * c_bright # 温度权重稍大

    def optimize(self, user_prefs):
        """
        执行多目标优化
        """
        target_temp = user_prefs.get('target_temp', 24)
        target_brightness = user_prefs.get('target_brightness', 80)
        
        # 原始设置（用户设定）
        original_power = self.calculate_power(target_temp, target_brightness)
        original_comfort = 1.0 # 假设用户设定的就是最舒适的
        
        # 寻找最优解
        # 搜索空间：温度 +/- 2度，亮度 +/- 20%
        # 在保证舒适度下降不超过 10% 的前提下，寻找能耗最低点
        
        best_solution = {
            "temp": target_temp,
            "brightness": target_brightness,
            "power": original_power,
            "comfort": original_comfort,
            "savings": 0
        }
        
        min_acceptable_comfort = 0.85 # 用户可接受的最小舒适度
        
        # 简单的网格搜索
        for t in np.arange(max(18, target_temp - 3), min(30, target_temp + 3), 0.5):
            for b in np.arange(max(0, target_brightness - 30), min(100, target_brightness + 10), 5):
                comfort = self.calculate_comfort(t, target_temp, b, target_brightness)
                power = self.calculate_power(t, b)
                
                # 优化目标：满足舒适度约束的前提下，最小化能耗
                if comfort >= min_acceptable_comfort:
                    if power < best_solution["power"]:
                        best_solution = {
                            "temp": round(t, 1),
                            "brightness": int(b),
                            "power": round(power, 2),
                            "comfort": round(comfort, 2),
                            "savings": 0
                        }
        
        # 计算节电比例
        savings = (original_power - best_solution["power"]) / original_power
        best_solution["savings"] = round(savings * 100, 2) # 百分比
        best_solution["original_power"] = round(original_power, 2)
        
        return best_solution
