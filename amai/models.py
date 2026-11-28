"""Pinned open weights. Inference listens only on the workspace loopback."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.error import URLError
from urllib.request import Request, build_opener, ProxyHandler
from zipfile import ZipFile

SPECS = {
    "coder": ("Qwen2.5-Coder-1.5B-Instruct",
        "https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF/resolve/f86cb2c1fa58255f8052cc32aeede1b7482d4361/qwen2.5-coder-1.5b-instruct-q4_k_m.gguf?download=true",
        "cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046"),
    "reviewer": ("SmolLM2-1.7B-Instruct",
        "https://huggingface.co/bartowski/SmolLM2-1.7B-Instruct-GGUF/resolve/1f03464768bfcc0319fc50da8ff5fb20b6417ba2/SmolLM2-1.7B-Instruct-Q4_K_M.gguf?download=true",
        "77665ea4815999596525c636fbeb56ba8b080b46ae85efef4f0d986a139834d7"),
}
RUNTIME = ("https://github.com/ggml-org/llama.cpp/releases/download/b6898/llama-b6898-bin-ubuntu-x64.zip",
           "bc80867a3226cb7a500c37670ea12264bcc4d0285b1c7d5b527f748aee8e5e38")
LOOPBACK = build_opener(ProxyHandler({}))


class Interrupted(Exception):
    pass


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def download(target, url, expected, check):
    if target.exists() and digest(target) == expected:
        return
    temporary = target.with_suffix(".part")
    command = ["curl", "--fail", "--silent", "--show-error", "--location", "--retry", "2",
               "--max-time", "420", "--output", str(temporary), url]
    with subprocess.Popen(command) as process:
        try:
            while process.poll() is None:
                check()
                time.sleep(.5)
            if process.returncode or digest(temporary) != expected:
                raise RuntimeError(f"Download or SHA-256 validation failed for {target.name}")
            temporary.replace(target)
        finally:
            if process.poll() is None:
                process.kill()
            temporary.unlink(missing_ok=True)


class Models:
    def __init__(self, folder):
        self.folder = Path(os.environ.get("AMAI_MODELS_DIR", folder)).resolve()
        self.folder.mkdir(parents=True, exist_ok=True)
        self.servers = {}
        self.checked = set()

    def start(self, role, check):
        current = self.servers.get(role)
        if current and current[0].poll() is None:
            return current[1]
        name, url, sha = SPECS[role]
        weight = self.folder / ("qwen.gguf" if role == "coder" else "smol.gguf")
        if role not in self.checked:
            download(weight, url, sha, check)
            self.checked.add(role)
        candidates = list(self.folder.glob("**/llama-server"))
        if not candidates:
            archive = self.folder / "llama.zip"
            download(archive, *RUNTIME, check)
            with ZipFile(archive) as zipped:
                zipped.extractall(self.folder / "runtime")
            for binary in (self.folder / "runtime").rglob("*"):
                if binary.is_file():
                    binary.chmod(0o755)
            candidates = list(self.folder.glob("**/llama-server"))
        server = candidates[0]
        port = 8991 if role == "coder" else 8992
        base = f"http://127.0.0.1:{port}"
        threads = min(4, len(os.sched_getaffinity(0)))
        environment = {"PATH": os.defpath, "LD_LIBRARY_PATH": str(server.parent), "HOME": str(self.folder)}
        command = [str(server), "-m", str(weight), "-c", "4096", "-t", str(threads), "-np", "1",
                   "--alias", name, "--host", "127.0.0.1", "--port", str(port)]
        with (self.folder / f"{role}.log").open("ab") as log:
            process = subprocess.Popen(command, env=environment, stdout=log, stderr=log)
        self.servers[role] = (process, base)
        stop = time.monotonic() + 75
        while time.monotonic() < stop:
            check()
            if process.poll() is not None:
                break
            try:
                with LOOPBACK.open(base + "/health", timeout=1) as reply:
                    if reply.status == 200:
                        return base
            except (URLError, TimeoutError):
                time.sleep(.5)
        raise RuntimeError(f"{name} could not start. See {role}.log on the runner.")

    def close(self):
        for process, _ in self.servers.values():
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
        self.servers.clear()

    def ask(self, role, system, prompt, tokens, check):
        from concurrent.futures import ThreadPoolExecutor, TimeoutError as Pending
        base = self.start(role, check)
        name = SPECS[role][0]
        payload = json.dumps({"model": name, "messages": [
            {"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "temperature": .18, "seed": 21, "max_tokens": tokens}).encode()
        request = Request(base + "/v1/chat/completions", data=payload,
                          headers={"Content-Type": "application/json"})
        def invoke():
            with LOOPBACK.open(request, timeout=280) as reply:
                return json.load(reply)
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(invoke)
            try:
                while True:
                    check()
                    try:
                        result = future.result(timeout=.5)
                        break
                    except Pending:
                        if future.done():
                            raise
            except Interrupted:
                self.close()
                raise
        choice = result["choices"][0]
        return {"model": name, "content": choice["message"]["content"],
                "usage": result.get("usage", {}), "finish": choice.get("finish_reason")}
