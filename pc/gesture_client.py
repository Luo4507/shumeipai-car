"""
gesture_client.py - 手势控制小车 v3 (重构版)
架构: 运动检测 -> 多候选块 -> 骨骼验证(SKEL) -> 质心兜底(BLOB)
手势: 快挥四方向 | 画圆/画方 | 握拳STOP | 手丢1.2s安全停
--test: 只识别不发指令
"""
import time, collections, threading, sys, os, math
import urllib.request

import cv2
import numpy as np

DRY_RUN = "--test" in sys.argv

PI = "http://192.168.1.111:5001"
SPEED = 0.18
SWIPE_THRESH = 70
SWIPE_PEAK = 380
WINDOW = 0.4
COOLDOWN = 1.3
MIN_AREA = 500
MAX_AREA = 150000
ACTIONS = {"left": ("left", 0.6), "right": ("right", 0.6),
           "up": ("forward", 1.5), "down": ("backward", 1.0)}
LOST_STOP = 1.2

def post(path):
    if DRY_RUN:
        print("[%s] (test) %s" % (time.strftime("%H:%M:%S"), path), flush=True)
        return True
    try:
        urllib.request.urlopen(urllib.request.Request(PI + path, method="POST"), timeout=2)
        return True
    except Exception:
        return False

def is_fist(pts):
    wx, wy = pts[0]
    curled = 0
    for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
        dt = math.hypot(pts[tip][0] - wx, pts[tip][1] - wy)
        dp = math.hypot(pts[pip][0] - wx, pts[pip][1] - wy)
        if dt < dp * 1.1:
            curled += 1
    return curled >= 4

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

class HandSkeleton:
    BONES = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),(5,9),(9,10),(10,11),(11,12),
             (9,13),(13,14),(14,15),(15,16),(13,17),(17,18),(18,19),(19,20),(0,17)]
    FINGER_TIPS = (4, 8, 12, 16, 20)

    def __init__(self, model_path):
        self.net = cv2.dnn.readNetFromONNX(model_path)
        self.out_names = self.net.getUnconnectedOutLayersNames()
        self.last_presence = 0.0

    def infer(self, frame, box, margin=1.9):
        H, W = frame.shape[:2]
        x, y, w, h = [int(v) for v in box]
        cx, cy = x + w / 2, y + h / 2
        side = max(w, h) * margin
        x0 = int(max(0, cx - side / 2)); y0 = int(max(0, cy - side / 2))
        x1 = int(min(W, cx + side / 2)); y1 = int(min(H, cy + side / 2))
        if x1 - x0 < 40 or y1 - y0 < 40:
            return None
        crop = frame[y0:y1, x0:x1]
        inp = cv2.resize(crop, (224, 224))
        blob = cv2.dnn.blobFromImage(inp, 1.0 / 255.0, (224, 224), swapRB=True)
        self.net.setInput(blob)
        outs = self.net.forward(self.out_names)
        lm = outs[0].flatten()
        presence = float(outs[2].flatten()[0])
        self.last_presence = presence
        if presence < 0.4:
            return None
        cw, ch = x1 - x0, y1 - y0
        pts = [(int(x0 + lm[i * 3] * cw), int(y0 + lm[i * 3 + 1] * ch)) for i in range(21)]
        return pts, presence

