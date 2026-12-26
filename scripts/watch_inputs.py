#!/usr/bin/env python3
"""
watch_inputs.py — Auto-render any new/changed .txt in inputs/ to outputs/
- Debounced so a single save doesn't trigger multiple renders
- Skips hidden files and reference folders
- Calls scripts/generate.py under the hood

Run:
  python scripts/watch_inputs.py
Stop:
  Ctrl+C
"""

import time
import sys
import subprocess
from pathlib import Path
from threading import Lock, Timer
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUTS_DIR = PROJECT_ROOT / "inputs"
GEN_SCRIPT = PROJECT_ROOT / "scripts" / "generate.py"
# Reuse the interpreter that launched the watcher. This keeps the public
# utility portable and avoids a developer-specific virtual-environment path.
PYTHON_EXECUTABLE = Path(sys.executable)

DEBOUNCE_SECONDS = 0.8
timers = {}
render_lock = Lock()

def is_valid_text(p: Path) -> bool:
    if not p.is_file():
        return False
    if p.name.startswith("."):
        return False
    if p.suffix.lower() != ".txt":
        return False
    # ignore reference folders if user saves there
    if any(part in {"ref_candidates", "refset"} for part in p.parts):
        return False
    return True

def trigger_render(text_path: Path):
    cmd = [str(PYTHON_EXECUTABLE), str(GEN_SCRIPT), str(text_path), "--ref", str(INPUTS_DIR / "ref.wav")]
    print(f"🟢 Rendering due to change: {text_path.name}\n$ {' '.join(cmd)}")
    try:
        with render_lock:
            subprocess.run(cmd, check=True)
        print("✅ Render finished\n")
    except subprocess.CalledProcessError as e:
        print(f"❌ Render failed: {e}\n")

def debounced_render(text_path: Path):
    # cancel any pending timer for this file
    t = timers.get(text_path)
    if t:
        t.cancel()
    timers[text_path] = Timer(DEBOUNCE_SECONDS, trigger_render, args=(text_path,))
    timers[text_path].start()

class Handler(FileSystemEventHandler):
    def on_created(self, event):
        p = Path(event.src_path)
        if is_valid_text(p):
            debounced_render(p)

    def on_modified(self, event):
        p = Path(event.src_path)
        if is_valid_text(p):
            debounced_render(p)

def main():
    if not GEN_SCRIPT.exists():
        print(f"❌ Missing generator script: {GEN_SCRIPT}")
        sys.exit(1)
    if not PYTHON_EXECUTABLE.is_file():
        print(f"❌ Python executable is unavailable: {PYTHON_EXECUTABLE}")
        sys.exit(1)
    if not (INPUTS_DIR / "ref.wav").exists():
        print(f"❌ Missing reference voice at: {INPUTS_DIR/'ref.wav'}")
        sys.exit(1)

    print(f"👀 Watching folder: {INPUTS_DIR}")
    observer = Observer()
    observer.schedule(Handler(), str(INPUTS_DIR), recursive=True)
    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    finally:
        observer.join()
        # cancel pending timers
        for t in timers.values():
            t.cancel()

if __name__ == "__main__":
    main()
