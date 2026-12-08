"""
car.py - 小车魔法棒 (儿童版API)
================================
只要学会这几个单词, 就能指挥小车!

    go()      前进        back()    后退
    left()    左转        right()   右转
    stop()    停止        beep()    鸣笛
    light()   开/关灯     spin()    转个圈
    fast(50)  速度50%     distance() 量距离

用法:
    from car import Car
    car = Car()
    car.go()
"""
import json
import time
import urllib.request

# 小车的地址 (如果小车IP变了, 改这里)
CAR_IP = "192.168.1.111"


class Car:
    def __init__(self, ip=CAR_IP):
        self.base = "http://" + ip + ":5001"

    def _post(self, path):
        try:
            req = urllib.request.Request(self.base + path, method="POST")
            return json.loads(urllib.request.urlopen(req, timeout=3).read())
        except Exception:
            print("!! 连不上小车, 检查: 1.小车开机了吗 2.电脑和小车连同一个WiFi吗")
            return {}

    def _get(self, path):
        try:
            return json.loads(urllib.request.urlopen(self.base + path, timeout=3).read())
        except Exception:
            print("!! 连不上小车")
            return {}

    # ===== 移动 =====
    def go(self):
        """前进 (会一直保持, 记得调用 stop() 或 go_for())"""
        self._post("/api/forward")

    def back(self):
        """后退"""
        self._post("/api/backward")

    def left(self):
        """原地左转"""
        self._post("/api/left")

    def right(self):
        """原地右转"""
        self._post("/api/right")

    def stop(self):
        """停止! """
        self._post("/api/stop")

    # ===== 定时移动 (推荐, 会自动停) =====
    def go_for(self, seconds):
        """前进指定秒数, 然后自动停"""
        self._run_for("go", seconds)

    def back_for(self, seconds):
        """后退指定秒数, 然后自动停"""
        self._run_for("back", seconds)

    def left_for(self, seconds):
        """左转指定秒数"""
        self._run_for("left", seconds)

    def right_for(self, seconds):
        """右转指定秒数"""
        self._run_for("right", seconds)

    def _run_for(self, action, seconds):
        t0 = time.time()
        while time.time() - t0 < seconds:
            getattr(self, action)()
            time.sleep(0.3)
        self.stop()

    # ===== 速度 =====
    def fast(self, percent):
        """设置速度: 15(最慢) ~ 100(最快)"""
        percent = max(15, min(100, int(percent)))
        self._post("/api/speed?v=%.2f" % (percent / 100))

    def slow(self):
        """最慢速度 (初学推荐!)"""
        self.fast(20)

    # ===== 声音和灯 =====
    def beep(self, times=1):
        """鸣笛 times 声"""
        for i in range(times):
            self._post("/api/beep")
            time.sleep(0.3)

    def light(self):
        """灯 开/关 (按一下就切换)"""
        self._post("/api/led")

    # ===== 表演 =====
    def spin(self):
        """原地转一圈"""
        self._post("/api/spin")
        time.sleep(2)

    def circle(self):
        """沿着圆形路线跑一圈 (约9秒)"""
        self._post("/api/arc")

    def square(self):
        """沿着正方形路线跑 (4条边)"""
        self._post("/api/square")

    # ===== 传感器 =====
    def distance(self):
        """量一量: 车头前面多远有东西 (单位: 厘米)"""
        r = self._get("/api/distance")
        return r.get("distance", -1)

    def scan(self):
        """雷达扫描: 返回7个方向的距离 [[角度,距离],...]"""
        r = self._post("/api/scan")
        return r.get("points", [])

    # ===== 智能模式 =====
    def auto_on(self):
        """开启自动驾驶 (小车自己躲障碍)"""
        st = self._get("/api/status")
        if st.get("mode") != "auto":
            self._post("/api/auto")

    def auto_off(self):
        """关闭自动驾驶"""
        st = self._get("/api/status")
        if st.get("mode") == "auto":
            self._post("/api/auto")
        self.stop()

    # ===== 单轮控制 (进阶) =====
    def wheel(self, side, direction="forward", seconds=1):
        """只转一个轮子: side="left"或"right" """
        self._post("/api/wheel?side=%s&dir=%s&t=%.1f" % (side, direction, seconds))


if __name__ == "__main__":
    # 试试魔法棒!
    car = Car()
    print("小车连上了吗? 鸣笛一声试试!")
    car.beep()
