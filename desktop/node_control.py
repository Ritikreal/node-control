"""Node Control desktop prototype: explicit USB updates, no network flashing."""
import json
import hashlib
import os
import sys
import tempfile
from pathlib import Path
import re
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from tkinter import simpledialog

REPO = "Ritikreal/Desk-buddy-"
API = "https://api.github.com/repos/" + REPO
APP_API = "https://api.github.com/repos/Ritikreal/node-control"
BUILD = 0  # CI replaces this with the release run number.

def github_read(url, token, accept="application/vnd.github+json", limit=2000000):
    request = Request(url, headers={"User-Agent": "Node-Control", "Authorization": "Bearer " + token, "Accept": accept})
    with urlopen(request, timeout=30) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Update response too large")
    return data

def find_update(token):
    releases = json.loads(github_read(APP_API + "/releases?per_page=30", token))
    candidates = []
    for release in releases:
        match = re.fullmatch(r"preview-(\\d+)-(\\d+)", release["tag_name"])
        if match and not release["draft"] and int(match[1]) > BUILD:
            assets = {a["name"]: a["id"] for a in release["assets"]}
            if {"NodeControl.exe", "NodeControl.sha256"} <= assets.keys():
                candidates.append((int(match[1]), int(match[2]), assets))
    return max(candidates, key=lambda x: x[:2]) if candidates else None

def stage_update(token, assets):
    base = APP_API + "/releases/assets/"
    checksum = github_read(base + str(assets["NodeControl.sha256"]), token, "application/octet-stream", 1024).decode("utf-8-sig").strip().lower()
    data = github_read(base + str(assets["NodeControl.exe"]), token, "application/octet-stream", 100 * 1024 * 1024)
    if not re.fullmatch(r"[0-9a-f]{64}", checksum) or hashlib.sha256(data).hexdigest() != checksum or not data.startswith(b"MZ"):
        raise ValueError("Update integrity verification failed")
    target = Path(sys.executable).resolve()
    staged = target.with_name(target.name + ".new")
    with staged.open("xb") as stream:
        stream.write(data)
    return staged


def latest_commit(token):
    request = Request(API + "/commits/RITIK", headers={"User-Agent": "Node-Control", "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"})
    with urlopen(request, timeout=15) as response:
        data = json.load(response)
    return data["sha"][:7], data["commit"]["message"].splitlines()[0]

def cli(*args):
    return subprocess.run(["arduino-cli", *args], capture_output=True,
                          text=True, check=True, timeout=600).stdout

