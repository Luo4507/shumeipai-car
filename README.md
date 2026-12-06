# 树莓派小车智能控制项目

基于树莓派 5 + LOBOROBOT 套件（PCA9685 舵机云台 + HC-SR04 超声波 + 双电机 + 蜂鸣器 + LED + 红外传感器）的系列控制程序。

## 程序列表

| 文件 | 说明 |
|------|------|
| `car_remote.py` | 🚗 **网页遥控器 Pro**（Flask, 端口5001）：手机方向键控制 / 🤖 自动驾驶（超声波云台边开边扫描避障）/ 📡 实时雷达图 |
| `gesture_client.py` | 🖐 **手势控制**（电脑端运行）：摄像头运动追踪，挥手控制小车方向，手停车停 |
| `car_show.py` | 🎪 小车总动员串烧表演：音乐《两只老虎》+ 跳舞 + 迎宾 + 避障漫游 + 蛇形 + 螺旋 |
| `dance_once.py` | 单独表演跳舞节目 |
| `slow_drive.py` | 慢速行驶演示（前进/后退/转弯） |
| `square_drive.py` | 走正方形 |
| `us_drive_test.py` | 超声波避障行驶测试 |
| `us_diag.py` | 超声波传感器诊断 |
| `gimbal_test.py` | 超声波云台联动测试 |
| `pi.py` | 通过 Jupyter WebSocket 终端在树莓派远程执行命令的工具 |

## 快速开始

```bash
# 树莓派上启动网页遥控器
python3 car_remote.py
# 手机浏览器打开 http://<树莓派IP>:5001

# 电脑端启动手势控制 (需 pip install opencv-python numpy)
python gesture_client.py
```

## 硬件引脚

- 电机: 左(22/27/使能18) 右(25/24/使能23)
- 超声波: Trig=20, Echo=21, 云台舵机=PCA9685 ch0
- 蜂鸣器=17, 红LED=6, 绿LED=5, 按键=19
- 循迹: 左13/右26, 红外避障: 左12/右16
