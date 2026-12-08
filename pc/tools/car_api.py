"""
car_api.py - 小车 HTTP API 客户端封装
用法:
    from car_api import Car
    car = Car()
    car.forward()
    car.wheel("left", "forward", t=2.0)   # 单轮控制
    car.move("forward", 2)                # 定时移动(自动续命)
    print(car.status())
"""
import json
import time
import urllib.request


class Car:
    def __init__(self, host="192.168.1.111", port=5001, timeout=2):
        self.base = "http://%s:%d" % (host, port)
        self.timeout = timeout

    def _post(self, path):
        req = urllib.request.Request(self.base + path, method="POST")
        try:
            return json.loads(urllib.request.urlopen(req, timeout=self.timeout).read())
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def _get(self, path):
        try:
            return json.loads(urllib.request.urlopen(self.base + path, timeout=self.timeout).read())
        except Exception as e:
            return {"ok": False, "error": str(e)}

    # 动作
    def forward(self):  return self._post("/api/forward")
    def backward(self): return self._post("/api/backward")
    def left(self):     return self._post("/api/left")
    def right(self):    return self._post("/api/right")
    def stop(self):     return self._post("/api/stop")
    def spin(self):     return self._post("/api/spin")
    def beep(self):     return self._post("/api/beep")
    def led(self):      return self._post("/api/led")

    def speed(self, v):
        return self._post("/api/speed?v=%.2f" % max(0.15, min(1.0, v)))

    def wheel(self, side, direction="forward", v=None, t=1.0):
        """单轮控制: side=left|right, direction=forward|backward|stop, t=自动停止秒数"""
        q = "/api/wheel?side=%s&dir=%s&t=%.1f" % (side, direction, t)
        if v:
            q += "&v=%.2f" % v
        return self._post(q)

    def move(self, direction, seconds, speed=None):
        if speed:
            self.speed(speed)
        t0 = time.time()
        while time.time() - t0 < seconds:
            getattr(self, direction)()
            time.sleep(0.3)
        self.stop()

    # 智能任务
    def auto(self):      return self._post("/api/auto")
    def scan(self):      return self._post("/api/scan")
    def map_start(self): return self._post("/api/map")
    def arc(self):       return self._post("/api/arc")
    def square(self):    return self._post("/api/square")

    # 状态
    def status(self):
        return self._get("/api/status")

    def front_distance(self):
        return self.status().get("front")


if __name__ == "__main__":
    car = Car()
    st = car.status()
    print("mode:", st.get("mode"), "front:", st.get("front"))
