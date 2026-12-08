# 第07课: 用循环走迷宫 🌀
# =====================
# 目标: 综合使用 移动+测距, 写一个"碰墙就转弯"的程序
#        这就是最原始的机器人大脑!

from car import Car
import time

car = Car()
car.slow()

print("简易避障开始! (这是你自己写的自动驾驶哦)")

for i in range(30):              # 循环30次
    d = car.distance()           # 1. 看一看
    print("距离:", d)

    if d > 40:                   # 2. 想一想: 前面很空?
        car.go()                 #    那就前进
        time.sleep(0.5)
    else:                        #    前面有东西!
        car.stop()
        car.beep()               #    嘀! 提示一下
        car.back_for(0.5)        #    退一点
        car.right_for(0.6)       #    转个弯
        car.stop()

car.stop()
print("结束! 你写出了自己的避障算法!")

# ===== 小任务 =====
# 任务1: 把 right_for 改成 left_for, 行为有什么不同?
# 任务2: 加上灯光: 距离<40时开灯, >40时关灯
