// 智能家居系统前端JavaScript代码

class SmartHomeApp {
    constructor() {
        this.devices = [];
        this.scenes = [];
        this.currentTab = 'devices';
        this.token = localStorage.getItem('access_token');
        this.flClientId = localStorage.getItem('fl_client_id'); // 尝试从本地存储恢复 ID
        
        // 如果有 token，尝试初始化；否则显示登录框
        if (this.token) {
            this.init();
            document.getElementById('loginModal').style.display = 'none';
            this.updateUserInfo();
        } else {
            // 确保登录框显示
            document.getElementById('loginModal').style.display = 'flex';
        }

        // 绑定登录事件（独立于 init）
        this.bindLoginEvents();
    }

    async init() {
        this.bindEvents();
        await this.loadData(); // 等待数据加载完成
        this.updateSystemStatus(); // 获取系统状态
        
        // 确保切换到默认标签页，这样会触发 updateUI 并处理可见性
        this.switchTab(this.currentTab);
    }

    async updateSystemStatus() {
        try {
            const response = await this.fetchWithAuth('/api/system/status');
            if (response.ok) {
                const data = await response.json();
                
                const edgeNode = document.getElementById('edgeNodeInfo');
                const hwStatus = document.getElementById('hardwareStatus');
                
                if (edgeNode) {
                    edgeNode.innerHTML = `
                        <span style="color: var(--primary-color); font-weight: bold;">
                            ${data.edge_info.os} / ${data.edge_info.chipset}
                        </span>
                    `;
                }
                
                if (hwStatus) {
                    const statusText = data.mqtt_available 
                        ? (data.mqtt_connected ? 'MQTT 在线' : 'MQTT 离线') 
                        : '虚拟仿真模式 (Simulated)';
                    const statusColor = data.mqtt_connected ? '#2fa' : (data.mqtt_available ? '#fb0' : '#0df');
                    
                    hwStatus.innerHTML = `
                        <span style="color: ${statusColor}; font-weight: bold;">
                            ${statusText}
                        </span>
                    `;
                }
            }
        } catch (e) {
            console.error('获取系统状态失败', e);
        }
    }

