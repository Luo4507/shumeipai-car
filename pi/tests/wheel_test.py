"""
wheel_test.py - 单轮控制演示 (树莓派上直接运行)
左轮正反转 -> 右轮正反转 -> 差速画弧
"""
from gpiozero import Motor
from time import sleep

left = Motor(forward=22, backward=27, enable=18)
right = Motor(forward=25, backward=24, enable=23)
V = 0.3

try:
    print("1. 左轮 正转 2s")
    left.forward(V); sleep(2); left.stop(); sleep(0.5)

    print("2. 左轮 反转 2s")
    left.backward(V); sleep(2); left.stop(); sleep(0.5)

    print("3. 右轮 正转 2s")
    right.forward(V); sleep(2); right.stop(); sleep(0.5)

    print("4. 右轮 反转 2s")
    right.backward(V); sleep(2); right.stop(); sleep(0.5)

    print("5. 差速: 左快右慢 -> 向右画弧 3s")
    left.forward(0.35); right.forward(0.15); sleep(3)
    left.stop(); right.stop()
    print("完成!")
except KeyboardInterrupt:
    left.stop(); right.stop()
    print("手动停止")
