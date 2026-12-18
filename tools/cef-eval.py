#!/usr/bin/env python3
"""Évalue une expression JS dans un onglet CEF de Steam (port 8080, local). Usage: cef-eval.py <titre onglet> <expression> | --shot=<fichier.png>"""
import base64, json, os, socket, struct, sys, urllib.request
title, expr = sys.argv[1], sys.argv[2]
if expr.startswith("@"): expr = open(expr[1:]).read()
tabs = json.load(urllib.request.urlopen("http://127.0.0.1:8080/json"))
ws = next(t["webSocketDebuggerUrl"] for t in tabs if t.get("title") == title or (title.startswith("~") and title[1:] in t.get("title",""))) 
path = ws.split("127.0.0.1:8080", 1)[1] if "127.0.0.1:8080" in ws else ws.split("/", 3)[3]
if not path.startswith("/"): path = "/" + path
s = socket.create_connection(("127.0.0.1", 8080), timeout=20)
key = base64.b64encode(os.urandom(16)).decode()
s.sendall(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:8080\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
buf = b""
while b"\r\n\r\n" not in buf: buf += s.recv(4096)
assert b" 101 " in buf.split(b"\r\n")[0], buf[:200]
rest = buf.split(b"\r\n\r\n", 1)[1]
def send(obj):
    data = json.dumps(obj).encode(); mask = os.urandom(4); n = len(data)
    hdr = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n))
    s.sendall(hdr + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))
def recvn(n):
    global rest
    while len(rest) < n: rest += s.recv(65536)
    out, rest = rest[:n], rest[n:]; return out
def recv():
    msg = b""
    while True:
        b1, b2 = recvn(2); n = b2 & 0x7f
        if n == 126: n = struct.unpack(">H", recvn(2))[0]
        elif n == 127: n = struct.unpack(">Q", recvn(8))[0]
        msg += recvn(n)
        if b1 & 0x80: return msg
if expr.startswith("--key="):
    codes={"Right":(39,"ArrowRight"),"Left":(37,"ArrowLeft"),"Down":(40,"ArrowDown"),"Up":(38,"ArrowUp"),"Enter":(13,"Enter"),"Escape":(27,"Escape")}
    i=1
    for k in expr[6:].split(","):
        c,name=codes[k]
        for t in ("rawKeyDown","keyUp"):
            send({"id":i,"method":"Input.dispatchKeyEvent","params":{"type":t,"windowsVirtualKeyCode":c,"key":name,"code":name}}); i+=1
            while json.loads(recv()).get("id")!=i-1: pass
        import time; time.sleep(0.35)
    print("keys sent"); sys.exit(0)
if expr.startswith("--shot="):
    send({"id": 1, "method": "Page.captureScreenshot", "params": {"format": "png"}})
    while True:
        r = json.loads(recv())
        if r.get("id") == 1:
            open(expr[7:], "wb").write(base64.b64decode(r["result"]["data"])); print("saved", expr[7:]); sys.exit(0)
send({"id": 1, "method": "Runtime.evaluate", "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}})
while True:
    r = json.loads(recv())
    if r.get("id") == 1:
        out = json.dumps(r.get("result", r), ensure_ascii=False)
        if os.environ.get("CEF_OUT"): open(os.environ["CEF_OUT"], "w").write(out); print("written", len(out))
        else: print(out[:4000])
        break
