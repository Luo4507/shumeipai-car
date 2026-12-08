# 树莓派小车智能控制项目

基于 **树莓派 5 + LOBOROBOT 套件** 的智能小车项目：网页遥控、自动驾驶、超声波雷达建图、电脑摄像头手势控制、少儿编程课程。

## ✨ 功能总览

| 功能 | 入口 | 说明 |
|------|------|------|
| 📱 网页遥控 | http://192.168.1.111:5001 | 方向/速度/鸣笛/灯光, 按住动松手停 |
| 🤖 自动驾驶 | 网页按钮 / `/api/auto` | 超声波云台边开边扫描, 自动避障 |
| 📡 雷达扫描 | 网页按钮 / `/api/scan` | 云台扫 7 方向, 网页实时雷达图 |
| 🗺 房间测绘 | 网页按钮 / `/api/map` | 原地转360°画出房间轮廓图 |
| 🖐 手势控制 | `pc/gesture_client.py` | 挥动/画圆画方/握拳, 骨骼关键点识别 |
| 🛞 单轮控制 | `/api/wheel` | 独立控制左右轮, 差速原理 |
| 📚 少儿课程 | `learn/` | 10节课+挑战任务, 从零学编程 |

## 📁 项目结构

```
shumeipai/
├── learn/                     # 【少儿编程课堂】
│   ├── README.md              #   家长指南+课程表
│   ├── car.py                 #   ★ 儿童版API(魔法棒)
│   ├── API手册.md              #   全部接口+原理讲解
│   └── 课程/                   #   第01~10课 + 挑战任务
├── pi/                        # 【树莓派端】部署到 ~/shumeipai/
│   ├── car_remote.py          #   ★ 主服务: 全部HTTP接口 (端口5001)
│   ├── shows/                 #   表演: car_show / dance_once
│   ├── demos/                 #   演示: slow_drive / square_drive
│   └── tests/                 #   测试: us_diag / us_drive_test /
│                              #         gimbal_test / wheel_test
├── pc/                        # 【电脑端】
│   ├── gesture_client.py      #   ★ 手势控制 (--test 纯识别模式)
│   ├── tools/
│   │   ├── car_api.py         #   ★ Python客户端库 (from car_api import Car)
│   │   ├── pi.py              #   Jupyter WebSocket 远程执行
│   │   └── cam_*.py           #   摄像头诊断工具
│   └── models/                #   AI模型(不入库, 见其中README)
├── scripts/deploy.ps1         # 一键部署 pi/ 到树莓派并重启服务
└── docs/                      # 设计文档
```

## 🚀 快速开始

```powershell
# 部署树莓派端 (上传+重启服务)
powershell -File scripts\deploy.ps1

# 网页遥控: 浏览器打开 http://192.168.1.111:5001

# 手势控制 (需先按 pc/models/README.md 下载模型)
python pc\gesture_client.py          # 实战模式
python pc\gesture_client.py --test   # 纯识别测试

# 孩子学编程: 从第01课开始
cd learn
python car.py                        # 测试连通(鸣笛)
python 课程/第01课_认识小车.py
```

## 🐍 Python 控制小车 (3行代码)

```python
from car_api import Car      # pc/tools/car_api.py
car = Car()
car.move("forward", 2)       # 前进2秒(自动续命+自动停)
```

儿童版更简单的 API 见 `learn/car.py`。

## 📡 HTTP API 一览

| 接口 (POST) | 功能 |
|-------------|------|
| /api/forward · backward · left · right · stop | 移动 |
| /api/speed?v=0.3 | 调速 (0.15~1.0) |
| /api/wheel?side=left&dir=forward&v=0.3&t=2 | 单轮控制 |
| /api/beep · led · spin | 鸣笛 · 灯光 · 转圈 |
| /api/auto · scan · map · arc · square | 自动驾驶 · 雷达 · 测绘 · 圆/方轨迹 |
| GET /api/distance | 单次测距 |
| GET /api/status | 全部状态 JSON |

完整文档: `learn/API手册.md`

## 🖐 手势表

| 手势 | 动作 |
|------|------|
| 快速左/右/上/下挥 | 转向/前进/后退 |
| 空中画圆 / 画方 | 圆形 / 方形轨迹 |
| ✊ 握拳 | 急停 |
| 手离开画面 1.2s | 安全停车 |

## 🔌 硬件引脚 (LOBOROBOT)

| 部件 | 引脚/通道 |
|------|-----------|
| 左电机 | forward=22, backward=27, enable=18 |
| 右电机 | forward=25, backward=24, enable=23 |
| 超声波 | Trig=20, Echo=21 |
| 超声波云台舵机 | PCA9685 (I2C 0x40) 通道0 |
| 蜂鸣器 / 红LED / 绿LED / 按键 | 17 / 6 / 5 / 19 |
| 循迹 / 红外避障 | 13,26 / 12,16 |

依赖厂商库: `/home/pi/makerobo_code/LOBOROBOT.py`

## 🛡 安全机制

- **看门狗**: 移动指令1秒未续发 → 自动刹车
- **单轮超时**: /api/wheel 最长5秒自动停
- **手势失联**: 手离开画面1.2秒 → 急停
- **网页"停"按钮**: 任何模式下立即停车

## 🗺 路线图

- [x] 网页遥控 + 看门狗
- [x] 超声波云台自动驾驶
- [x] 手势控制 (运动追踪+骨骼关键点+形状识别)
- [x] 房间测绘 (360° 极坐标建图)
- [x] 单轮控制 (差速基础)
- [x] 少儿编程课程 (learn/)
- [ ] 摄像头修复 (排线) → 视频遥控/视觉识别
- [ ] 循迹巡逻卫兵
- [ ] 多点位建图 / 简易 SLAM
