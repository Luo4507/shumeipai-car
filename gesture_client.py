"""
gesture_client.py - 手势控制小车 (挥动式 / OpenCV 运动追踪版)
电脑摄像头追踪挥动的手 -> HTTP 指令 -> 树莓派小车

手势:
  向左挥   -> 左转 0.6 秒
  向右挥   -> 右转 0.6 秒
  向上挥   -> 前进 1.5 秒
  向下挥   -> 后退 1 秒
  手停下/离开画面 -> 小车自动停止 (天然急停)
  按 Q 退出 (并停车)
"""
import time, collections, threading
import urllib.request

import cv2
import numpy as np

PI = "http://192.168.1.111:5001"
SPEED = 0.18          # 手势模式限速 18%
SWIPE_THRESH = 60     # 像素位移阈值(640宽画面)
WINDOW = 0.4          # 挥动判定时间窗(秒)
COOLDOWN = 0.9        # 两次挥动最小间隔
MIN_AREA = 2500       # 运动块最小面积(像素)
ACTIONS = {
    "left": ("left", 0.6), "right": ("right", 0.6),
    "up": ("forward", 1.5), "down": ("backward", 1.0),
}
GESTURE_CN = {"left": "左转", "right": "右转", "up": "前进", "down": "后退"}
LOST_STOP = 0.7       # 无运动多久后停车

def post(path):
    try:
        urllib.request.urlopen(urllib.request.Request(PI + path, method="POST"), timeout=2)
        return True
    except Exception:
        return False

class Car:
    def __init__(self):
        self.action = None
        self.until = 0.0
        self.last_sent = 0.0
        self.stopped = True

    def trigger(self, gesture):
        cmd, dur = ACTIONS[gesture]
        self.action = cmd
        self.until = time.time() + dur

    def estop(self):
        self.action = None
        self.until = 0
        post("/api/stop")
        self.stopped = True

    def tick(self):
        now = time.time()
        if self.action and now < self.until:
            if now - self.last_sent > 0.35:
                post("/api/" + self.action)
                self.last_sent = now
            self.stopped = False
        elif not self.stopped:
            post("/api/stop")
            self.stopped = True
            self.action = None

def main():
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print("!! 无法打开摄像头"); return
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    bg = cv2.createBackgroundSubtractorMOG2(history=300, varThreshold=40, detectShadows=False)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    post("/api/speed?v=%s" % SPEED)
    print("手势控制已启动(运动追踪版): 挥动控制方向, 手停=车停, Q 退出 (限速 %d%%)" % int(SPEED * 100))
    print("提示: 开始时请保持画面静止 2 秒让背景建模")

    car = Car()
    trail = collections.deque()   # (t, cx, cy)
    last_swipe = 0.0
    last_motion = 0.0
    msg = "warming up..."
    t_prev = time.time()

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)
        hgt, wid = frame.shape[:2]
        now = time.time()

        blur = cv2.GaussianBlur(frame, (9, 9), 0)
        mask = bg.apply(blur)
        mask[:60, :] = 0                      # 忽略顶部(避免灯光变化)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=2)
        mask = cv2.dilate(mask, kernel, iterations=2)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        hand = None
        if contours:
            c = max(contours, key=cv2.contourArea)
            if cv2.contourArea(c) > MIN_AREA:
                x, y, w, h = cv2.boundingRect(c)
                hand = (x + w // 2, y + h // 2, x, y, w, h)

        if hand:
            cx, cy, bx, by, bw, bh = hand
            last_motion = now
            trail.append((now, cx, cy))
            while trail and now - trail[0][0] > WINDOW:
                trail.popleft()
            cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), (0, 200, 100), 2)
            cv2.circle(frame, (cx, cy), 7, (0, 255, 255), -1)

            if len(trail) >= 4 and now - last_swipe > COOLDOWN:
                _, x0, y0 = trail[0]
                dx, dy = cx - x0, cy - y0
                swipe = None
                if abs(dx) > SWIPE_THRESH and abs(dx) > 1.6 * abs(dy):
                    swipe = "right" if dx > 0 else "left"
                elif abs(dy) > SWIPE_THRESH and abs(dy) > 1.6 * abs(dx):
                    swipe = "down" if dy > 0 else "up"
                if swipe:
                    car.trigger(swipe)
                    last_swipe = now
                    trail.clear()
                    msg = "SWIPE %s -> %s" % (swipe.upper(), GESTURE_CN[swipe])
        else:
            trail.clear()
            if now - last_motion > LOST_STOP and not car.stopped:
                car.estop()
                msg = "no motion -> STOP"

        car.tick()

        pts = [(int(x), int(y)) for _, x, y in trail]
        for i in range(1, len(pts)):
            cv2.line(frame, pts[i - 1], pts[i], (255, 150, 0), 2)

        cv2.putText(frame, msg, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
        state_txt = "ACTION: " + (car.action if (car.action and now < car.until) else "STOP")
        cv2.putText(frame, state_txt, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        fps = 1.0 / max(1e-3, now - t_prev); t_prev = now
        cv2.putText(frame, "FPS %.0f  speed %d%%  [Q] quit" % (fps, SPEED * 100),
                    (10, hgt - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1)

        cv2.imshow("Gesture Car Control", frame)
        if cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q")):
            break

    car.estop()
    cap.release()
    cv2.destroyAllWindows()
    print("已退出, 小车已停止")

if __name__ == "__main__":
    main()

