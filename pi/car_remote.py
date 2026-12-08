"""
car_remote.py v3 - 小车网页遥控器 (行驶中连续扫描版)
- 自动模式下云台持续 45<->135 往返扫描, 边开边更新雷达
- 遇障直接用最新扫描数据决策, 不再停车扫描
"""
import sys, time, threading, math
sys.path.insert(0, "/home/pi/makerobo_code")

import lgpio
from flask import Flask, request, jsonify, render_template_string
from gpiozero import Robot, Motor, LED, Buzzer
from LOBOROBOT import LOBOROBOT

# ---------- 硬件 ----------
robot = Robot(left=Motor(forward=22, backward=27, enable=18),
              right=Motor(forward=25, backward=24, enable=23))
red = LED(6)
green = LED(5)
bz = Buzzer(17)
servo = LOBOROBOT()          # PCA9685 ch0 = 超声波云台

h = lgpio.gpiochip_open(0)
TRIG, ECHO = 20, 21
lgpio.gpio_claim_output(h, TRIG)
lgpio.gpio_claim_input(h, ECHO)

def measure_cm():
    lgpio.gpio_write(h, TRIG, 0); time.sleep(0.015)
    lgpio.gpio_write(h, TRIG, 1); time.sleep(0.00001)
    lgpio.gpio_write(h, TRIG, 0)
    t0 = time.time()
    while lgpio.gpio_read(h, ECHO) == 0 and time.time() - t0 < 0.06: pass
    t1 = time.time()
    while lgpio.gpio_read(h, ECHO) == 1 and time.time() - t1 < 0.12: pass
    d = (time.time() - t1) * 34300 / 2
    return round(d, 1) if d < 250 else 250

SCAN_ANGLES = list(range(45, 136, 15))   # 45..135 共7个方向

def sweep_scan(settle=0.35):
    """手动模式专用: 停车精细扫描"""
    pts = []
    for a in SCAN_ANGLES:
        servo.set_servo_angle(0, a)
        time.sleep(settle)
        pts.append([a, measure_cm()])
    servo.set_servo_angle(0, 90)
    time.sleep(0.3)
    return pts

# ---------- 状态 ----------
app = Flask(__name__)
lock = threading.Lock()
state = {
    "speed": 0.3,
    "last_cmd": 0.0,
    "moving": False,
    "mode": "manual",
    "front": None,
    "scan": [],          # [[角度, 距离], ...] 实时
    "scan_map": {},      # 角度 -> (距离, 时间戳)
    "auto_msg": "",
    "map_points": [],    # 房间测绘 [[角度, 距离], ...]
    "map_progress": "",
    "map_done": False,
}

def sector_avg(lo, hi):
    """取 scan_map 中 lo~hi 度且 2 秒内新鲜的读数平均值"""
    now = time.time()
    with lock:
        vals = [d for a, (d, ts) in state["scan_map"].items()
                if lo <= a <= hi and now - ts < 2.0]
    return sum(vals) / len(vals) if vals else None

# ---------- 连续扫描线程 ----------
def scanner():
    angles = SCAN_ANGLES
    idx = 0
    step_dir = 1
    while True:
        with lock:
            is_auto = state["mode"] == "auto"
        if not is_auto:
            time.sleep(0.3)
            continue
        a = angles[idx]
        servo.set_servo_angle(0, a)
        time.sleep(0.12)          # 短暂稳定(运动中扫描, 允许轻微模糊)
        d = measure_cm()
        with lock:
            state["scan_map"][a] = (d, time.time())
            state["scan"] = [[ang, state["scan_map"].get(ang, (0, 0))[0]] for ang in angles]
        idx += step_dir
        if idx >= len(angles):
            idx = len(angles) - 2; step_dir = -1
        elif idx < 0:
            idx = 1; step_dir = 1

