"""
square_drive.py - 小车走正方形
4 条边慢速前进，每个角原地左转约 90 度
参数可调：SIDE_TIME(边长时长) / TURN_TIME(转弯时长)
"""
from gpiozero import Robot, Motor
from time import sleep

robot = Robot(
    left=Motor(forward=22, backward=27, enable=18),
    right=Motor(forward=25, backward=24, enable=23),
)

SPEED = 0.3        # 行驶速度 30%
TURN_SPEED = 0.3   # 转弯速度
SIDE_TIME = 2.0    # 每条边前进 2 秒
TURN_TIME = 0.75   # 原地左转时长（约90度，可微调）

def main():
    print(f"走正方形: 速度={SPEED}, 边长={SIDE_TIME}s, 转弯={TURN_TIME}s")
    try:
        for i in range(1, 5):
            print(f"第 {i} 条边: 前进 {SIDE_TIME}s")
            robot.forward(SPEED)
            sleep(SIDE_TIME)
            robot.stop()
            sleep(0.3)

            print(f"第 {i} 个角: 左转 {TURN_TIME}s")
            robot.left(TURN_SPEED)
            sleep(TURN_TIME)
            robot.stop()
            sleep(0.3)
        print("正方形完成，回到起点附近")
    except KeyboardInterrupt:
        print("\n!! 手动急停")
    finally:
        robot.stop()
        print("电机已关闭")

if __name__ == "__main__":
    main()
