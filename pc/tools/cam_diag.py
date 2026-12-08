import cv2, time
import numpy as np

for backend, name in ((cv2.CAP_DSHOW, "DSHOW"), (cv2.CAP_MSMF, "MSMF")):
    cap = cv2.VideoCapture(0, backend)
    if not cap.isOpened():
        print(f"{name}: 打不开"); continue
    frames = []
    for i in range(30):
        ok, f = cap.read()
        if ok: frames.append(f)
        time.sleep(0.05)
    cap.release()
    if len(frames) < 10:
        print(f"{name}: 只读到 {len(frames)} 帧"); continue
    diffs = [float(np.mean(np.abs(frames[i].astype(int) - frames[i-1].astype(int)))) for i in range(1, len(frames))]
    moving = sum(1 for d in diffs if d > 1.0)
    print(f"{name}: {len(frames)}帧, 平均帧差={np.mean(diffs):.2f}, 有变化的帧对={moving}/{len(diffs)}")
    cv2.imwrite(f"F:/code/shumeipai/cam_{name}_first.jpg", frames[0])
    cv2.imwrite(f"F:/code/shumeipai/cam_{name}_last.jpg", frames[-1])
