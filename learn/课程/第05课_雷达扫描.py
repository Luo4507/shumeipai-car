# 第05课: 雷达扫描 📡
# =====================
# 目标: 让云台转一圈扫描, 看看周围哪里有空位

from car import Car

car = Car()

print("扫描中... (云台的'头'会左右转)")
points = car.scan()      # 返回7个方向的距离

print()
print("方向(角度)  距离")
for p in points:
    angle = p[0]         # 45=右边, 90=正前, 135=左边
    dist = p[1]
    bar = "*" * int(dist / 10)   # 画个小条形图
    print(angle, "度:", dist, "cm ", bar)

# 找最空旷的方向
best = max(points, key=lambda p: p[1])
print()
print("最空旷的方向是", best[0], "度!")

# ===== 小任务 =====
# 任务1: 把小车放桌子中间扫描, 看哪个方向最空
# 任务2: 找出最近的障碍物在哪个方向 (提示: 用 min)