# ---------- 自动驾驶 ----------
def autopilot():
    CRUISE = 0.22
    SLOW = 0.14
    BRAKE = 28.0
    while True:
        with lock:
            is_auto = state["mode"] == "auto"
        if not is_auto:
            time.sleep(0.3)
            continue
        front = sector_avg(75, 105)
        with lock:
            state["front"] = round(front, 1) if front else None
        if front is None:
            time.sleep(0.2)       # 等扫描数据
            continue
        if front > 50:
            robot.forward(CRUISE)
        elif front > BRAKE:
            robot.forward(SLOW)
        else:
            # 不停车扫描! 直接用实时数据决策
            la = sector_avg(105, 135) or 0
            ra = sector_avg(45, 75) or 0
            turn_left = la >= ra
            with lock:
                state["auto_msg"] = "左%.0f vs 右%.0f -> %s" % (la, ra, "左转" if turn_left else "右转")
            robot.stop()
            bz.on(); time.sleep(0.08); bz.off()
            robot.backward(SLOW); time.sleep(0.35)
            if turn_left:
                robot.left(CRUISE); time.sleep(0.55)
            else:
                robot.right(CRUISE); time.sleep(0.55)
        time.sleep(0.1)



# ---------- 单轮控制 ----------
wheel_timers = {"left": None, "right": None}

def wheel_run(side, direction, v, dur):
    motor = robot.left_motor if side == "left" else robot.right_motor
    if wheel_timers[side]:
        wheel_timers[side].cancel()
    if direction == "stop":
        motor.stop()
        return
    if direction == "forward":
        motor.forward(v)
    else:
        motor.backward(v)
    # 超时自动停(安全)
    wheel_timers[side] = threading.Timer(dur, motor.stop)
    wheel_timers[side].daemon = True
    wheel_timers[side].start()

# ---------- 轨迹序列(画圆/画方) ----------
seq = {"id": 0}

def run_sequence(steps):
    seq["id"] += 1
    my_id = seq["id"]
    def _run():
        for fn, dur in steps:
            if seq["id"] != my_id:
                return
            fn()
            t0 = time.time()
            while time.time() - t0 < dur:
                if seq["id"] != my_id:
                    robot.stop()
                    return
                time.sleep(0.05)
        robot.stop()
    threading.Thread(target=_run, daemon=True).start()

def seq_circle():
    # 差速圆弧: 左轮快右轮慢, 约9秒一圈
    run_sequence([(lambda: setattr(robot, "value", (0.24, 0.12)), 9.0)])

def seq_square():
    steps = []
    for _ in range(4):
        steps += [(lambda: robot.forward(0.22), 2.0),
                  (robot.stop, 0.2),
                  (lambda: robot.left(0.22), 0.8),
                  (robot.stop, 0.2)]
    run_sequence(steps)


# ---------- 房间测绘 ----------
MAP_ROT_SPEED = 0.22
MAP_ROT_TIME = 0.5    # 转45度所需秒数(可校准)

def api_map_start():
    with lock:
        if state["mode"] == "auto":
            state["mode"] = "manual"
        state["map_points"] = []
        state["map_done"] = False
        state["map_progress"] = "准备中"
    seq["id"] += 1
    my_id = seq["id"]

    def _run():
        robot.stop()
        servo.set_servo_angle(0, 90)
        time.sleep(0.8)
        for step in range(8):
            if seq["id"] != my_id:
                return
            with lock:
                state["map_progress"] = "%d/8" % (step + 1)
            for a in range(45, 136, 15):
                if seq["id"] != my_id:
                    return
                servo.set_servo_angle(0, a)
                time.sleep(0.28)
                d = measure_cm()
                ang = (step * 45 + (a - 90)) % 360
                with lock:
                    state["map_points"].append([round(ang, 1), d])
            robot.left(MAP_ROT_SPEED)
            t0 = time.time()
            while time.time() - t0 < MAP_ROT_TIME:
                if seq["id"] != my_id:
                    robot.stop()
                    return
                time.sleep(0.02)
            robot.stop()
            time.sleep(0.25)
        servo.set_servo_angle(0, 90)
        with lock:
            state["map_done"] = True
            state["map_progress"] = "完成!"

    threading.Thread(target=_run, daemon=True).start()

