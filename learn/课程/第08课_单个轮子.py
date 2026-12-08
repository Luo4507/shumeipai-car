# 第08课: 单个轮子 🛞
# =====================
# 目标: 学会单独控制左轮/右轮 —— 差速的秘密!
#
# 小车转弯的原理: 两个轮子速度不一样!
#   左轮快 = 向右弯     左轮慢 = 向左弯

from car import Car
import time

car = Car()

print("1. 只转左轮2秒 (车会向右蹭)")
car.wheel("left", "forward", 2)
time.sleep(2.5)

print("2. 只转右轮2秒 (车会向左蹭)")
car.wheel("right", "forward", 2)
time.sleep(2.5)

print("3. 左轮转=原地向右转")
car.wheel("left", "forward", 1)
time.sleep(1.2)

# ===== 小任务 =====
# 任务1: 怎样让车"原地向左转"? (提示: 只转右轮)
# 任务2: 用单轮让车画一个很小的圆
