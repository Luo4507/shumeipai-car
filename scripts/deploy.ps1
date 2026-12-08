# deploy.ps1 - 一键部署树莓派端代码并重启遥控服务
# 用法: powershell -File scripts\deploy.ps1
$PI = "pi@192.168.1.111"
$ROOT = Split-Path $PSScriptRoot -Parent

Write-Output "[1/3] 创建远程目录..."
ssh -o BatchMode=yes $PI "mkdir -p ~/shumeipai/shows ~/shumeipai/demos ~/shumeipai/tests"

Write-Output "[2/3] 上传 pi/ 目录..."
scp -o BatchMode=yes -r "$ROOT\pi\car_remote.py" "${PI}:~/shumeipai/"
scp -o BatchMode=yes -r "$ROOT\pi\shows\*" "${PI}:~/shumeipai/shows/"
scp -o BatchMode=yes -r "$ROOT\pi\demos\*" "${PI}:~/shumeipai/demos/"
scp -o BatchMode=yes -r "$ROOT\pi\tests\*" "${PI}:~/shumeipai/tests/"

Write-Output "[3/3] 重启遥控服务..."
ssh -o BatchMode=yes $PI 'pkill -f "car_remote[.]py"; sleep 1; setsid nohup python3 /home/pi/shumeipai/car_remote.py > /home/pi/car_remote.log 2>&1 < /dev/null & sleep 3; curl -s -o /dev/null -w "remote service: %{http_code}\n" http://127.0.0.1:5001/'
Write-Output "部署完成!"
