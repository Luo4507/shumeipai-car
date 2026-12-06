"""pi.py - 通过 Jupyter WebSocket 终端在树莓派上执行命令
用法: python pi.py "要执行的命令" [超时秒数]
"""
import sys, json, time, uuid, urllib.request, http.cookiejar, asyncio
import websockets

BASE = "http://192.168.1.111:8888"
WSBASE = "ws://192.168.1.111:8888"

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

def get_cookies():
    opener.open(BASE + "/lab", timeout=10).read()
    cookies = {c.name: c.value for c in cj}
    return cookies

def api(method, path, cookies, data=None):
    req = urllib.request.Request(BASE + path, method=method,
        data=json.dumps(data).encode() if data is not None else None)
    for k, v in cookies.items():
        pass
    req.add_header("Cookie", "; ".join(f"{k}={v}" for k, v in cookies.items()))
    req.add_header("X-XSRFToken", cookies.get("_xsrf", ""))
    if data is not None:
        req.add_header("Content-Type", "application/json")
    return json.loads(opener.open(req, timeout=10).read())

def ensure_terminal(cookies):
    terms = api("GET", "/api/terminals", cookies)
    if terms:
        return terms[0]["name"]
    return api("POST", "/api/terminals", cookies)["name"]

async def run(cmd, timeout):
    cookies = get_cookies()
    name = ensure_terminal(cookies)
    cookie_hdr = "; ".join(f"{k}={v}" for k, v in cookies.items())
    marker = "__DONE_" + uuid.uuid4().hex[:8] + "__"
    out = []
    async with websockets.connect(
        f"{WSBASE}/terminals/websocket/{name}",
        additional_headers={"Cookie": cookie_hdr},
    ) as ws:
        await ws.send(json.dumps(["stdin", cmd + f" ; echo {marker}$?\n"]))
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=max(1, deadline - time.time()))
            except asyncio.TimeoutError:
                break
            msg = json.loads(raw)
            if msg[0] == "stdout":
                out.append(msg[1])
                if marker in msg[1]:
                    # 标记可能出现多次（回显+实际输出），等到行首出现为止
                    text = "".join(out)
                    if text.count(marker) >= 2:
                        break
    text = "".join(out)
    # 清理：去掉回显行和标记行
    lines = text.splitlines()
    result = []
    for line in lines:
        if marker in line and not line.strip().startswith(marker):
            continue  # 回显行
        if line.strip().startswith(marker):
            code = line.strip()[len(marker):]
            result.append(f"[exit={code}]")
            break
        result.append(line)
    print("\n".join(result))

if __name__ == "__main__":
    cmd = sys.argv[1]
    timeout = float(sys.argv[2]) if len(sys.argv) > 2 else 15
    asyncio.run(run(cmd, timeout))
