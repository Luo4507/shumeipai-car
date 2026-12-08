# 📡 小车 API 手册 (完整版)

小车的所有本领一览。两种用法:
- **简单方式**: `from car import Car` (learn/car.py, 推荐)
- **原始方式**: 直接发 HTTP 请求 (了解原理)

## 一、HTTP 接口总表

小车是一个网站服务器, 地址 `http://192.168.1.111:5001`

### 动作接口 (POST 请求)

| 接口 | 功能 | 参数 | car.py 对应 |
|------|------|------|-------------|
| /api/forward | 前进 | - | car.go() |
| /api/backward | 后退 | - | car.back() |
| /api/left | 左转 | - | car.left() |
| /api/right | 右转 | - | car.right() |
| /api/stop | 停止 | - | car.stop() |
| /api/spin | 转圈 | - | car.spin() |
| /api/beep | 鸣笛 | - | car.beep() |
| /api/led | 灯开关 | - | car.light() |
| /api/speed?v=0.3 | 调速 | v=0.15~1.0 | car.fast(30) |
| /api/wheel?side=left&dir=forward&t=2 | 单轮 | side/dir/v/t | car.wheel(...) |

### 智能任务 (POST)

| 接口 | 功能 | car.py 对应 |
|------|------|-------------|
| /api/auto | 自动驾驶开/关 | car.auto_on() / auto_off() |
| /api/scan | 雷达扫描7方向 | car.scan() |
| /api/map | 房间测绘360° | (第09课) |
| /api/arc | 圆形轨迹 | car.circle() |
| /api/square | 方形轨迹 | car.square() |

### 数据查询 (GET 请求)

| 接口 | 返回 | car.py 对应 |
|------|------|-------------|
| /api/distance | {"distance": 57.3} | car.distance() |
| /api/status | 全部状态(模式/距离/雷达/测绘) | - |

## 二、重要机制

### 1. 看门狗 (安全保护)
移动指令 1 秒内没续发 → 自动刹车。
所以 car.py 的 go_for() 会每 0.3 秒重发一次"续命"。

### 2. 速度 = PWM 占空比
fast(30) 意思是电机 30% 时间通电。太慢(<15%)电机推不动。

### 3. 转弯 = 差速
left() 其实是左轮反转+右轮正转。wheel() 可以单独控制每个轮子。

### 4. 超声波测距原理
发出声波 → 听到回声 → 距离 = 时间 × 声速 ÷ 2

## 三、原始 HTTP 调用示例

```python
import urllib.request, json

# 前进
urllib.request.urlopen(urllib.request.Request(
    "http://192.168.1.111:5001/api/forward", method="POST"))

# 测距
data = json.loads(urllib.request.urlopen(
    "http://192.168.1.111:5001/api/distance").read())
print(data["distance"], "cm")
```

## 四、硬件引脚表 (想深入硬件时看)

| 部件 | 引脚 |
|------|------|
| 左电机 | 22/27/使能18 |
| 右电机 | 25/24/使能23 |
| 超声波 | Trig=20 Echo=21 |
| 云台舵机 | PCA9685 通道0 |
| 蜂鸣器 | 17 |
| 红绿LED | 6/5 |
| 按键 | 19 |
| 循迹 | 左13 右26 |
| 红外避障 | 左12 右16 |
