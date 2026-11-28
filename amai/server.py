"""Owner-only HTTP workspace. Codespaces private-port authentication is the boundary."""
import fcntl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import re
import signal
from threading import Event, Thread
from urllib.parse import urlsplit

from .site import CSP
from .store import Store
from .worker import Worker

WEB = Path(__file__).resolve().parent.parent / "web"
DATA = Path(os.environ.get("AMAI_DATA", ".data")).resolve()
ID = r"[a-f0-9]{32}"


class Handler(BaseHTTPRequestHandler):
    def send(self, status, data, kind, extra=()):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        for key, value in extra:
            self.send_header(key,value)
        self.end_headers()
        self.wfile.write(data)

    def json(self, status, data):
        self.send(status,json.dumps(data,ensure_ascii=False).encode(),"application/json; charset=utf-8")

    def do_GET(self):
        target = urlsplit(self.path).path
        if target == "/api":
            self.json(200,self.server.store.listing())
            return
        match = re.fullmatch(f"/api/jobs/({ID})",target)
        if match:
            job = self.server.store.job(match[1])
            self.json(200,job) if job else self.json(404,{"error":"找不到任務"})
            return
        match = re.fullmatch(f"/(preview|source)/({ID})",target)
        if match:
            kind, identifier = match.groups()
            version = self.server.store.version(identifier)
            if version:
                headers = (("Content-Security-Policy",CSP),) if kind == "preview" else ()
                kind = "text/html" if kind == "preview" else "text/plain"
                self.send(200,version["html"].encode(),kind+"; charset=utf-8",headers)
                return
        match = re.fullmatch(f"/evidence/({ID})/(test|retest|retest2).png",target)
        if match:
            png = DATA / "artifacts" / match[1] / (match[2]+".png")
            if png.is_file():
                self.send(200,png.read_bytes(),"image/png")
                return
        files = {"/":"index.html","/app.js":"app.js","/style.css":"style.css","/preview-data.js":"preview-data.js"}
        if target in files:
            file = WEB / files[target]
            self.send(200,file.read_bytes(),mimetypes.guess_type(file.name)[0]+"; charset=utf-8")
            return
        self.json(404,{"error":"找不到頁面"})

    def do_POST(self):
        origin = self.headers.get("Origin")
        name = os.environ.get("CODESPACE_NAME")
        domain = os.environ.get("GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN","app.github.dev")
        host = f"{name}-{self.server.server_port}.{domain}" if name else None
        expected = {f"http://127.0.0.1:{self.server.server_port}",f"http://localhost:{self.server.server_port}"}
        if host:
            expected.add("https://"+host)
        if origin not in expected or self.headers.get("Content-Type") != "application/json":
            self.json(403,{"error":"來源不符"})
            return
        try:
            size = int(self.headers.get("Content-Length","0"))
            if not 0 < size <= 18000:
                raise ValueError("資料大小超過限制")
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload,dict):
                raise ValueError("資料格式錯誤")
            store = self.server.store
            if self.path == "/api/jobs":
                project, base = payload.get("project"),payload.get("base")
                if project and (not isinstance(project,str) or not re.fullmatch(ID,project) or
                                not isinstance(base,str) or not re.fullmatch(ID,base)):
                    raise ValueError("版本格式錯誤")
                job = store.enqueue(payload.get("title"),payload.get("brief"),project,base)
                self.json(201,{"id":job})
                return
            match = re.fullmatch(f"/api/jobs/({ID})/control",self.path)
            if match and payload.get("action") in ("pause","resume","cancel"):
                store.control(match[1],payload["action"])
                self.json(200,{"ok":True})
                return
            self.json(404,{"error":"找不到操作"})
        except (ValueError,TypeError,KeyError) as error:
            self.json(400,{"error":str(error)})

    def log_message(self, *_):
        pass


def main():
    DATA.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (DATA / "worker.lock").open("w") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        bind = "0.0.0.0" if os.environ.get("CODESPACE_NAME") else "127.0.0.1"
        with ThreadingHTTPServer((bind,int(os.getenv("AMAI_PORT","8765"))),Handler) as server:
            store = Store(DATA / "workspace.sqlite3")
            store.recover()
            server.store = store
            stop = Event()
            worker = Thread(target=Worker(store,DATA).loop,args=(stop,),daemon=True)
            worker.start()
            def terminate(*_):
                stop.set()
                Thread(target=server.shutdown,daemon=True).start()
            signal.signal(signal.SIGTERM,terminate)
            signal.signal(signal.SIGINT,terminate)
            print(f"Listening on {bind}:{server.server_port}",flush=True)
            try:
                server.serve_forever()
            finally:
                stop.set()
                worker.join(timeout=14)


if __name__ == "__main__":
    main()