class App:
    def __init__(self, root):
        self.root = root
        root.title("Node Control | USB Update Manager")
        root.geometry("900x580")
        root.minsize(640, 480)
        root.configure(bg="#090d10")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background="#11191d", foreground="#edf5f2", font=("Segoe UI", 11))
        style.configure("TButton", background="#24332f", foreground="#d2ff72", padding=12, borderwidth=0)
        style.map("TButton", background=[("active", "#35483d"), ("disabled", "#182023")])
        style.configure("TCombobox", fieldbackground="#182428", foreground="#edf5f2", padding=8)
        style.map("TCombobox", fieldbackground=[("readonly", "#182428")], foreground=[("readonly", "#edf5f2")])
        self.token = ""
        self.app_token = os.environ.get("NODE_CONTROL_TOKEN", "")
        self.status = tk.StringVar(value="Connect Node using USB.")
        self.port = tk.StringVar()
        self.sketch = tk.StringVar()
        root.geometry("1040x700")
        root.minsize(800, 600)
        style.configure("Card.TFrame", background="#182226")
        style.configure("Card.TLabel", background="#182226")
        style.configure("Horizontal.TProgressbar", troughcolor="#293936", background="#d2ff72", bordercolor="#293936", lightcolor="#d2ff72", darkcolor="#d2ff72")
        frame = ttk.Frame(root, padding=24)
        frame.pack(fill="both", expand=True)
        header = ttk.Frame(frame)
        header.pack(fill="x", pady=(0, 20))
        ttk.Label(header, text="NODE / CONTROL", font=("Segoe UI", 25, "bold"), foreground="#d2ff72").pack(side="left")
        ttk.Label(header, text=f"PREVIEW  {BUILD:03d}", foreground="#91a7a0").pack(side="right")
        body = ttk.Frame(frame)
        body.pack(fill="x")
        body.columnconfigure(0, weight=1, uniform="cards")
        body.columnconfigure(1, weight=1, uniform="cards")
        self.buttons = []
        def card(row, col, title, subtitle):
            panel = ttk.Frame(body, style="Card.TFrame", padding=16)
            panel.grid(row=row, column=col, sticky="nsew", padx=5, pady=5)
            ttk.Label(panel, text=title, style="Card.TLabel", font=("Segoe UI", 15, "bold")).pack(anchor="w")
            ttk.Label(panel, text=subtitle, style="Card.TLabel", foreground="#91a7a0", wraplength=320).pack(anchor="w", pady=(4, 12))
            return panel
        def action(panel, label, callback):
            button = ttk.Button(panel, text=label, command=callback)
            button.pack(fill="x", pady=3)
            self.buttons.append(button)
        device = card(0, 0, "01  Device", "USB connection / ESP32-S3")
        self.ports = ttk.Combobox(device, textvariable=self.port, state="readonly")
        self.ports.pack(fill="x", pady=(0, 6))
        action(device, "Scan USB ports", lambda: self.run(self.detect))
        firmware = card(0, 1, "02  Firmware", "Desk Buddy / RITIK channel")
        action(firmware, "Check GitHub firmware", self.connect_github)
        action(firmware, "Select local source", self.select)
        action(firmware, "Compile and install", self.install)
        updates = card(1, 0, "03  Application", "Node Control preview updates")
        action(updates, "Check for app updates", self.app_updates)
        activity = card(1, 1, "04  Activity", "Current operation")
        ttk.Label(activity, textvariable=self.status, style="Card.TLabel", wraplength=320).pack(anchor="w")
        self.progress = ttk.Progressbar(activity, mode="indeterminate")
        self.progress.pack(fill="x", pady=(12, 0))
        ttk.Label(frame, text="ACTIVITY LOG", foreground="#91a7a0").pack(anchor="w", pady=(18, 6))
        logframe = ttk.Frame(frame)
        logframe.pack(fill="both", expand=True)
        self.log = tk.Text(logframe, height=8, bg="#090d10", fg="#b9d1c8", insertbackground="white", font=("Consolas", 10), relief="flat", wrap="word", state="disabled")
        scrollbar = ttk.Scrollbar(logframe, command=self.log.yview)
        self.log.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        if self.app_token:
            root.after(1500, self.app_updates)

    def app_updates(self):
        if not self.app_token:
            self.app_token = simpledialog.askstring("App updates", "Read-only GitHub token with access to node-control:", show="*", parent=self.root) or ""
        if not self.app_token:
            return
        def check():
            update = find_update(self.app_token)
            if update:
                self.root.after(0, lambda: self.offer_update(update))
                return f"App build {update[0]} available."
            return "Node Control is up to date."
        self.run(check)

    def offer_update(self, update):
        if not getattr(sys, "frozen", False):
            return
        if not messagebox.askyesno("App update", f"Download and install Node Control build {update[0]}?"):
            return
        def download():
            staged = stage_update(self.app_token, update[2])
            self.root.after(0, lambda: self.apply_update(staged))
            return "Verified update downloaded."
        self.root.after(100, lambda: self.run(download))

    def apply_update(self, staged):
        # External PowerShell waits for the running executable to exit.
        script = r"""param([int]$AppPid,[string]$Target,[string]$Staged)
$ErrorActionPreference = "Stop"
Wait-Process -Id $AppPid -Timeout 60 -ErrorAction SilentlyContinue
$Backup = $Target + ".bak"
try {
  [IO.File]::Replace($Staged,$Target,$Backup)
  Start-Process -FilePath $Target
} catch {
  if (!(Test-Path -LiteralPath $Target) -and (Test-Path -LiteralPath $Backup)) { Move-Item -LiteralPath $Backup -Destination $Target }
  Add-Content -LiteralPath ($Target + ".update.log") -Value $_.Exception.Message
}
"""
        fd, name = tempfile.mkstemp(suffix=".ps1")
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(script)
        subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", name, str(os.getpid()), sys.executable, str(staged)], creationflags=subprocess.CREATE_NO_WINDOW)
        self.root.destroy()

    def append_log(self, line):
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def run(self, job):
        for button in self.buttons:
            button.configure(state="disabled")
        self.status.set("Working...")
        self.progress.start(12)
        def worker():
            try:
                result = job()
                self.root.after(0, lambda: self.finish(result))
            except Exception as exc:
                msg = str(exc)
                self.root.after(0, lambda: self.finish("Failed: " + msg[:300]))
        threading.Thread(target=worker, daemon=True).start()

    def finish(self, result):
        self.progress.stop()
        self.status.set(result)
        self.append_log(result)
        for button in self.buttons:
            button.configure(state="normal")

    def detect(self):
        data = json.loads(cli("board", "list", "--format", "json"))
        ports = [p["port"]["address"] for p in data.get("detected_ports", [])
                 if p["port"].get("protocol") == "serial"]
        self.root.after(0, lambda: self.ports.configure(values=ports))
        return "Select the confirmed Node USB port." if ports else "No serial ports found."

    def connect_github(self):
        if not self.token:
            token = simpledialog.askstring("GitHub connection", "Enter a read-only GitHub token with access to Desk-buddy-:", show="*", parent=self.root)
            if not token:
                return
            self.token = token.strip()
        self.run(self.check)

    def check(self):
        try:
            sha, message = latest_commit(self.token)
        except HTTPError as exc:
            if exc.code in (401, 403, 404):
                self.token = ""
                return "GitHub access denied. Check token permissions and repository access, then reconnect."
            raise
        return "Latest RITIK commit: " + sha + " — " + message

    def select(self):
        path = filedialog.askdirectory(title="Select arduino/DeskBuddy")
        if path:
            selected = Path(path)
            if (selected / "arduino" / "DeskBuddy" / "DeskBuddy.ino").is_file():
                selected = selected / "arduino" / "DeskBuddy"
            if not (selected / "DeskBuddy.ino").is_file():
                messagebox.showerror("Invalid sketch", "Select the Desk-buddy repository or arduino/DeskBuddy folder.")
                return
            self.sketch.set(str(selected))
            self.status.set(str(selected))

    def install(self):
        port, sketch = self.port.get(), self.sketch.get()
        if not port or not sketch:
            messagebox.showerror("Node Control", "Select the Node port and local sketch first.")
            return
        if not messagebox.askyesno("Confirm USB update",
                "Compile the selected local sketch and flash " + port +
                "? Confirm this is your PC GLYPH ESP32-S3."):
            return
        def update():
            for stage, args in [("Compiling firmware", ["compile", "--fqbn", "esp32:esp32:esp32s3", "--build-property", "upload.maximum_size=3080192", "--verbose", sketch]), ("Uploading firmware", ["upload", "--fqbn", "esp32:esp32:esp32s3", "--port", port, "--verbose", sketch])]:
                self.root.after(0, lambda s=stage: self.status.set(s + "..."))
                with subprocess.Popen(["arduino-cli", *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", creationflags=subprocess.CREATE_NO_WINDOW) as process:
                    for line in process.stdout:
                        self.root.after(0, lambda s=line.rstrip(): self.append_log(s))
                    if process.wait():
                        raise RuntimeError(stage + " failed. See activity log.")
            return "USB upload completed. Check the OLED and serial output."
        self.run(update)

if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
