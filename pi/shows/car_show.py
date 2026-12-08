"""
car_show.py - 小车总动员串烧表演
节目: 开场 -> 跳舞 -> 迎宾 -> 避障漫游 -> 蛇形 -> 螺旋画圈 -> 谢幕
"""
import sys, time, math, threading
sys.path.insert(0, "/home/pi/makerobo_code")

from gpiozero import Robot, Motor, LED, Button, TonalBuzzer
from gpiozero.tones import Tone
from LOBOROBOT import LOBOROBOT

robot = Robot(left=Motor(forward=22, backward=27, enable=18),
              right=Motor(forward=25, backward=24, enable=23))
red = LED(6)
green = LED(5)
bz = TonalBuzzer(17)
btn = Button(19, pull_up=True)
obs_l = Button(12, pull_up=True)   # 0=有障碍
obs_r = Button(16, pull_up=True)
servo = LOBOROBOT()                 # PCA9685: ch0=超声波头, ch1=云台pan, ch2=云台tilt

SPEED = 0.3
FREQ = {"G3":196.0, "C4":261.6, "D4":293.7, "E4":329.6, "F4":349.2, "G4":392.0, "A4":440.0}

def tone(hz):
    bz.play(Tone(hz))

def beep(n=1, dur=0.12, gap=0.12):
    for _ in range(n):
        tone(440); time.sleep(dur); bz.stop(); time.sleep(gap)

def leds(red_on, green_on):
    red.value = 1 if red_on else 0
    green.value = 1 if green_on else 0

def led_flash(times=3, dt=0.15):
    for i in range(times):
        leds(i % 2 == 0, i % 2 == 1); time.sleep(dt)
    leds(False, False)

# ---------------- 音乐线程 ----------------
# 两只老虎
MELODY = [("C4",.3),("D4",.3),("E4",.3),("C4",.3),
          ("C4",.3),("D4",.3),("E4",.3),("C4",.3),
          ("E4",.3),("F4",.3),("G4",.6),
          ("E4",.3),("F4",.3),("G4",.6),
          ("G4",.18),("A4",.18),("G4",.18),("F4",.18),("E4",.3),("C4",.3),
          ("G4",.18),("A4",.18),("G4",.18),("F4",.18),("E4",.3),("C4",.3),
          ("D4",.3),("G3",.3),("C4",.6),
          ("D4",.3),("G3",.3),("C4",.6)]
def play_melody():
    for n, d in MELODY:
        tone(FREQ[n]); time.sleep(d)
    bz.stop()

# ---------------- 节目 ----------------
def opening():
    print("[节目0] 开场: 鸣笛 + 灯光 + 云台归位")
    servo.set_servo_angle(0, 90); servo.set_servo_angle(1, 90); servo.set_servo_angle(2, 90)
    time.sleep(0.5)
    beep(2)
    led_flash(4)

def dance():
    print("[节目1] 跳舞: 音乐 + 摇摆 + 旋转 + S走位")
    t = threading.Thread(target=play_melody); t.start()
    for _ in range(4):
        robot.left(SPEED); time.sleep(0.25)
        robot.right(SPEED); time.sleep(0.25)
    robot.stop()
    robot.left(0.4); time.sleep(1.6); robot.stop()
    robot.value = (0.35, 0.15); time.sleep(1.0)
    robot.value = (0.15, 0.35); time.sleep(1.0)
    robot.value = (0.35, 0.15); time.sleep(1.0)
    robot.stop()
    robot.right(0.4); time.sleep(1.6); robot.stop()
    t.join()

def welcome():
    print("[节目2] 迎宾: 云台扫视, 请按一下车上的按键!")
    servo.set_servo_angle(0, 45); time.sleep(0.6)
    servo.set_servo_angle(0, 135); time.sleep(0.6)
    servo.set_servo_angle(0, 90); time.sleep(0.4)
    green.on()
    print("    (10秒内按键有惊喜)")
    btn.wait_for_press(timeout=10)
    if btn.is_pressed:
        beep(1, 0.3)
        servo.set_servo_angle(2, 60); time.sleep(0.5)
        servo.set_servo_angle(2, 110); time.sleep(0.5)
        servo.set_servo_angle(2, 90); time.sleep(0.3)
        led_flash(4, 0.1)
        print("    收到按键! 点头致意")
    else:
        print("    没等到按键, 继续下个节目")
    green.off()

def roam(seconds=25):
    print(f"[节目3] 避障漫游 {seconds} 秒: 红外避障自动绕障")
    end = time.time() + seconds
    avoid_count = 0
    robot.forward(SPEED)
    while time.time() < end:
        ol, orr = obs_l.is_pressed, obs_r.is_pressed
        if ol or orr:
            avoid_count += 1
            robot.stop(); beep(1, 0.1)
            robot.backward(SPEED); time.sleep(0.5)
            if ol and not orr:
                robot.right(SPEED); time.sleep(0.6)
            elif orr and not ol:
                robot.left(SPEED); time.sleep(0.6)
            else:
                robot.left(SPEED); time.sleep(1.0)
            robot.forward(SPEED)
        time.sleep(0.05)
    robot.stop()
    print(f"    漫游结束, 共触发避障 {avoid_count} 次")

def snake():
    print("[节目4] 蛇形走位: 正弦转向")
    t0 = time.time()
    while time.time() - t0 < 10:
        s = math.sin((time.time() - t0) * 2.2)
        l = SPEED * (1 + 0.7 * s)
        r = SPEED * (1 - 0.7 * s)
        robot.value = (max(0.05, l), max(0.05, r))
        green.value = 1 if s > 0 else 0
        red.value = 1 if s <= 0 else 0
        time.sleep(0.05)
    robot.stop(); leds(False, False)

def spiral():
    print("[节目5] 螺旋画圈: 从小到大")
    for lr in (0.10, 0.16, 0.22, 0.28):
        robot.value = (SPEED + 0.1, lr)
        time.sleep(1.6)
    robot.stop()

def finale():
    print("[节目6] 谢幕: 旋转 + 灯光 + 礼成")
    robot.left(0.45); led_flash(6, 0.13); time.sleep(0.5)
    robot.stop()
    servo.set_servo_angle(2, 60); time.sleep(0.6)
    beep(3, 0.15, 0.15)
    servo.set_servo_angle(2, 90)
    led_flash(6, 0.1)
    print("=== 表演结束, 谢谢观看! ===")

def main():
    print(">>> 小车总动员 现在开始 <<<")
    try:
        opening()
        dance()
        welcome()
        roam(25)
        snake()
        spiral()
        finale()
    except KeyboardInterrupt:
        print("\n!! 手动急停")
    finally:
        robot.stop()
        leds(False, False)
        bz.stop()
        servo.set_servo_angle(0, 90); servo.set_servo_angle(1, 90); servo.set_servo_angle(2, 90)
        print("全部设备已复位")

if __name__ == "__main__":
    main()