def watchdog():
    while True:
        time.sleep(0.2)
        with lock:
            if state["mode"] == "manual" and state["moving"] and time.time() - state["last_cmd"] > 1.0:
                robot.stop(); state["moving"] = False

# ---------- 网页 ----------
PAGE = """
<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, user-scalable=no">
<title>小车遥控器 Pro</title>
<style>
  * { margin:0; padding:0; box-sizing:border-box; -webkit-tap-highlight-color:transparent; }
  body { background:#1a1d29; color:#fff; font-family:sans-serif;
         display:flex; flex-direction:column; align-items:center;
         min-height:100vh; padding:14px; user-select:none; }
  h1 { font-size:20px; margin:6px 0 10px; }
  .pad { display:grid; grid-template-columns:repeat(3, 80px); grid-gap:8px; margin-bottom:12px; }
  .btn { width:80px; height:80px; border:none; border-radius:16px; font-size:30px;
         background:#2e3348; color:#fff; touch-action:none; }
  .btn:active, .btn.on { background:#4f7cff; }
  .stop { background:#c0392b; font-size:18px; font-weight:bold; }
  .row { display:flex; gap:10px; margin-bottom:10px; flex-wrap:wrap; justify-content:center; }
  .small { min-width:76px; height:46px; border:none; border-radius:12px; font-size:15px;
           background:#2e3348; color:#fff; padding:0 10px; }
  .small:active { background:#4f7cff; }
  .auto-on { background:#27ae60 !important; }
  .speedbox { width:100%; max-width:320px; text-align:center; }
  input[type=range] { width:100%; height:30px; }
  #status { margin-top:8px; font-size:13px; color:#8a90a8; }
  #dist { font-size:15px; color:#f1c40f; margin-top:4px; }
  canvas { background:#0d2b1a; border-radius:12px; margin-top:10px; }
</style>
</head>
<body>
<h1>🚗 小车遥控器 Pro</h1>
<div class="pad">
  <div></div>
  <button class="btn" data-cmd="forward">▲</button>
  <div></div>
  <button class="btn" data-cmd="left">◀</button>
  <button class="btn stop" data-cmd="stop">停</button>
  <button class="btn" data-cmd="right">▶</button>
  <div></div>
  <button class="btn" data-cmd="backward">▼</button>
  <div></div>
</div>
<div class="row">
  <button class="small" id="autoBtn">🤖 自动驾驶</button>
  <button class="small" id="scanBtn">📡 雷达扫描</button>
  <button class="small" id="mapBtn">🗺 房间测绘</button>
</div>
<div class="row">
  <button class="small" id="beep">🔊 喇叭</button>
  <button class="small" id="led">💡 灯光</button>
  <button class="small" id="spin">🌀 转圈</button>
</div>
<div class="speedbox">
  速度: <span id="spd">30</span>%
  <input type="range" id="speed" min="15" max="100" value="30">
</div>
<canvas id="radar" width="320" height="180"></canvas>
<canvas id="mapCv" width="320" height="320" style="margin-top:10px"></canvas>
<div id="mapStatus" style="font-size:13px;color:#8a90a8;margin-top:4px"></div>
<div id="dist">前方: -- cm</div>
<div id="status">就绪</div>
<script>
const statusEl = document.getElementById('status');
const distEl = document.getElementById('dist');
const autoBtn = document.getElementById('autoBtn');
let autoOn = false;

async function cmd(c) {
  try {
    const r = await fetch('/api/' + c, {method:'POST'});
    const j = await r.json();
    statusEl.textContent = j.msg;
  } catch(e) { statusEl.textContent = '连接失败!'; }
}

document.querySelectorAll('.btn').forEach(b => {
  const c = b.dataset.cmd;
  const start = e => { e.preventDefault(); b.classList.add('on'); cmd(c); };
  const end = e => { e.preventDefault(); b.classList.remove('on'); if (c !== 'stop') cmd('stop'); };
  b.addEventListener('touchstart', start, {passive:false});
  b.addEventListener('touchend', end, {passive:false});
  b.addEventListener('mousedown', start);
  b.addEventListener('mouseup', end);
  b.addEventListener('mouseleave', e => { if (b.classList.contains('on')) end(e); });
});

autoBtn.onclick = async () => {
  const r = await fetch('/api/auto', {method:'POST'});
  const j = await r.json();
  autoOn = j.auto;
  autoBtn.classList.toggle('auto-on', autoOn);
  autoBtn.textContent = autoOn ? '🤖 自动中...' : '🤖 自动驾驶';
  statusEl.textContent = j.msg;
};

document.getElementById('scanBtn').onclick = async () => {
  statusEl.textContent = '扫描中(约3秒)...';
  const r = await fetch('/api/scan', {method:'POST'});
  const j = await r.json();
  drawRadar(j.points);
  statusEl.textContent = '扫描完成';
};
document.getElementById('beep').onclick = () => cmd('beep');
document.getElementById('led').onclick = () => cmd('led');
document.getElementById('spin').onclick = () => cmd('spin');
document.getElementById('speed').oninput = e => {
  document.getElementById('spd').textContent = e.target.value;
  fetch('/api/speed?v=' + e.target.value / 100, {method:'POST'});
};

const cv = document.getElementById('radar');
const ctx = cv.getContext('2d');
function drawRadar(points) {
  const W = cv.width, H = cv.height, cx = W/2, cy = H-8, R = H-20;
  ctx.clearRect(0, 0, W, H);
  ctx.strokeStyle = '#1f5c38';
  for (let ring = 1; ring <= 3; ring++) {
    ctx.beginPath();
    ctx.arc(cx, cy, R*ring/3, Math.PI, 0);
    ctx.stroke();
    ctx.fillStyle = '#2d7a4d';
    ctx.font = '10px sans-serif';
    ctx.fillText((Math.round(ring*250/3))+'cm', cx + R*ring/3 - 28, cy - 4);
  }
  ctx.beginPath(); ctx.moveTo(cx-R, cy); ctx.lineTo(cx+R, cy); ctx.stroke();
  if (!points || !points.length) return;
  ctx.strokeStyle = '#2ecc71';
  ctx.lineWidth = 2;
  ctx.beginPath();
  let first = true;
  const dots = [];
  for (const [a, d] of points) {
    if (!d) continue;
    const phi = (a - 45) * 2 * Math.PI / 180;
    const r = Math.min(d, 250) / 250 * R;
    const x = cx + r * Math.cos(phi);
    const y = cy - r * Math.sin(phi);
    if (first) { ctx.moveTo(x, y); first = false; } else ctx.lineTo(x, y);
    dots.push([x, y]);
  }
  ctx.stroke();
  ctx.fillStyle = '#e74c3c';
  for (const [x, y] of dots) {
    ctx.beginPath(); ctx.arc(x, y, 3.5, 0, 7); ctx.fill();
  }
  ctx.lineWidth = 1;
}
drawRadar([]);

// ---------- 房间测绘 ----------
const mcv = document.getElementById('mapCv');
const mctx = mcv.getContext('2d');
const mapStatusEl = document.getElementById('mapStatus');
function drawMap(points, done) {
  const W = mcv.width, H = mcv.height, cx = W/2, cy = H/2, R = 145;
  mctx.clearRect(0, 0, W, H);
  mctx.strokeStyle = '#1f5c38';
  for (let ring = 1; ring <= 3; ring++) {
    mctx.beginPath(); mctx.arc(cx, cy, R*ring/3, 0, 7); mctx.stroke();
    mctx.fillStyle = '#2d7a4d'; mctx.font = '10px sans-serif';
    mctx.fillText((ring*100)+'cm', cx + R*ring/3 - 30, cy - 4);
  }
  const pts = points.map(p => {
    const rad = p[0] * Math.PI / 180;
    const r = Math.min(p[1], 300) / 300 * R;
    return [cx + r * Math.sin(rad), cy - r * Math.cos(rad), p[1], p[0]];
  });
  mctx.strokeStyle = done ? '#2ecc71' : '#27ae60';
  mctx.lineWidth = 2;
  for (let i = 1; i < pts.length; i++) {
    let da = Math.abs(pts[i][3] - pts[i-1][3]);
    if (da > 180) da = 360 - da;
    if (da < 20 && Math.abs(pts[i][2] - pts[i-1][2]) < 30) {
      mctx.beginPath(); mctx.moveTo(pts[i-1][0], pts[i-1][1]);
      mctx.lineTo(pts[i][0], pts[i][1]); mctx.stroke();
    }
  }
  mctx.lineWidth = 1;
  mctx.fillStyle = '#e74c3c';
  for (const p of pts) { mctx.beginPath(); mctx.arc(p[0], p[1], 2.5, 0, 7); mctx.fill(); }
  mctx.fillStyle = '#f1c40f';
  mctx.beginPath(); mctx.moveTo(cx, cy - 9); mctx.lineTo(cx - 6, cy + 7);
  mctx.lineTo(cx + 6, cy + 7); mctx.closePath(); mctx.fill();
}
drawMap([], false);
document.getElementById('mapBtn').onclick = async () => {
  const r = await fetch('/api/map', {method:'POST'});
  const j = await r.json();
  statusEl.textContent = j.msg;
};

setInterval(async () => {
  try {
    const r = await fetch('/api/status');
    const j = await r.json();
    if (j.front !== null) distEl.textContent = '前方: ' + j.front + ' cm';
    if (j.map_points && j.map_points.length) drawMap(j.map_points, j.map_done);
    if (j.map_progress) mapStatusEl.textContent = '测绘进度: ' + j.map_progress;
    if (j.mode === 'auto') {
      if (j.scan && j.scan.length) drawRadar(j.scan);
      if (j.auto_msg) statusEl.textContent = j.auto_msg;
    }
    if (j.mode === 'auto' && !autoOn) { autoOn = true; autoBtn.classList.add('auto-on'); autoBtn.textContent = '🤖 自动中...'; }
    if (j.mode !== 'auto' && autoOn) { autoOn = false; autoBtn.classList.remove('auto-on'); autoBtn.textContent = '🤖 自动驾驶'; }
  } catch(e) {}
}, 800);
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(PAGE)

@app.route("/api/status")
def api_status():
    with lock:
        return jsonify(mode=state["mode"], front=state["front"],
                       scan=state["scan"], auto_msg=state["auto_msg"],
                       map_points=state["map_points"],
                       map_progress=state["map_progress"],
                       map_done=state["map_done"])

@app.route("/api/auto", methods=["POST"])
def api_auto():
    with lock:
        if state["mode"] == "auto":
            state["mode"] = "manual"
            robot.stop()
            servo.set_servo_angle(0, 90)
            return jsonify(ok=True, auto=False, msg="已切回手动")
        state["mode"] = "auto"
        state["auto_msg"] = "自动驾驶启动"
        state["scan_map"] = {}
        return jsonify(ok=True, auto=True, msg="自动驾驶启动! 雷达扫描中")

@app.route("/api/scan", methods=["POST"])
def api_scan():
    with lock:
        is_auto = state["mode"] == "auto"
        old = list(state["scan"])
    if is_auto:
        return jsonify(ok=True, points=old)
    robot.stop()
    pts = sweep_scan()
    with lock:
        state["scan"] = pts
    return jsonify(ok=True, points=pts)


@app.route("/api/arc", methods=["POST"])
def api_arc():
    with lock:
        if state["mode"] == "auto":
            state["mode"] = "manual"
    seq_circle()
    return jsonify(ok=True, msg="圆形行驶中(约9秒)")

@app.route("/api/square", methods=["POST"])
def api_square():
    with lock:
        if state["mode"] == "auto":
            state["mode"] = "manual"
    seq_square()
    return jsonify(ok=True, msg="方形行驶中")


@app.route("/api/map", methods=["POST"])
def api_map():
    api_map_start()
    return jsonify(ok=True, msg="房间测绘中(约30秒), 请保持小车周围无遮挡")


@app.route("/api/wheel", methods=["POST"])
def api_wheel():
    side = request.args.get("side", "left")
    direction = request.args.get("dir", "forward")
    v = max(0.15, min(1.0, float(request.args.get("v", state["speed"]))))
    dur = max(0.2, min(5.0, float(request.args.get("t", 1.0))))
    if side not in ("left", "right") or direction not in ("forward", "backward", "stop"):
        return jsonify(ok=False, msg="参数错误: side=left|right, dir=forward|backward|stop")
    with lock:
        if state["mode"] == "auto":
            state["mode"] = "manual"
        seq["id"] += 1
    wheel_run(side, direction, v, dur)
    return jsonify(ok=True, msg="%s轮 %s %.0f%% %ss" % (side, direction, v * 100, dur))


@app.route("/api/distance")
def api_distance():
    # 单次测距(教学用): 云台回中测一次
    servo.set_servo_angle(0, 90)
    time.sleep(0.3)
    d = measure_cm()
    with lock:
        state["front"] = d
    return jsonify(ok=True, distance=d)

@app.route("/api/<c>", methods=["POST"])
def api(c):
    with lock:
        state["last_cmd"] = time.time()
        s = state["speed"]
        if c in ("forward", "backward", "left", "right", "stop", "spin"):
            seq["id"] += 1          # 取消正在执行的轨迹序列
        manual_needed = c in ("forward", "backward", "left", "right")
        if manual_needed and state["mode"] == "auto":
            state["mode"] = "manual"
            robot.stop()
            servo.set_servo_angle(0, 90)
        if c == "forward":
            robot.forward(s); state["moving"] = True; msg = "前进"
        elif c == "backward":
            robot.backward(s); state["moving"] = True; msg = "后退"
        elif c == "left":
            robot.left(s); state["moving"] = True; msg = "左转"
        elif c == "right":
            robot.right(s); state["moving"] = True; msg = "右转"
        elif c == "stop":
            state["mode"] = "manual"
            robot.stop(); state["moving"] = False
            servo.set_servo_angle(0, 90)
            msg = "停止"
        elif c == "beep":
            bz.on(); time.sleep(0.15); bz.off(); msg = "滴!"
        elif c == "led":
            red.value = 1 - red.value; green.value = 1 - green.value
            msg = "灯光切换"
        elif c == "spin":
            robot.left(min(1.0, s + 0.15))
            threading.Timer(1.6, robot.stop).start(); msg = "转圈~"
        elif c == "speed":
            state["speed"] = max(0.15, min(1.0, float(request.args.get("v", 0.3))))
            msg = "速度 %d%%" % int(state["speed"] * 100)
        else:
            msg = "未知指令"
    return jsonify(ok=True, msg=msg)

if __name__ == "__main__":
    servo.set_servo_angle(0, 90)
    threading.Thread(target=watchdog, daemon=True).start()
    threading.Thread(target=autopilot, daemon=True).start()
    threading.Thread(target=scanner, daemon=True).start()
    print("遥控器Pro v3 已启动: http://0.0.0.0:5001")
    app.run(host="0.0.0.0", port=5001, threaded=True)
