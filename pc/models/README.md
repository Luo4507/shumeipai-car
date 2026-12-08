# AI 模型文件 (不纳入 git, 需手动下载)

| 文件 | 用途 | 大小 |
|------|------|------|
| hand_landmarks_detector_full.onnx | 手部21关节点识别 (gesture_client 必需) | ~11MB |
| hand_detector_full.onnx | 手掌检测 (备用, 尚未使用) | ~4.6MB |

## 下载地址 (国内镜像)

```powershell
cd pc\models
curl.exe -L --ssl-no-revoke -o hand_landmarks_detector_full.onnx "https://hf-mirror.com/madihoang0310/rfy-hand-landmarker-full-onnx/resolve/main/hand_landmarks_detector_full.onnx"
curl.exe -L --ssl-no-revoke -o hand_detector_full.onnx "https://hf-mirror.com/madihoang0310/rfy-hand-landmarker-full-onnx/resolve/main/hand_detector_full.onnx"
```
