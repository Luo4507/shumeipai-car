"""
slow_drive.py - 小车慢速行驶程序
通过 gpiozero 控制双电机，低 PWM 占空比实现慢速运行
按 Ctrl+C 可随时急停
"""
from gpiozero import Robot, Motor
from time import sleep

# 电机引脚定义（与 makerobo 教程一致）
# 左电机: 方向 22/27, 使能(调速) 18
# 右电机: 方向 25/24, 使能(调速) 23
robot = Robot(
    left=Motor(forward=22, backward=27, enable=18),
    right=Motor(forward=25, backward=24, enable=23),
)

SLOW = 0.3   # 慢速：30% 占空比（0.0 ~ 1.0）

def main():
    print("小车启动，慢速模式 (speed={:.0f}%)".format(SLOW * 100))
    try:
        print("→ 慢速前进 3 秒")
        robot.forward(SLOW)
        sleep(3)

        print("■ 停止 1 秒")
        robot.stop()
        sleep(1)

        print("← 慢速后退 2 秒")
        robot.backward(SLOW)
        sleep(2)

        print("■ 停止 1 秒")
        robot.stop()
        sleep(1)

        print("↰ 慢速左转 1 秒")
        robot.left(SLOW)
        sleep(1)

        print("↱ 慢速右转 1 秒")
        robot.right(SLOW)
        sleep(1)

        print("■ 完成，小车停止")
    except KeyboardInterrupt:
        print("\n!! 手动急停")
    finally:
        robot.stop()
        print("电机已关闭")

if __name__ == "__main__":
    main()
