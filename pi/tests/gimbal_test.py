"""
gimbal_test.py - 超声波云台联动测试
舵机(通道0)转到不同角度, 每个角度测距 3 次
"""
import sys, time
sys.path.insert(0, "/home/pi/makerobo_code")
import lgpio
from LOBOROBOT import LOBOROBOT

servo = LOBOROBOT()
h = lgpio.gpiochip_open(0)
TRIG, ECHO = 20, 21
lgpio.gpio_claim_output(h, TRIG)
lgpio.gpio_claim_input(h, ECHO)

def measure():
    lgpio.gpio_write(h, TRIG, 0); time.sleep(0.03)
    lgpio.gpio_write(h, TRIG, 1); time.sleep(0.00001)
    lgpio.gpio_write(h, TRIG, 0)
    t0 = time.time()
    while lgpio.gpio_read(h, ECHO) == 0 and time.time() - t0 < 0.08: pass
    t1 = time.time()
    while lgpio.gpio_read(h, ECHO) == 1 and time.time() - t1 < 0.15: pass
    d = (time.time() - t1) * 34300 / 2
    return d if d < 300 else 999

def sweep_to(angle):
    servo.set_servo_angle(0, angle)
    time.sleep(0.8)   # 等舵机转到位

print("云台扫描测试: 左(135) -> 中(90) -> 右(45) -> 左(45相对) ...")
print("(角度定义来自教程: 90=正前方)\n")
results = {}
for angle in (90, 45, 135, 90):
    sweep_to(angle)
    ds = [measure() for _ in range(3)]
    avg = sum(ds) / len(ds)
    results[angle] = avg
    side = {45: "右侧", 90: "正前", 135: "左侧"}[angle]
    print(f"角度 {angle:3d} ({side}): {ds[0]:6.1f} / {ds[1]:6.1f} / {ds[2]:6.1f} cm  平均 {avg:6.1f} cm")

sweep_to(90)
lgpio.gpiochip_close(h)
spread = max(results.values()) - min(results.values())
print(f"\n各方向最大读数差: {spread:.1f} cm", "-> 云台转动有效, 方向区分明显" if spread > 10 else "-> 各方向读数接近(可能前方开阔, 可用遮挡物再试)")
