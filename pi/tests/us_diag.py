import lgpio, time

h = lgpio.gpiochip_open(0)
TRIG, ECHO = 20, 21
lgpio.gpio_claim_output(h, TRIG)
lgpio.gpio_claim_input(h, ECHO)

def sample_after_trig(pulse_us):
    lgpio.gpio_write(h, TRIG, 0); time.sleep(0.06)
    lgpio.gpio_write(h, TRIG, 1); time.sleep(pulse_us/1e6)
    lgpio.gpio_write(h, TRIG, 0)
    # 记录 trig 后 50ms 内 echo 的电平变化
    edges = []
    last = lgpio.gpio_read(h, ECHO)
    start_level = last
    t0 = time.time()
    while (time.time() - t0) < 0.05:
        v = lgpio.gpio_read(h, ECHO)
        if v != last:
            edges.append((round((time.time()-t0)*1000, 2), v))
            last = v
    return start_level, edges

for us in (10, 20, 50):
    start, edges = sample_after_trig(us)
    print(f"trig={us}us -> 起始电平={start}, 电平变化={edges}")

# 空闲状态连续观察 2 秒, 看 echo 是否自己波动
lgpio.gpio_write(h, TRIG, 0)
changes = 0
last = lgpio.gpio_read(h, ECHO)
idle_start = last
t0 = time.time()
while time.time() - t0 < 2:
    v = lgpio.gpio_read(h, ECHO)
    if v != last:
        changes += 1
        last = v
print(f"空闲2秒: 起始={idle_start}, 变化次数={changes}")
lgpio.gpiochip_close(h)
