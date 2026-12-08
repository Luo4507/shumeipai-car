# 树莓派小车智能控制项目

基于 **树莓派 5 + LOBOROBOT 套件** 的智能小车项目：网页遥控、自动驾驶、超声波雷达建图、电脑摄像头手势控制。

## 📁 项目结构

```
shumeipai/
├── pi/                        # 【树莓派端】部署到 ~/shumeipai/
│   ├── car_remote.py          #   ★ 主服务: 网页遥控+自动驾驶+雷达+房间测绘 (端口5001)
│   ├── shows/                 #   表演节目
│   │   ├── car_show.py        #     串烧表演(两只老虎/跳舞/避障漫游/蛇形/螺旋)
│   │   └── dance_once.py      #     单独表演跳舞
│   ├── demos/                 #   基础演示
│   │   ├── slow_drive.py      #     慢速行驶
│   │   └── square_drive.py    #     走正方形
│   └── tests/                 #   传感器测试
│       ├── us_diag.py         #     超声波诊断
│       ├── us_drive_test.py   #     超声波避障行驶测试
│       └── gimbal_test.py     #     云台联动测试
├── pc/                        # 【电脑端】
│   ├── gesture_client.py      #   ★ 手势控制(挥动/画圆画方/握拳, --test为纯识别模式)
│   ├── tools/                 #   诊断工具
│   │   ├── pi.py              #     Jupyter WebSocket 远程执行命令
│   │   ├── cam_diag.py        #     摄像头画面冻结诊断
│   │   ├── cam_idx_test.py    #     摄像头索引枚举
│   │   └── inspect_model.py   #     ONNX 模型 I/O 检查
│   └── models/                #   AI 模型(不入库, 见其中 README 下载)
├── scripts/
│   └── deploy.ps1             #   一键部署 pi/ 到树莓派并重启服务
└── docs/                      #   设计文档
```

## 🚀 快速开始

```powershell
# 1. 部署树莓派端 (自动上传+重启服务)
powershell -File scripts\deploy.ps1

# 2. 网页遥控器: 手机/电脑浏览器打开
#    http://192.168.1.111:5001
#    功能: 方向控制 / 自动驾驶 / 雷达扫描 / 房间测绘

# 3. 手势控制 (电脑端, 需先下载模型到 pc/models/)
python pc\gesture_client.py          # 实际控制
python pc\gesture_client.py --test   # 纯识别测试(不连车)
```

## 🖐 手势表

| 手势 | 动作 |
|------|------|
| 快速左/右/上/下挥 | 转向/前进/后退 |
| 空中画圆 | 圆形轨迹行驶 |
| 空中画方 | 方形轨迹行驶 |
| ✊ 握拳 | 急停 |
| 手离开画面 1.2s | 安全停车 |

## 🔌 硬件引脚 (LOBOROBOT)

| 部件 | 引脚/通道 |
|------|-----------|
| 左电机 | forward=22, backward=27, enable=18 |
| 右电机 | forward=25, backward=24, enable=23 |
| 超声波 | Trig=20, Echo=21 |
| 超声波云台舵机 | PCA9685 (I2C 0x40) 通道0 |
| 摄像头云台 | PCA9685 通道1(pan), 通道2(tilt) |
| 蜂鸣器 | 17 |
| 红/绿 LED | 6 / 5 |
| 用户按键 | 19 |
| 循迹传感器 | 左13 / 右26 |
| 红外避障 | 左12 / 右16 |

依赖树莓派上厂商库: `/home/pi/makerobo_code/LOBOROBOT.py` (PCA9685 驱动)

## 🗺 路线图

- [x] 网页遥控 + 看门狗安全停车
- [x] 超声波云台自动驾驶 (边开边扫描)
- [x] 手势控制 (运动追踪+骨骼关键点)
- [x] 房间测绘 (360° 极坐标建图)
- [ ] 摄像头修复 (排线) → 视频遥控/视觉识别
- [ ] 循迹巡逻卫兵
- [ ] 多点位建图 / 简易 SLAM