    bindLoginEvents() {
        // 登录表单
        document.getElementById('loginForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            const username = document.getElementById('username').value;
            const password = document.getElementById('password').value;
            
            try {
                const response = await fetch('/api/auth/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ username, password })
                });
                
                if (response.ok) {
                    const data = await response.json();
                    this.token = data.access_token;
                    localStorage.setItem('access_token', this.token);
                    localStorage.setItem('username', username);
                    
                    document.getElementById('loginModal').style.display = 'none';
                    this.showNotification('登录成功', 'success');
                    this.updateUserInfo();
                    
                    // 登录成功后初始化
                    await this.init();
                } else {
                    this.showNotification('用户名或密码错误', 'error');
                }
            } catch (error) {
                this.showNotification('登录请求失败', 'error');
            }
        });

        // 退出按钮
        const logoutBtn = document.getElementById('logoutBtn');
        if (logoutBtn) {
            logoutBtn.addEventListener('click', () => {
                this.token = null;
                localStorage.removeItem('access_token');
                localStorage.removeItem('username');
                location.reload(); // 刷新页面
            });
        }
    }

    updateUserInfo() {
        const username = localStorage.getItem('username');
        const userSpan = document.getElementById('currentUser');
        if (userSpan && username) {
            userSpan.textContent = `当前用户: ${username}`;
        }
    }

    // 封装带 Token 的 fetch
    async fetchWithAuth(url, options = {}) {
        if (!options.headers) {
            options.headers = {};
        }
        if (this.token) {
            options.headers['Authorization'] = `Bearer ${this.token}`;
        }
        
        const response = await fetch(url, options);
        
        if (response.status === 401) {
            // Token 过期或无效
            this.showNotification('会话已过期，请重新登录', 'error');
            this.token = null;
            localStorage.removeItem('access_token');
            document.getElementById('loginModal').style.display = 'flex';
            throw new Error('Unauthorized');
        }
        
        return response;
    }

    // 绑定事件监听器
    bindEvents() {
        // ... (保留原有代码)
        // 导航标签切换
        document.querySelectorAll('.nav-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const target = e.target.closest('.nav-btn'); // Handle icon click
                if (target) {
                    this.switchTab(target.dataset.tab);
                }
            });
        });

        // 生态卡片点击事件
        document.querySelectorAll('.ecosystem-card').forEach(card => {
            card.addEventListener('click', () => {
                const provider = card.dataset.provider;
                this.startCloudSync(provider);
            });
        });

        // AI 优化按钮
        const optBtn = document.getElementById('runOptimizationBtn');
        if (optBtn) {
            optBtn.addEventListener('click', () => {
                this.runOptimization();
            });
        }
        
        // 联邦学习按钮
        const startFLBtn = document.getElementById('startFLBtn');
        if (startFLBtn) {
            startFLBtn.addEventListener('click', () => this.startFederatedLearning());
        }
        
        const aggFLBtn = document.getElementById('aggregateFLBtn');
        if (aggFLBtn) {
            aggFLBtn.addEventListener('click', () => this.aggregateFederatedLearning());
        }

        // 添加设备
        const addDeviceBtn = document.getElementById('addDeviceBtn');
        if(addDeviceBtn) {
            addDeviceBtn.addEventListener('click', () => {
                this.showAddDeviceModal();
            });
        }
        
        // ... (保留其他事件绑定)
        // 创建场景
        const createSceneBtn = document.getElementById('createSceneBtn');
        if (createSceneBtn) {
            createSceneBtn.addEventListener('click', () => {
                this.showCreateSceneModal();
            });
        }

        // 刷新能耗数据
        const refreshEnergyBtn = document.getElementById('refreshEnergyBtn');
        if (refreshEnergyBtn) {
            refreshEnergyBtn.addEventListener('click', () => {
                this.refreshEnergyData();
            });
        }

        // 刷新行为曲线按钮
        const refreshBehaviorBtn = document.getElementById('refreshBehaviorBtn');
        if (refreshBehaviorBtn) {
            refreshBehaviorBtn.addEventListener('click', () => {
                this.loadBehaviorChart();
                this.showNotification('正在模拟新的行为数据...', 'info');
            });
        }

        // 系统设置按钮
        const settingsBtn = document.getElementById('systemSettingsBtn');
        if (settingsBtn) {
            settingsBtn.addEventListener('click', () => {
                this.loadSystemConfig();
                this.showModal('settingsModal');
            });
        }
        
        // 设置选项卡切换
        document.querySelectorAll('.settings-tabs .tab-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                e.preventDefault();
                // 移除所有 active 类
                document.querySelectorAll('.settings-tabs .tab-btn').forEach(b => b.classList.remove('active'));
                document.querySelectorAll('.config-section').forEach(s => s.style.display = 'none');
                
                // 激活当前
                e.target.classList.add('active');
                const targetId = e.target.dataset.target;
                document.getElementById(targetId).style.display = 'block';
            });
        });

        // 模态框关闭事件
        this.bindModalEvents();

        // 表单提交事件
        this.bindFormEvents();
    }
    
    // ... (其他方法保持不变，但所有 fetch 调用需要替换为 fetchWithAuth)
    
    // 模拟云端同步
    async startCloudSync(provider) {
        const progressDiv = document.getElementById('syncProgress');
        const bar = document.getElementById('syncProgressBar');
        const status = document.getElementById('syncStatus');
        
        progressDiv.style.display = 'block';
        bar.style.width = '0%';
        
        const steps = [
            { w: '20%', t: '正在连接云端 API...' },
            { w: '50%', t: '验证 OAuth2 授权...' },
            { w: '80%', t: '正在获取设备列表...' },
            { w: '100%', t: '同步完成！' }
        ];
        
        for (let step of steps) {
            status.textContent = step.t;
            bar.style.width = step.w;
            await new Promise(r => setTimeout(r, 800));
        }
        
        try {
            // 调用真实同步接口
            const response = await this.fetchWithAuth('/api/system/sync_devices', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ provider })
            });
            
            if (response.ok) {
                const data = await response.json();
                this.showNotification(data.message || '同步完成', 'success');
                
                // 刷新列表
                await this.loadData();
                this.updateUI();
            } else {
                this.showNotification('同步失败，请检查配置', 'error');
            }
        } catch (e) {
            console.error('同步请求失败', e);
            this.showNotification('同步请求失败', 'error');
        }
        
        this.hideModal('addDeviceModal');
        if (progressDiv) progressDiv.style.display = 'none';
    }

    // 联邦学习相关方法
    async startFederatedLearning() {
        const logArea = document.getElementById('flLogs');
        const progressBar = document.getElementById('localTrainProgress');
        const uploadArrow = document.getElementById('uploadArrow');
        const statusText = document.getElementById('flModelStatus');
        const aggBtn = document.getElementById('aggregateFLBtn');
        const startBtn = document.getElementById('startFLBtn');
        
        // 1. 注册客户端 (如果未注册)
        if (!this.flClientId) {
            try {
                this.logFL('正在注册联邦学习客户端...');
                const response = await this.fetchWithAuth('/api/fl/register', { method: 'POST' });
                const data = await response.json();
                this.flClientId = data.client_id;
                localStorage.setItem('fl_client_id', this.flClientId); // 持久化存储 ID
                document.getElementById('flClientId').textContent = this.flClientId;
                this.logFL(`客户端注册成功 ID: ${this.flClientId}`);
            } catch (e) {
                this.logFL('注册失败', 'error');
                return;
            }
        }
        
        // 2. 模拟本地训练
        startBtn.disabled = true;
        statusText.textContent = "本地训练中...";
        statusText.className = "value status-training";
        progressBar.style.width = "0%";
        
        this.logFL('开始本地训练 (Privacy-Preserving Local Training)...');
        
        // 模拟进度条
        let progress = 0;
        const interval = setInterval(() => {
            progress += 10;
            progressBar.style.width = `${progress}%`;
            if (progress >= 100) {
                clearInterval(interval);
                this.finishLocalTraining(progressBar, uploadArrow, statusText, aggBtn, startBtn);
            }
        }, 200);
    }
    
    async finishLocalTraining(progressBar, uploadArrow, statusText, aggBtn, startBtn) {
        // 3. 上传参数
        this.logFL('本地训练完成，正在加密上传参数...');
        uploadArrow.classList.add('active');
        
        try {
            const response = await this.fetchWithAuth('/api/fl/train', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ client_id: this.flClientId })
            });
            
            if (response.ok) {
                this.logFL('参数上传成功，等待聚合。');
                statusText.textContent = "已上传，等待聚合";
                statusText.className = "value status-uploaded";
                aggBtn.disabled = false; // 允许聚合
            } else {
                const data = await response.json();
                if (response.status === 400 && data.error && (data.error.includes('未注册') || data.error.includes('无效'))) {
                    this.logFL('客户端 ID 已失效 (服务器可能已重启)，请重新开始训练以注册。', 'warning');
                    this.flClientId = null;
                    localStorage.removeItem('fl_client_id');
                    document.getElementById('flClientId').textContent = '未注册';
                } else {
                    this.logFL('参数上传失败: ' + (data.error || '未知错误'), 'error');
                }
            }
        } catch (e) {
            this.logFL('网络错误', 'error');
        } finally {
            uploadArrow.classList.remove('active');
            startBtn.disabled = false;
        }
    }
    
    async aggregateFederatedLearning() {
        const aggBtn = document.getElementById('aggregateFLBtn');
        const downloadArrow = document.getElementById('downloadArrow');
        const statusText = document.getElementById('flModelStatus');
        
        aggBtn.disabled = true;
        this.logFL('触发服务端参数聚合 (Secure Aggregation)...');
        
        try {
            const response = await this.fetchWithAuth('/api/fl/aggregate', { method: 'POST' });
            const result = await response.json();
            
            if (result.success) {
                this.logFL(`聚合完成! 当前轮次: ${result.round}, 参与节点: ${result.clients_aggregated}`);
                document.getElementById('flRound').textContent = result.round;
                
                // 模拟模型下发
                downloadArrow.classList.add('active');
                setTimeout(() => {
                    downloadArrow.classList.remove('active');
                    statusText.textContent = "空闲 (已同步全局模型)";
                    statusText.className = "value status-idle";
                    document.getElementById('localTrainProgress').style.width = "0%";
                    this.logFL('全局模型已更新至本地。');
                }, 1500);
            } else {
                this.logFL(result.message, 'error');
            }
        } catch (e) {
            this.logFL('聚合请求失败', 'error');
        }
    }
    
    logFL(msg, type = 'info') {
        const logArea = document.getElementById('flLogs');
        const p = document.createElement('p');
        p.textContent = `[${new Date().toLocaleTimeString()}] ${msg}`;
        if (type === 'error') p.style.color = '#ff4d4f';
        logArea.prepend(p);
    }

    // ... (修改 loadData 使用 fetchWithAuth)
    async loadData() {
        try {
            // 加载设备数据
            const devicesResponse = await this.fetchWithAuth('/api/devices');
            if (devicesResponse.ok) {
                this.devices = await devicesResponse.json();
            }

            // 加载场景数据
            const scenesResponse = await this.fetchWithAuth('/api/scenes');
            if (scenesResponse.ok) {
                this.scenes = await scenesResponse.json();
            }
        } catch (error) {
            // 使用模拟数据 (仅当非 401 错误时)
            if (error.message !== 'Unauthorized') {
                console.warn('加载数据失败，使用模拟数据', error);
                this.loadMockData();
            }
        }
    }


    // 绑定模态框事件
    bindModalEvents() {
        // 添加设备模态框
        document.getElementById('closeAddDevice').addEventListener('click', () => {
            this.hideModal('addDeviceModal');
        });
        document.getElementById('cancelAddDevice').addEventListener('click', () => {
            this.hideModal('addDeviceModal');
        });

        // 创建场景模态框
        document.getElementById('closeCreateScene').addEventListener('click', () => {
            this.hideModal('createSceneModal');
        });
        document.getElementById('cancelCreateScene').addEventListener('click', () => {
            this.hideModal('createSceneModal');
        });

        // 设备控制模态框
        document.getElementById('closeDeviceControl').addEventListener('click', () => {
            this.hideModal('deviceControlModal');
        });

        // 点击模态框背景关闭
        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) {
                    this.hideModal(modal.id);
                }
            });
        });
    }

    // 绑定表单事件
    // 加载系统配置
    async loadSystemConfig() {
        try {
            const response = await this.fetchWithAuth('/api/system/config');
            if (response.ok) {
                const config = await response.json();
                
                // MQTT
                if (config.mqtt) {
                    document.getElementById('mqtt_broker').value = config.mqtt.broker || '';
                    document.getElementById('mqtt_port').value = config.mqtt.port || '';
                    document.getElementById('mqtt_username').value = config.mqtt.username || '';
                    document.getElementById('mqtt_password').value = config.mqtt.password || '';
                }
                
                // Tuya
                if (config.tuya) {
                    document.getElementById('tuya_enabled').checked = config.tuya.enabled || false;
                    document.getElementById('tuya_access_id').value = config.tuya.access_id || '';
                    document.getElementById('tuya_access_key').value = config.tuya.access_key || '';
                    document.getElementById('tuya_user_id').value = config.tuya.user_id || '';
                    document.getElementById('tuya_region').value = config.tuya.region || 'cn';
                }
                
                // Xiaomi
                if (config.xiaomi) {
                    document.getElementById('xiaomi_enabled').checked = config.xiaomi.enabled || false;
                    document.getElementById('xiaomi_username').value = config.xiaomi.username || '';
                    document.getElementById('xiaomi_password').value = config.xiaomi.password || '';
                }
                
                // System
                if (config.system) {
                    document.getElementById('system_mode').value = config.system.mode || 'simulation';
                }
            }
        } catch (e) {
            console.error('加载配置失败', e);
            this.showNotification('加载系统配置失败', 'error');
        }
    }

    // 保存系统配置
    async saveSystemConfig(e) {
        e.preventDefault();
        
        const config = {
            mqtt: {
                broker: document.getElementById('mqtt_broker').value,
                port: parseInt(document.getElementById('mqtt_port').value) || 1883,
                username: document.getElementById('mqtt_username').value,
                password: document.getElementById('mqtt_password').value
            },
            tuya: {
                enabled: document.getElementById('tuya_enabled').checked,
                access_id: document.getElementById('tuya_access_id').value,
                access_key: document.getElementById('tuya_access_key').value,
                user_id: document.getElementById('tuya_user_id').value,
                region: document.getElementById('tuya_region').value
            },
            xiaomi: {
                enabled: document.getElementById('xiaomi_enabled').checked,
                username: document.getElementById('xiaomi_username').value,
                password: document.getElementById('xiaomi_password').value
            },
            system: {
                mode: document.getElementById('system_mode').value
            }
        };
        
        try {
            const response = await this.fetchWithAuth('/api/system/config', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(config)
            });
            
            if (response.ok) {
                this.showNotification('配置保存成功，服务重启中...', 'success');
                this.hideModal('settingsModal');
                
                // 稍微延迟后刷新状态
                setTimeout(() => this.updateSystemStatus(), 2000);
            } else {
                this.showNotification('配置保存失败', 'error');
            }
        } catch (e) {
            console.error('保存配置失败', e);
            this.showNotification('保存配置请求失败', 'error');
        }
    }

    bindFormEvents() {
        // 设置表单提交
        const settingsForm = document.getElementById('settingsForm');
        if (settingsForm) {
            settingsForm.addEventListener('submit', (e) => this.saveSystemConfig(e));
        }

        // 添加设备表单
        document.getElementById('addDeviceForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.addDevice();
        });

        // 创建场景表单
        document.getElementById('createSceneForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.createScene();
        });
    }

    // 切换标签页
    switchTab(tabName) {
        // 更新导航按钮状态
        document.querySelectorAll('.nav-btn').forEach(btn => {
            btn.classList.remove('active');
            if (btn.dataset.tab === tabName) {
                btn.classList.add('active');
            }
        });

        // 更新内容区域
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.remove('active');
        });
        document.getElementById(tabName).classList.add('active');

        this.currentTab = tabName;
        this.updateUI();

        // 如果切换到 AI 实验室，加载图表
        if (tabName === 'ai-lab') {
            this.loadBehaviorChart();
            this.updateFLUI(); // 更新联邦学习界面状态
        }
    }

    async loadBehaviorChart() {
        try {
            const response = await this.fetchWithAuth('/api/ai/behavior_curve');
            const data = await response.json();
            
            const ctx = document.getElementById('behaviorChart').getContext('2d');
            
            // 销毁现有图表
            if (this.behaviorChart) {
                this.behaviorChart.destroy();
            }
            
            this.behaviorChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: data.hours.map(h => `${h}:00`),
                    datasets: [{
                        label: '传统规则引擎 (固定阈值)',
                        data: data.rule_based,
                        borderColor: '#999',
                        borderDash: [5, 5],
                        fill: false,
                        tension: 0
                    }, {
                        label: 'AI 行为学习模型 (LSTM)',
                        data: data.lstm_predicted,
                        borderColor: '#0066ff',
                        backgroundColor: 'rgba(0, 102, 255, 0.1)',
                        fill: true,
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 1.2,
                            title: {
                                display: true,
                                text: '设备开启概率 / 活跃度'
                            }
                        },
                        x: {
                            title: {
                                display: true,
                                text: '时间 (24小时制)'
                            }
                        }
                    },
                    plugins: {
                        tooltip: {
                            mode: 'index',
                            intersect: false
                        }
                    }
                }
            });
            
        } catch (error) {
            console.error('加载行为数据失败:', error);
            // 如果 Chart 未定义（可能 CDN 加载失败），提示用户
            if (typeof Chart === 'undefined') {
                this.showNotification('Chart.js 加载失败，请检查网络连接', 'error');
            }
        }
    }

    updateFLUI() {
        const clientIdSpan = document.getElementById('flClientId');
        if (clientIdSpan) {
            if (this.flClientId) {
                clientIdSpan.textContent = this.flClientId;
            } else {
                clientIdSpan.textContent = '未注册';
            }
        }
    }

    async runOptimization() {
        const targetTemp = document.getElementById('targetTemp').value;
        const targetBright = document.getElementById('targetBright').value;
        const btn = document.getElementById('runOptimizationBtn');
        
        try {
            btn.disabled = true;
            btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> 计算中...';
            
            const response = await this.fetchWithAuth('/api/ai/optimize', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    target_temp: targetTemp,
                    target_brightness: targetBright
                })
            });
            
            const result = await response.json();
            
            // 更新 UI
            document.getElementById('optimizationResults').style.display = 'block';
            document.getElementById('origPower').textContent = result.original_power;
            
            document.getElementById('optPower').textContent = result.power;
            document.getElementById('optComfort').textContent = Math.round(result.comfort * 100);
            document.getElementById('optTemp').textContent = result.temp;
            document.getElementById('optBright').textContent = result.brightness;
            document.getElementById('savingsPercent').textContent = result.savings;
            
            this.showNotification('AI 优化方案计算完成', 'success');
            
        } catch (error) {
            this.showNotification('优化计算失败: ' + error.message, 'error');
        } finally {
            btn.disabled = false;
            btn.innerHTML = '<i class="fas fa-calculator"></i> 开始 AI 优化';
        }
    }

    // 显示模态框
    showModal(modalId) {
        document.getElementById(modalId).classList.add('show');
    }

    // 隐藏模态框
    hideModal(modalId) {
        document.getElementById(modalId).classList.remove('show');
        // 清空表单
        const form = document.querySelector(`#${modalId} form`);
        if (form) {
            form.reset();
        }
    }

    // 切换添加设备模态框的标签页
    switchAddDeviceTab(tabName) {
        // 更新按钮状态
        const buttons = document.querySelectorAll('#addDeviceModal .tab-btn');
        buttons.forEach(btn => {
            btn.classList.remove('active');
            // Reset styles
            btn.style.borderBottom = '2px solid transparent';
            btn.style.color = 'var(--text-secondary)';
        });
        
        // Find the active button and style it
        const activeBtn = Array.from(buttons).find(btn => btn.getAttribute('onclick').includes(tabName));
        if (activeBtn) {
            activeBtn.classList.add('active');
            activeBtn.style.borderBottom = '2px solid var(--primary-color)';
            activeBtn.style.color = 'var(--text-primary)';
        }

        // 更新面板显示
        document.getElementById('manualAddPanel').style.display = tabName === 'manual' ? 'block' : 'none';
        document.getElementById('cloudSyncPanel').style.display = tabName === 'cloud' ? 'block' : 'none';
    }

    // 显示添加设备模态框
    showAddDeviceModal() {
        this.switchAddDeviceTab('manual'); // 默认显示手动添加
        this.showModal('addDeviceModal');
    }

    // 显示创建场景模态框
    showCreateSceneModal() {
        this.updateSceneDevicesList();
        this.showModal('createSceneModal');
    }

    // 添加设备
    async addDevice() {
        const deviceType = document.getElementById('deviceType').value;
        const deviceId = document.getElementById('deviceId').value;
        const deviceProtocol = document.getElementById('deviceProtocol').value;

        if (!deviceType || !deviceId) {
            this.showNotification('请填写完整的设备信息', 'error');
            return;
        }

        // 检查设备ID是否已存在
        if (this.devices.find(device => device.id === deviceId)) {
            this.showNotification('设备ID已存在', 'error');
            return;
        }

        // 确定 provider
        let provider = 'local';
        if (deviceProtocol === 'tuya') provider = 'tuya';
        if (deviceProtocol === 'xiaomi') provider = 'xiaomi';
        if (deviceProtocol === 'harmony') provider = 'harmony';

        try {
            const response = await this.fetchWithAuth('/api/devices', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    device_type: deviceType,
                    device_id: deviceId,
                    protocol: deviceProtocol,
                    provider: provider
                })
            });

            if (response.ok) {
                const newDevice = await response.json();
                this.devices.push(newDevice);
                this.hideModal('addDeviceModal');
                this.updateDevicesGrid();
                this.showNotification(`设备添加成功 (${this.getProtocolName(newDevice.protocol)})`, 'success');
            } else {
                throw new Error('添加设备失败');
            }
        } catch (error) {
            // 如果是因为未授权，不再执行模拟操作
            if (error.message === 'Unauthorized') return;
            
            // 模拟添加设备（用于演示）
            const newDevice = {
                id: deviceId,
                type: deviceType,
                status: false,
                brightness: deviceType === '智能灯泡' ? 0 : undefined,
                power_consumption: this.getDefaultPowerConsumption(deviceType),
                protocol: deviceProtocol,
                provider: provider
            };
            this.devices.push(newDevice);
            this.hideModal('addDeviceModal');
            this.updateDevicesGrid();
            this.showNotification('设备添加成功 (模拟)', 'success');
        }
    }
    
    getProtocolName(protocol) {
        if (protocol === 'mqtt') return 'MQTT';
        if (protocol === 'harmony') return '鸿蒙';
        if (protocol === 'tuya') return '涂鸦智能';
        if (protocol === 'xiaomi') return '米家';
        return '虚拟';
    }

    // 获取默认功耗
    getDefaultPowerConsumption(deviceType) {
        const powerMap = {
            '智能灯泡': 10,
            '智能插座': 5,
            '智能门锁': 2
        };
        return powerMap[deviceType] || 0;
    }

    // 控制设备
    async controlDevice(deviceId, action, value = null) {
        try {
            const response = await this.fetchWithAuth('/api/devices/control', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    device_id: deviceId,
                    action: action,
                    value: value
                })
            });

            if (response.ok) {
                const result = await response.json();
                const updated = result && result.device ? result.device : result;
                this.updateDeviceStatus(deviceId, updated);
                this.showNotification('操作成功', 'success');
            } else {
                throw new Error('控制设备失败');
            }
        } catch (error) {
            if (error.message === 'Unauthorized') return;
            // 模拟设备控制（用于演示）
            this.simulateDeviceControl(deviceId, action, value);
            this.showNotification('操作成功', 'success');
        }
    }
    
    // 删除设备
    async deleteDevice(deviceId) {
        try {
            const response = await this.fetchWithAuth(`/api/devices/${deviceId}`, {
                method: 'DELETE'
            });
            
            if (response.ok) {
                // 从设备列表中移除
                this.devices = this.devices.filter(device => device.id !== deviceId);
                this.updateDevicesGrid();
                this.updateEnergyData();
                this.showNotification('设备已成功删除', 'success');
            } else {
                throw new Error('删除设备失败');
            }
        } catch (error) {
            if (error.message === 'Unauthorized') return;
            // 模拟删除设备（用于演示）
            this.devices = this.devices.filter(device => device.id !== deviceId);
            this.updateDevicesGrid();
            this.updateEnergyData();
            this.showNotification('设备已成功删除', 'success');
        }
    }

    // 模拟设备控制
    simulateDeviceControl(deviceId, action, value) {
        const device = this.devices.find(d => d.id === deviceId);
        if (!device) return;

        switch (action) {
            case 'turn_on':
                device.status = true;
                break;
            case 'turn_off':
                device.status = false;
                break;
            case 'set_brightness':
                if (device.type === '智能灯泡') {
                    device.brightness = value;
                    device.status = value > 0;
                }
                break;
            case 'lock':
                if (device.type === '智能门锁') {
                    device.locked = true;
                }
                break;
            case 'unlock':
                if (device.type === '智能门锁') {
                    device.locked = false;
                }
                break;
        }
        this.updateDevicesGrid();
        this.updateEnergyData();
    }

    // 更新设备状态
    updateDeviceStatus(deviceId, status) {
        const device = this.devices.find(d => d.id === deviceId);
        if (device) {
            Object.assign(device, status);
            this.updateDevicesGrid();
            this.updateEnergyData();
        }
    }

    // 显示设备控制面板
    showDeviceControl(deviceId) {
        const device = this.devices.find(d => d.id === deviceId);
        if (!device) return;

        document.getElementById('controlModalTitle').textContent = `控制 ${device.type} (${device.id})`;
        
        const controlsContainer = document.getElementById('deviceControls');
        controlsContainer.innerHTML = this.generateDeviceControls(device);
        
        this.bindDeviceControlEvents(device);
        this.showModal('deviceControlModal');
    }

    // 生成设备控制界面
    generateDeviceControls(device) {
        let controls = `
            <div class="device-control-panel">
                <h4>${device.type} (${device.id})</h4>
                <div class="device-status">
                    <span class="status-indicator ${device.status ? 'on' : ''}"></span>
                    <span>状态: ${device.status ? '开启' : '关闭'}</span>
                </div>
                <div class="device-controls">
                    <button class="control-btn on" onclick="app.controlDevice('${device.id}', 'turn_on')">
                        <i class="fas fa-power-off"></i> 开启
                    </button>
                    <button class="control-btn off" onclick="app.controlDevice('${device.id}', 'turn_off')">
                        <i class="fas fa-power-off"></i> 关闭
                    </button>
                </div>
        `;

        if (device.type === '智能灯泡') {
            controls += `
                <div class="brightness-control">
                    <label for="brightnessSlider">亮度控制</label>
                    <input type="range" id="brightnessSlider" class="brightness-slider" 
                           min="0" max="99" value="${device.brightness || 0}">
                    <div class="brightness-value">${device.brightness || 0}%</div>
                </div>
            `;
        }

        if (device.type === '智能门锁') {
            controls += `
                <div class="lock-controls">
                    <button class="control-btn ${device.locked ? 'on' : 'off'}" 
                            onclick="app.controlDevice('${device.id}', '${device.locked ? 'unlock' : 'lock'}')">
                        <i class="fas fa-${device.locked ? 'unlock' : 'lock'}"></i> 
                        ${device.locked ? '解锁' : '上锁'}
                    </button>
                </div>
            `;
        }
        
        if (device.type === '智能空调') {
             controls += `
                 <div class="ac-controls">
                     <div class="temperature-control">
                         <label for="temperatureSlider">温度控制</label>
                         <input type="range" id="temperatureSlider" class="temperature-slider" 
                                min="16" max="30" value="${device.temperature || 25}">
                         <div class="temperature-value">${device.temperature || 25}°C</div>
                     </div>
                     <div class="mode-control">
                         <label>模式选择</label>
                         <select id="acModeSelect" onchange="app.controlDevice('${device.id}', 'set_mode', this.value)">
                             <option value="制冷" ${device.mode === '制冷' ? 'selected' : ''}>制冷</option>
                             <option value="制热" ${device.mode === '制热' ? 'selected' : ''}>制热</option>
                             <option value="除湿" ${device.mode === '除湿' ? 'selected' : ''}>除湿</option>
                             <option value="自动" ${device.mode === '自动' ? 'selected' : ''}>自动</option>
                         </select>
                     </div>
                     <div class="fan-control">
                         <label>风速选择</label>
                         <select id="fanSpeedSelect" onchange="app.controlDevice('${device.id}', 'set_fan_speed', this.value)">
                             <option value="低" ${device.fan_speed === '低' ? 'selected' : ''}>低</option>
                             <option value="中" ${device.fan_speed === '中' ? 'selected' : ''}>中</option>
                             <option value="高" ${device.fan_speed === '高' ? 'selected' : ''}>高</option>
                             <option value="自动" ${device.fan_speed === '自动' ? 'selected' : ''}>自动</option>
                         </select>
                     </div>
                 </div>
             `;
         }
         
         if (device.type === '扫地机器人') {
             controls += `
                 <div class="robot-controls">
                     <div class="mode-control">
                         <label>清扫模式</label>
                         <select id="cleaningModeSelect" onchange="app.controlDevice('${device.id}', 'set_cleaning_mode', this.value)">
                             <option value="自动" ${device.cleaning_mode === '自动' ? 'selected' : ''}>自动</option>
                             <option value="局部" ${device.cleaning_mode === '局部' ? 'selected' : ''}>局部</option>
                             <option value="沿边" ${device.cleaning_mode === '沿边' ? 'selected' : ''}>沿边</option>
                             <option value="深度" ${device.cleaning_mode === '深度' ? 'selected' : ''}>深度</option>
                         </select>
                     </div>
                     <div class="battery-status">
                         <label>电池电量</label>
                         <div class="battery-indicator">
                             <div class="battery-level" style="width: ${device.battery_level || 100}%"></div>
                         </div>
                         <span>${device.battery_level || 100}%</span>
                     </div>
                     <div class="charging-control">
                         <button class="control-btn ${device.is_charging ? 'active' : ''}" 
                                 onclick="app.controlDevice('${device.id}', '${device.is_charging ? 'stop_charging' : 'start_charging'}')">
                             ${device.is_charging ? '停止充电' : '开始充电'}
                         </button>
                     </div>
                 </div>
             `;
         }

        controls += '</div>';
        return controls;
    }

    // 绑定设备控制事件
    bindDeviceControlEvents(device) {
        if (device.type === '智能灯泡') {
            const slider = document.getElementById('brightnessSlider');
            if (slider) {
                slider.addEventListener('input', (e) => {
                    const brightness = parseInt(e.target.value);
                    document.querySelector('.brightness-value').textContent = `${brightness}%`;
                });
                
                slider.addEventListener('change', (e) => {
                    const brightness = parseInt(e.target.value);
                    this.controlDevice(device.id, 'set_brightness', brightness);
                });
            }
        }
    }

    // 创建场景
    async createScene() {
        const sceneName = document.getElementById('sceneName').value;
        if (!sceneName) {
            this.showNotification('请输入场景名称', 'error');
            return;
        }

        // 收集选中的设备和操作
        const deviceActions = [];
        document.querySelectorAll('.scene-device-item').forEach(item => {
            const checkbox = item.querySelector('input[type="checkbox"]');
            const select = item.querySelector('select');
            if (checkbox && checkbox.checked && select) {
                deviceActions.push({
                    device_id: checkbox.value,
                    action: select.value
                });
            }
        });

        if (deviceActions.length === 0) {
            this.showNotification('请至少选择一个设备和操作', 'error');
            return;
        }

        try {
            const response = await this.fetchWithAuth('/api/scenes', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    scene_name: sceneName,
                    device_actions: deviceActions
                })
            });

            if (response.ok) {
                const newScene = await response.json();
                this.scenes.push(newScene);
                this.hideModal('createSceneModal');
                this.updateScenesGrid();
                this.showNotification('场景创建成功', 'success');
            } else {
                throw new Error('创建场景失败');
            }
        } catch (error) {
            // 模拟创建场景（用于演示）
            const newScene = {
                name: sceneName,
                actions: deviceActions,
                id: Date.now().toString()
            };
            this.scenes.push(newScene);
            this.hideModal('createSceneModal');
            this.updateScenesGrid();
            this.showNotification('场景创建成功', 'success');
        }
    }

    // 激活场景
    async activateScene(sceneId) {
        try {
            const response = await this.fetchWithAuth(`/api/scenes/${encodeURIComponent(sceneId)}/activate`, {
                method: 'POST'
            });

            if (response.ok) {
                this.showNotification('场景激活成功', 'success');
                await this.loadData(); // 重新加载数据
            } else {
                throw new Error('激活场景失败');
            }
        } catch (error) {
            // 模拟激活场景（用于演示）
            const scene = this.scenes.find(s => s.id === sceneId);
            if (scene) {
                scene.actions.forEach(action => {
                    this.simulateDeviceControl(action.device_id, action.action);
                });
                this.showNotification('场景激活成功', 'success');
            }
        }
    }

    // 更新场景设备列表
    updateSceneDevicesList() {
        const container = document.getElementById('sceneDevices');
        if (this.devices.length === 0) {
            container.innerHTML = '<p>暂无可用设备</p>';
            return;
        }

        container.innerHTML = this.devices.map(device => `
            <div class="scene-device-item">
                <div class="scene-device-info">
                    <input type="checkbox" value="${device.id}" id="scene_${device.id}">
                    <label for="scene_${device.id}">${device.type} (${device.id})</label>
                </div>
                <div class="scene-device-controls">
                    <select>
                        <option value="turn_on">开启</option>
                        <option value="turn_off">关闭</option>
                        ${device.type === '智能灯泡' ? '<option value="set_brightness:50">设置亮度50%</option>' : ''}
                        ${device.type === '智能门锁' ? '<option value="lock">上锁</option><option value="unlock">解锁</option>' : ''}
                    </select>
                </div>
            </div>
        `).join('');
    }


    // 加载模拟数据
    loadMockData() {
        this.devices = [
            {
                id: '001',
                type: '智能灯泡',
                status: false,
                brightness: 0,
                power_consumption: 10
            },
            {
                id: '002',
                type: '智能插座',
                status: true,
                power_consumption: 5
            },
            {
                id: '003',
                type: '智能门锁',
                status: false,
                locked: true,
                power_consumption: 2
            }
        ];

        this.scenes = [
            {
                id: '1',
                name: '回家场景',
                actions: [
                    { device_id: '001', action: 'turn_on' },
                    { device_id: '002', action: 'turn_on' },
                    { device_id: '003', action: 'unlock' }
                ]
            },
            {
                id: '2',
                name: '离家场景',
                actions: [
                    { device_id: '001', action: 'turn_off' },
                    { device_id: '002', action: 'turn_off' },
                    { device_id: '003', action: 'lock' }
                ]
            }
        ];
    }

    // 更新UI
    updateUI() {
        if (this.currentTab === 'devices') {
            this.updateDevicesGrid();
        } else if (this.currentTab === 'scenes') {
            this.updateScenesGrid();
        } else if (this.currentTab === 'energy') {
            this.updateEnergyData();
        }
    }

    // 更新设备网格
    updateDevicesGrid() {
        const grid = document.getElementById('devicesGrid');
        if (this.devices.length === 0) {
            grid.innerHTML = '<p class="no-data">暂无设备，请添加设备</p>';
            return;
        }

        grid.innerHTML = this.devices.map(device => this.generateDeviceCard(device)).join('');
    }

    // 生成设备卡片
    generateDeviceCard(device) {
        const iconClass = this.getDeviceIconClass(device.type);
        const isOn = device.status;
        
        const extraInfo = device.type === '智能灯泡' && device.brightness !== undefined 
            ? `亮度: ${device.brightness}%` 
            : device.type === '智能门锁' 
            ? `${device.locked ? '已锁定' : '已解锁'}` 
            : device.type === '智能空调'
            ? `${device.temperature}°C | ${device.mode}`
            : device.type === '扫地机器人'
            ? `电量: ${device.battery_level}% | ${device.is_charging ? '充电中' : '工作中'}`
            : '';

        // 根据 provider 显示来源图标
        let providerIcon = '';
        if (device.provider === 'tuya') {
            providerIcon = '<i class="fas fa-cube" title="来自涂鸦智能" style="color: #ff5900;"></i>';
        } else if (device.provider === 'xiaomi') {
            providerIcon = '<i class="fas fa-home" title="来自米家" style="color: #3bb300;"></i>';
        }

        const protocol = device.protocol || 'virtual';
        let protocolBadge = '';
        if (protocol === 'harmony') {
            protocolBadge = '<span class="protocol-badge harmony">鸿蒙</span>';
        } else if (protocol === 'mqtt') {
            protocolBadge = '<span class="protocol-badge mqtt">MQTT</span>';
        } else if (protocol === 'tuya') {
            protocolBadge = '<span class="protocol-badge tuya">涂鸦</span>';
        } else if (protocol === 'xiaomi') {
            protocolBadge = '<span class="protocol-badge xiaomi">米家</span>';
        } else {
            protocolBadge = '<span class="protocol-badge virtual">虚拟</span>';
        }

        return `
            <div class="device-card ${isOn ? 'active' : ''}" id="device-${device.id}">
                <div class="card-top">
                    <div class="device-icon ${iconClass}">
                        <i class="fas fa-${this.getDeviceIcon(device.type)}"></i>
                    </div>
                    <div class="device-badges">
                         ${providerIcon ? `<span class="provider-icon">${providerIcon}</span>` : ''}
                         ${protocolBadge}
                    </div>
                </div>
                
                <div class="device-content">
                    <h3 title="${device.type}">${device.type}</h3>
                    <p class="device-id">ID: ${device.id}</p>
                    ${extraInfo ? `<p class="device-extra">${extraInfo}</p>` : ''}
                </div>

                <div class="device-footer">
                    <div class="status-info">
                        <div class="status-dot ${isOn ? 'on' : 'off'}"></div>
                        <span class="status-text">${isOn ? '已开启' : '已关闭'}</span>
                    </div>
                    
                    <div class="action-buttons">
                        <button class="icon-btn power-btn ${isOn ? 'active' : ''}" 
                                onclick="app.controlDevice('${device.id}', '${isOn ? 'turn_off' : 'turn_on'}')"
                                title="${isOn ? '关闭' : '开启'}">
                            <i class="fas fa-power-off"></i>
                        </button>
                        <button class="icon-btn settings-btn" 
                                onclick="app.showDeviceControl('${device.id}')"
                                title="设置">
                            <i class="fas fa-cog"></i>
                        </button>
                        <button class="icon-btn delete-btn" 
                                onclick="app.deleteDevice('${device.id}')"
                                title="删除设备">
                            <i class="fas fa-trash-alt"></i>
                        </button>
                    </div>
                </div>
            </div>
        `;
    }

    // 获取设备图标类名
    getDeviceIconClass(deviceType) {
        const classMap = {
            '智能灯泡': 'bulb',
            '智能插座': 'socket',
            '智能门锁': 'lock',
            '智能空调': 'ac',
            '扫地机器人': 'robot'
        };
        return classMap[deviceType] || 'bulb';
    }

    // 获取设备图标
    getDeviceIcon(deviceType) {
        const iconMap = {
            '智能灯泡': 'lightbulb',
            '智能插座': 'plug',
            '智能门锁': 'lock',
            '智能空调': 'wind',
            '扫地机器人': 'robot'
        };
        return iconMap[deviceType] || 'lightbulb';
    }

    // 更新场景网格
    updateScenesGrid() {
        const grid = document.getElementById('scenesGrid');
        if (this.scenes.length === 0) {
            grid.innerHTML = '<p class="no-data">暂无场景，请创建场景</p>';
            return;
        }

        grid.innerHTML = this.scenes.map(scene => this.generateSceneCard(scene)).join('');
    }

    // 生成场景卡片
    generateSceneCard(scene) {
        const deviceCount = scene.actions ? scene.actions.length : 0;
        
        return `
            <div class="scene-card">
                <div class="scene-header">
                    <div class="scene-icon">
                        <i class="fas fa-magic"></i>
                    </div>
                    <div class="scene-info">
                        <h3>${scene.name}</h3>
                        <p>包含 ${deviceCount} 个设备操作</p>
                    </div>
                    <button class="delete-btn" onclick="app.deleteScene('${scene.id}')" title="删除场景">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
                <div class="scene-actions">
                    <button class="btn btn-primary" onclick="app.activateScene('${scene.id}')">
                        <i class="fas fa-play"></i>
                        激活场景
                    </button>
                </div>
            </div>
        `;
    }

    // 更新能耗数据
    updateEnergyData() {
        const totalEnergy = this.calculateTotalEnergy();
        document.getElementById('totalEnergy').textContent = `${totalEnergy} W`;
        
        const energyList = document.getElementById('energyList');
        energyList.innerHTML = this.devices.map(device => this.generateEnergyItem(device)).join('');
    }

    // 计算总能耗
    calculateTotalEnergy() {
        return this.devices.reduce((total, device) => {
            return total + (device.status ? device.power_consumption : 0);
        }, 0);
    }

    // 生成能耗项目
    generateEnergyItem(device) {
        const consumption = device.status ? device.power_consumption : 0;
        const iconClass = this.getDeviceIconClass(device.type);
        
        return `
            <div class="energy-item">
                <div class="energy-item-info">
                    <div class="energy-item-icon ${iconClass}">
                        <i class="fas fa-${this.getDeviceIcon(device.type)}"></i>
                    </div>
                    <div class="energy-item-details">
                        <h4>${device.type}</h4>
                        <p>ID: ${device.id} | 状态: ${device.status ? '开启' : '关闭'}</p>
                    </div>
                </div>
                <div class="energy-item-value">${consumption} W</div>
            </div>
        `;
    }

    // 刷新能耗数据
    async refreshEnergyData() {
        try {
            const response = await this.fetchWithAuth('/api/energy');
            if (response.ok) {
                const energyData = await response.json();
                // 更新能耗数据
                this.updateEnergyData();
                this.showNotification('能耗数据已更新', 'success');
            } else {
                throw new Error('获取能耗数据失败');
            }
        } catch (error) {
            // 模拟刷新
            this.updateEnergyData();
            this.showNotification('能耗数据已更新', 'success');
        }
    }

    // 显示通知
    showNotification(message, type = 'info') {
        // 创建通知元素
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.innerHTML = `
            <div class="notification-content">
                <i class="fas fa-${this.getNotificationIcon(type)}"></i>
                <span>${message}</span>
            </div>
        `;

        // 添加样式
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: ${this.getNotificationColor(type)};
            color: white;
            padding: 15px 20px;
            border-radius: 10px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
            z-index: 10000;
            animation: slideInRight 0.3s ease;
        `;

        document.body.appendChild(notification);

        // 3秒后自动移除
        setTimeout(() => {
            notification.style.animation = 'slideOutRight 0.3s ease';
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.parentNode.removeChild(notification);
                }
            }, 300);
        }, 3000);
    }

    // 获取通知图标
    getNotificationIcon(type) {
        const iconMap = {
            'success': 'check-circle',
            'error': 'exclamation-circle',
            'warning': 'exclamation-triangle',
            'info': 'info-circle'
        };
        return iconMap[type] || 'info-circle';
    }

    // 获取通知颜色
    getNotificationColor(type) {
        const colorMap = {
            'success': '#28a745',
            'error': '#dc3545',
            'warning': '#ffc107',
            'info': '#17a2b8'
        };
        return colorMap[type] || '#17a2b8';
    }
}

SmartHomeApp.prototype.deleteScene = async function(sceneId) {
    try {
        const response = await this.fetchWithAuth(`/api/scenes/${encodeURIComponent(sceneId)}`, { method: 'DELETE' });
        if (response.ok) {
            this.scenes = this.scenes.filter(s => s.id !== sceneId);
            this.updateScenesGrid();
            this.showNotification('场景已成功删除', 'success');
        } else {
            throw new Error('删除场景失败');
        }
    } catch (error) {
        if (error.message === 'Unauthorized') return;
        this.scenes = this.scenes.filter(s => s.id !== sceneId);
        this.updateScenesGrid();
        this.showNotification('场景已成功删除', 'success');
    }
};

// 添加通知动画样式
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOutRight {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
    
    .notification-content {
        display: flex;
        align-items: center;
        gap: 10px;
    }
    
    .no-data {
        text-align: center;
        color: #666;
        font-size: 1.1rem;
        padding: 40px;
        grid-column: 1 / -1;
    }

    .protocol-badge {
        font-size: 0.7em;
        padding: 2px 6px;
        border-radius: 4px;
        margin-left: 5px;
        vertical-align: middle;
        font-weight: normal;
    }
    .protocol-badge.harmony {
        background: rgba(234, 10, 142, 0.2);
        color: #ff2d55;
        border: 1px solid rgba(234, 10, 142, 0.3);
    }
    .protocol-badge.mqtt {
        background: rgba(40, 167, 69, 0.2);
        color: #28a745;
        border: 1px solid rgba(40, 167, 69, 0.3);
    }
    .protocol-badge.tuya {
        background: rgba(255, 89, 0, 0.2);
        color: #ff5900;
        border: 1px solid rgba(255, 89, 0, 0.3);
    }
    .protocol-badge.xiaomi {
        background: rgba(59, 179, 0, 0.2);
        color: #3bb300;
        border: 1px solid rgba(59, 179, 0, 0.3);
    }
    .protocol-badge.virtual {
        background: rgba(108, 117, 125, 0.2);
        color: #adb5bd;
        border: 1px solid rgba(108, 117, 125, 0.3);
    }
`;
document.head.appendChild(style);

// 初始化应用
let app;
document.addEventListener('DOMContentLoaded', () => {
    app = new SmartHomeApp();
});
