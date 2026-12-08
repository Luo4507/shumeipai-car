# 第04课: 会量距离的小车 📏
# =====================
# 目标: 学会用超声波"眼睛" —— distance()
#
# 小车头上有个超声波传感器, 像蝙蝠一样发出声波测距离

from car import Car
import time

car = Car()

# 量一下前面有多远
d = car.distance()
print("前方", d, "厘米有东西")

# ===== 学以致用: 做个"倒车雷达" =====
# 越靠近障碍物, 鸣笛越急!
print("倒车雷达开始! 用手挡在车头前面试试")
for i in range(20):
    d = car.distance()
    print("距离:", d, "cm")
    if d < 20:
        car.beep()            # 很近了! 滴滴
        time.sleep(0.1)
    elif d < 40:
        car.beep()
        time.sleep(0.5)
    time.sleep(0.3)

# ===== 小任务 =====
# 任务1: 修改数字, 让"报警距离"变成 30 厘米
# 任务2: 距离小于10cm时让灯亮起来 (car.light())