class ShapeDetector:
    def __init__(self):
        self.pts = collections.deque()
        self.cooldown_until = 0.0

    def feed(self, t, x, y):
        self.pts.append((t, x, y))
        while self.pts and t - self.pts[0][0] > 3.0:
            self.pts.popleft()

    def clear(self):
        self.pts.clear()

    @staticmethod
    def _resample(xy, n=64):
        seg = [math.hypot(xy[i+1][0]-xy[i][0], xy[i+1][1]-xy[i][1]) for i in range(len(xy)-1)]
        total = sum(seg)
        if total <= 0:
            return None
        step = total / n
        out = [xy[0]]
        acc = 0.0
        i = 0
        while len(out) < n and i < len(seg):
            if acc + seg[i] >= step * len(out):
                remain = step * len(out) - acc
                r = remain / seg[i] if seg[i] > 0 else 0
                out.append((xy[i][0] + (xy[i+1][0]-xy[i][0]) * r,
                            xy[i][1] + (xy[i+1][1]-xy[i][1]) * r))
            else:
                acc += seg[i]
                i += 1
        return out if len(out) >= n else None

    @staticmethod
    def _count_corners(rs, k=3, lo_deg=50, hi_deg=140):
        n = len(rs)
        angs = []
        for i in range(n):
            p0 = rs[(i - k) % n]; p1 = rs[i]; p2 = rs[(i + k) % n]
            a1 = math.atan2(p1[1]-p0[1], p1[0]-p0[0])
            a2 = math.atan2(p2[1]-p1[1], p2[0]-p1[0])
            d = abs(a2 - a1)
            if d > math.pi:
                d = 2 * math.pi - d
            angs.append(d)
        corners = []
        for i in range(n):
            a = angs[i]
            if not (math.radians(lo_deg) <= a <= math.radians(hi_deg)):
                continue
            if a >= angs[(i-1) % n] and a >= angs[(i+1) % n]:
                if all(min(abs(i-c), n-abs(i-c)) > n // 10 for c in corners):
                    corners.append(i)
        return len(corners)

    @staticmethod
    def _net_rotation(rs):
        n = len(rs)
        total = 0.0
        for i in range(n):
            p0 = rs[(i - 1) % n]; p1 = rs[i]; p2 = rs[(i + 1) % n]
            a1 = math.atan2(p1[1]-p0[1], p1[0]-p0[0])
            a2 = math.atan2(p2[1]-p1[1], p2[0]-p1[0])
            d = a2 - a1
            while d > math.pi: d -= 2 * math.pi
            while d < -math.pi: d += 2 * math.pi
            total += d
        return abs(total)

    def detect(self, now):
        if now < self.cooldown_until or len(self.pts) < 20:
            return None
        pts = list(self.pts)
        if pts[-1][0] - pts[0][0] < 0.8:
            return None
        xy = [(p[1], p[2]) for p in pts]
        total = sum(math.hypot(xy[i+1][0]-xy[i][0], xy[i+1][1]-xy[i][1]) for i in range(len(xy)-1))
        if total < 350:
            return None
        cx = sum(p[0] for p in xy) / len(xy)
        cy = sum(p[1] for p in xy) / len(xy)
        r_mean = sum(math.hypot(p[0]-cx, p[1]-cy) for p in xy) / len(xy)
        if r_mean < 40:
            return None
        if math.hypot(xy[0][0]-xy[-1][0], xy[0][1]-xy[-1][1]) > 0.9 * r_mean:
            return None
        xs = [p[0] for p in xy]; ys = [p[1] for p in xy]
        bw = max(xs) - min(xs); bh = max(ys) - min(ys)
        if bw < 80 or bh < 80:
            return None
        if not (0.4 <= bw / bh <= 2.5):
            return None
        rs = self._resample(xy)
        if rs is None:
            return None
        net_rot = self._net_rotation(rs)
        if not (math.radians(250) <= net_rot <= math.radians(470)):
            return None
        corners = self._count_corners(rs)
        self.cooldown_until = now + 2.5
        self.clear()
        if 3 <= corners <= 5:
            return "square"
        if corners <= 1:
            return "circle"
        return None

def main():
    skeleton = HandSkeleton(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "models", "hand_landmarks_detector_full.onnx"))
    print("hand skeleton model loaded")

    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print("!! cannot open camera"); return
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    bg = cv2.createBackgroundSubtractorMOG2(history=300, varThreshold=40, detectShadows=False)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    post("/api/speed?v=%s" % SPEED)
    print("gesture v3 started. speed %d%%" % int(SPEED * 100))

    car = Car()
    shape = ShapeDetector()
    trail = collections.deque()
    last_swipe = 0.0
    last_motion = 0.0
    last_tracked = 0.0
    last_box = None
    last_box_ts = 0.0
    last_hand_pos = None
    fist_since = 0.0
    msg = "move your hand..."
    mode = "NONE"
    t_prev = time.time()

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)
        hgt, wid = frame.shape[:2]
        now = time.time()

        # ---- 运动检测(无肤色过滤) ----
        blur = cv2.GaussianBlur(frame, (9, 9), 0)
        mask = bg.apply(blur)
        mask[:60, :] = 0
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=2)
        mask = cv2.dilate(mask, kernel, iterations=2)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        candidates = []   # [(area, (x,y,w,h))]
        if contours:
            areas = [(cv2.contourArea(c), c) for c in contours]
            areas.sort(key=lambda t: t[0], reverse=True)
            for a, c in areas[:4]:
                if MIN_AREA < a < MAX_AREA:
                    candidates.append((a, cv2.boundingRect(c)))

        # ---- 骨骼验证: 先试上帧位置, 再逐个候选 ----
        skel = None
        if last_box is not None and now - last_box_ts < 1.2:
            skel = skeleton.infer(frame, last_box)
        if skel is None:
            for a, reg in candidates:
                skel = skeleton.infer(frame, reg)
                if skel is not None:
                    break

        tracked = False
        cx = cy = None
        if skel is not None:
            # === SKEL 模式: 关节点追踪 ===
            tracked = True
            mode = "SKEL"
            pts21, conf = skel
            cx, cy = pts21[9]
            xs21 = [p[0] for p in pts21]; ys21 = [p[1] for p in pts21]
            bx0, by0 = max(0, min(xs21) - 20), max(0, min(ys21) - 20)
            bw0, bh0 = max(xs21) - min(xs21) + 40, max(ys21) - min(ys21) + 40
            last_box = (bx0, by0, bw0, bh0)
            last_box_ts = now
            for a, b in HandSkeleton.BONES:
                cv2.line(frame, pts21[a], pts21[b], (255, 220, 0), 2)
            for j, (px, py) in enumerate(pts21):
                r = 5 if j in HandSkeleton.FINGER_TIPS else 3
                cv2.circle(frame, (px, py), r, (0, 80, 255), -1)
            cv2.putText(frame, "hand %.2f" % conf, (bx0, max(20, by0 - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 220, 0), 1)
        elif candidates:
            # === BLOB 兜底: 质心追踪(选离上次手位置最近的块) ===
            tracked = True
            mode = "BLOB"
            if last_hand_pos is not None:
                def dist_to_last(item):
                    x, y, w, h = item[1]
                    return math.hypot(x + w/2 - last_hand_pos[0], y + h/2 - last_hand_pos[1])
                best = min(candidates, key=dist_to_last)
            else:
                best = candidates[0]
            a, (x, y, w, h) = best
            cx, cy = x + w // 2, y + h // 2
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 200, 100), 2)
            cv2.circle(frame, (cx, cy), 7, (0, 255, 255), -1)
            last_box = None   # 无骨骼时不用旧框
        else:
            mode = "NONE"

        # ---- 追踪点处理 ----
        if tracked:
            last_motion = now
            last_tracked = now
            last_hand_pos = (cx, cy)
            cv2.circle(frame, (cx, cy), 6, (0, 255, 255), 2)

            # 握拳急停(仅SKEL模式可判定)
            fist = False
            if skel is not None:
                fist = is_fist(pts21)
            if fist:
                if fist_since == 0.0:
                    fist_since = now
                elif now - fist_since > 0.2:
                    car.estop()
                    msg = "FIST -> STOP"
                    trail.clear()
                    shape.clear()
                cv2.putText(frame, "FIST!", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            else:
                fist_since = 0.0
                trail.append((now, cx, cy))
                shape.feed(now, cx, cy)
                while trail and now - trail[0][0] > WINDOW:
                    trail.popleft()

                # 挥动检测
                if len(trail) >= 4 and now - last_swipe > COOLDOWN:
                    _, x0, y0 = trail[0]
                    dx, dy = cx - x0, cy - y0
                    peak = 0.0
                    tl = list(trail)
                    for i in range(1, len(tl)):
                        dt = tl[i][0] - tl[i-1][0]
                        if dt > 0.001:
                            v = math.hypot(tl[i][1]-tl[i-1][1], tl[i][2]-tl[i-1][2]) / dt
                            peak = max(peak, v)
                    swipe = None
                    if peak > SWIPE_PEAK:
                        if abs(dx) > SWIPE_THRESH and abs(dx) > 1.6 * abs(dy):
                            swipe = "right" if dx > 0 else "left"
                        elif abs(dy) > 60 and abs(dy) > 1.6 * abs(dx):
                            swipe = "down" if dy > 0 else "up"
                    if swipe:
                        car.trigger(swipe)
                        last_swipe = now
                        trail.clear()
                        shape.clear()
                        msg = "SWIPE %s -> %s" % (swipe.upper(), ACTIONS[swipe][0])
        elif now - last_tracked > 0.5:
            trail.clear()

        # ---- 形状检测 ----
        shp = shape.detect(now)
        if shp == "circle":
            car.estop()
            post("/api/arc")
            msg = "CIRCLE -> drive circle!"
            trail.clear()
        elif shp == "square":
            car.estop()
            post("/api/square")
            msg = "SQUARE -> drive square!"
            trail.clear()

        # ---- 手丢失安全停车 ----
        if not tracked and now - last_motion > LOST_STOP:
            last_box = None
            last_hand_pos = None
            if not car.stopped:
                car.estop()
                msg = "hand lost -> STOP"

        car.tick()

        # ---- 可视化 ----
        pts = [(int(x), int(y)) for _, x, y in trail]
        for i in range(1, len(pts)):
            th = max(2, int(6 * i / len(pts)))
            cv2.line(frame, pts[i - 1], pts[i], (255, 150, 0), th)
        if len(pts) >= 2:
            cv2.arrowedLine(frame, pts[-2], pts[-1], (0, 0, 255), 3, tipLength=0.4)
        mini = cv2.resize(mask, (160, 120))
        mini = cv2.cvtColor(mini, cv2.COLOR_GRAY2BGR)
        frame[10:130, wid-170:wid-10] = mini
        cv2.rectangle(frame, (wid-170, 10), (wid-10, 130), (80, 80, 80), 1)

        cv2.putText(frame, msg, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 255), 2)
        state_txt = "ACTION: " + (car.action if (car.action and now < car.until) else "STOP")
        cv2.putText(frame, state_txt, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        mode_color = {"SKEL": (0, 255, 0), "BLOB": (0, 165, 255), "NONE": (100, 100, 100)}[mode]
        cv2.putText(frame, "mode: " + mode, (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, mode_color, 2)
        fps = 1.0 / max(1e-3, now - t_prev); t_prev = now
        cv2.putText(frame, "FPS %.0f  speed %d%%  [Q] quit" % (fps, SPEED * 100),
                    (10, hgt - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1)

        if DRY_RUN and now - getattr(main, "_dbg_ts", 0) > 1.0:
            main._dbg_ts = now
            areas_str = ",".join(str(int(a)) for a, _ in candidates) or "-"
            print("[%s] mode=%s cand=[%s] pres=%.2f" % (
                time.strftime("%H:%M:%S"), mode, areas_str, skeleton.last_presence), flush=True)

        cv2.imshow("Gesture TEST (no car)" if DRY_RUN else "Gesture Car Control", frame)
        if cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q")):
            break

    car.estop()
    cap.release()
    cv2.destroyAllWindows()
    print("exit, car stopped")

if __name__ == "__main__":
    main()



