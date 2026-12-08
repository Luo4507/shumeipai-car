import cv2
for idx in (0, 1, 2):
    cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print(f"camera {idx}: not found"); continue
    for _ in range(10):
        cap.read()
    ok, f = cap.read()
    if ok:
        import numpy as np
        print(f"camera {idx}: {f.shape[1]}x{f.shape[0]}, avg brightness={np.mean(f):.1f}")
        cv2.imwrite(f"F:/code/shumeipai/cam_idx{idx}.jpg", f)
    cap.release()
