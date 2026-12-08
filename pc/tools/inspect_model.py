import cv2
import numpy as np

net = cv2.dnn.readNetFromONNX(r"F:\code\shumeipai\hand_landmarks_detector_full.onnx")
# 尝试 NCHW 输入
dummy_nchw = np.zeros((1, 3, 224, 224), np.float32)
try:
    net.setInput(dummy_nchw)
    outs = net.forward(net.getUnconnectedOutLayersNames())
    print("NCHW OK, outputs:", [o.shape for o in outs])
except Exception as e:
    print("NCHW fail:", str(e)[:150])
    # 尝试 NHWC
    dummy_nhwc = np.zeros((1, 224, 224, 3), np.float32)
    net.setInput(dummy_nhwc)
    outs = net.forward(net.getUnconnectedOutLayersNames())
    print("NHWC OK, outputs:", [o.shape for o in outs])
