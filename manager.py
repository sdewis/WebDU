import subprocess
import os
import signal
import time
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI()

# Enable CORS for the local filesystem HTML file
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class ServerManager:
    def __init__(self):
        self.process = None

    def start(self):
        if self.process is None or self.process.poll() is not None:
            print("Starting Analysis Server...")
            self.process = subprocess.Popen(
                ["uv", "run", "python", "main.py"],
                cwd=os.path.join(os.getcwd()),
                preexec_fn=os.setsid
            )
            return True
        return False

    def stop(self):
        if self.process and self.process.poll() is None:
            print("Stopping Analysis Server...")
            os.killpg(os.getpgid(self.process.pid), signal.SIGTERM)
            self.process = None
            return True
        return False

    def is_running(self):
        return self.process is not None and self.process.poll() is None

manager = ServerManager()

@app.get("/status")
async def get_status():
    return {"server_running": manager.is_running()}

@app.post("/control")
async def control_server(action: str):
    if action == "start":
        success = manager.start()
        return {"status": "started" if success else "already_running"}
    elif action == "stop":
        success = manager.stop()
        return {"status": "stopped" if success else "not_running"}
    return {"status": "invalid_action"}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8778)
