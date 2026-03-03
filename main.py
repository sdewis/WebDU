import os
import shutil
import time
import threading
import json
from fastapi import FastAPI, Request, HTTPException, Query, Form, Body
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from pathlib import Path
from collections import defaultdict
from typing import Optional, List, Dict, Any, Set
from send2trash import send2trash

app = FastAPI()
templates = Jinja2Templates(directory="templates")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

EXT_GROUPS = {
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"],
    "Audio": [".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg"],
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".md"],
    "Archives": [".zip", ".tar", ".gz", ".7z", ".rar", ".bz2"],
    "Disc Images": [".iso", ".img", ".bin", ".cue", ".vmdk"]
}

class AnalysisState:
    def __init__(self):
        self.is_running = False
        self.results = None
        self.target_path = "/"
        self.stop_event = threading.Event()
        self.thread = None

state = AnalysisState()

def get_size_format(b, factor=1024, suffix="B"):
    if b == 0: return "0B"
    for unit in ["", "K", "M", "G", "T", "P"]:
        if b < factor:
            return f"{b:.2f}{unit}{suffix}"
        b /= factor
    return f"{b:.2f}Y{suffix}"

def run_analysis_task(path: str):
    state.is_running = True
    state.stop_event.clear()
    try:
        total, used, free = shutil.disk_usage(path)
    except Exception:
        total, used, free = 0, 0, 0

    stats = {
        "total": get_size_format(total),
        "used": get_size_format(used),
        "free": get_size_format(free),
        "used_pct": f"{(used/total)*100:.2f}%" if total > 0 else "0%",
        "file_types": defaultdict(lambda: {"count": 0, "size": 0}),
        "size_distribution": {
            "< 1MB": 0, "1MB - 100MB": 0, "100MB - 1GB": 0, "> 1GB": 0
        },
        "cache_temp": {"count": 0, "size": 0},
        "orphaned_defunct": {"count": 0, "size": 0},
        "total_files": 0, "total_dirs": 0,
        "all_extensions": set(),
        "all_files": []
    }

    limit = 50000 
    files_processed = 0
    try:
        for root, dirs, files in os.walk(path):
            if state.stop_event.is_set(): break
            if any(vfs in root for vfs in ["/proc", "/sys", "/dev"]): continue
            stats["total_dirs"] += len(dirs)
            for name in files:
                if state.stop_event.is_set(): break
                files_processed += 1
                if files_processed > limit: break
                file_path = os.path.join(root, name)
                try:
                    file_info = os.lstat(file_path)
                    size = file_info.st_size
                    mtime = file_info.st_mtime
                    ext = Path(name).suffix.lower() or "no_ext"
                    stats["all_extensions"].add(ext)
                    stats["total_files"] += 1
                    stats["file_types"][ext]["count"] += 1
                    stats["file_types"][ext]["size"] += size
                    stats["all_files"].append({
                        "name": name, "path": file_path, "size": size,
                        "size_pretty": get_size_format(size), "mtime": mtime,
                        "mtime_pretty": time.ctime(mtime), "ext": ext
                    })
                    if size < 1024 * 1024: stats["size_distribution"]["< 1MB"] += 1
                    elif size < 100 * 1024 * 1024: stats["size_distribution"]["1MB - 100MB"] += 1
                    elif size < 1024 * 1024 * 1024: stats["size_distribution"]["100MB - 1GB"] += 1
                    else: stats["size_distribution"]["> 1GB"] += 1
                except (PermissionError, FileNotFoundError): continue
            if files_processed > limit: break
    except Exception as e: print(f"Error: {e}")

    stats["all_extensions"] = sorted(list(stats["all_extensions"]))
    stats["all_files"].sort(key=lambda x: x["size"], reverse=True)
    stats["all_files"] = stats["all_files"][:3000] # Provide more for JS filtering
    
    formatted_file_types = []
    for ext_name, data in stats["file_types"].items():
        formatted_file_types.append({"extension": ext_name, "count": data["count"], "size": data["size"], "size_pretty": get_size_format(data["size"])})
    formatted_file_types.sort(key=lambda x: x["size"], reverse=True)
    stats["file_types"] = formatted_file_types[:30]
    stats["cache_temp_size_pretty"] = get_size_format(stats["cache_temp"]["size"])
    stats["orphaned_defunct_size_pretty"] = get_size_format(stats["orphaned_defunct"]["size"])
    state.results = stats
    state.is_running = False

@app.get("/", response_class=HTMLResponse)
async def home(request: Request, path: str = "/home/sean/CodeFolder/webdu"):
    return templates.TemplateResponse("home.html", {"request": request, "active": state.is_running, "path": path})

@app.post("/control")
async def control(action: str = Form(...), path: str = Form("/")):
    if action == "start":
        if not state.is_running:
            state.thread = threading.Thread(target=run_analysis_task, args=(path,), daemon=True)
            state.thread.start()
    elif action == "stop":
        state.stop_event.set()
        state.is_running = False
    return RedirectResponse(url=f"/?path={path}", status_code=303)

@app.post("/file-action")
async def file_action(action: str = Body(...), files: List[str] = Body(...)):
    results = {"success": [], "error": []}
    for file_path in files:
        try:
            if action == "trash": send2trash(file_path); results["success"].append(file_path)
            elif action == "delete":
                if os.path.isdir(file_path): shutil.rmtree(file_path)
                else: os.remove(file_path)
                results["success"].append(file_path)
        except Exception as e: results["error"].append({"path": file_path, "msg": str(e)})
    return JSONResponse(content=results)

@app.post("/open")
async def open_path(path: str = Body(...)):
    try:
        import subprocess
        # On Linux, use xdg-open. 
        subprocess.Popen(["xdg-open", path])
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/report", response_class=HTMLResponse)
async def get_report(request: Request, path: str = Query("/")):
    if not state.results and not state.is_running:
        return RedirectResponse(url=f"/?path={path}")
    all_results = state.results or {
        "size_distribution": {"< 1MB": 0, "1MB - 100MB": 0, "100MB - 1GB": 0, "> 1GB": 0}, 
        "file_types": [], "all_files": [], "all_extensions": [], "total": "0B", "used": "0B", "free": "0B", "used_pct": "0%"
    }
    return templates.TemplateResponse("report.html", {
        "request": request, "stats": all_results, "path": path, "is_active": state.is_running,
        "ext_groups_json": json.dumps(EXT_GROUPS)
    })

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8777)
