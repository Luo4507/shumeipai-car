"""
us_drive_test.py - 超声波避障行驶测试
慢速前进 + 实时测距, <25cm 停车鸣笛并绕障, 运行 20 秒
"""
import lgpio, time
from gpiozero import Robot, Motor, Buzzer

robot = Robot(left=Motor(forward=22, backward=27, enable=18),
              right=Motor(forward=25, backward=24, enable=23))
bz = Buzzer(17)

h = lgpio.gpiochip_open(0)
TRIG, ECHO = 20, 21
lgpio.gpio_claim_output(h, TRIG)
lgpio.gpio_claim_input(h, ECHO)

def distance_cm():
    lgpio.gpio_write(h, TRIG, 0); time.sleep(0.02)
    lgpio.gpio_write(h, TRIG, 1); time.sleep(0.00001)
    lgpio.gpio_write(h, TRIG, 0)
    t0 = time.time()
    while lgpio.gpio_read(h, ECHO) == 0 and time.time() - t0 < 0.08: pass
    t1 = time.time()
    while lgpio.gpio_read(h, ECHO) == 1 and time.time() - t1 < 0.15: pass
    t2 = time.time()
    d = (t2 - t1) * 34300 / 2
    return d if d < 300 else 999  # 超时视为无障碍

SPEED = 0.25
SAFE = 25.0   # 安全距离 cm
avoids = 0

print("测试开始: 慢速前进, 前方 <25cm 自动避障, 20 秒")
end = time.time() + 20
try:
    robot.forward(SPEED)
    while time.time() < end:
        d = distance_cm()
        print(f"  前方 {d:6.1f} cm", flush=True)
        if d < SAFE:
            avoids += 1
            robot.stop()
            bz.on(); time.sleep(0.15); bz.off()
            print("  !! 障碍物, 停车绕障", flush=True)
            robot.backward(SPEED); time.sleep(0.5)
            robot.left(SPEED); time.sleep(0.7)
            robot.forward(SPEED)
        time.sleep(0.1)
except KeyboardInterrupt:
    print("手动停止")
finally:
    robot.stop()
    lgpio.gpiochip_close(h)
    print(f"测试结束, 共避障 {avoids} 次")
