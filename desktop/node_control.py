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
import customtkinter as ct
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
        root.title("Node Control")
        root.geometry("1080x720")
        root.minsize(860, 640)
        self.token = ""
        self.app_token = os.environ.get("NODE_CONTROL_TOKEN", "")
        self.status = tk.StringVar(value="Connect your Node to get started.")
        self.port = tk.StringVar()
        self.sketch = tk.StringVar()
        self.buttons = []
        root.grid_columnconfigure(1, weight=1)
        root.grid_rowconfigure(0, weight=1)
        sidebar = ct.CTkFrame(root, width=210, corner_radius=0, fg_color="#101619")
        sidebar.grid(row=0, column=0, sticky="ns")
        sidebar.grid_propagate(False)
        ct.CTkLabel(sidebar, text="node.", font=("Segoe UI", 34, "bold"), text_color="#d2ff72").pack(anchor="w", padx=24, pady=(30, 0))
        ct.CTkLabel(sidebar, text="CONTROL STUDIO", text_color="#81928d", font=("Segoe UI", 11)).pack(anchor="w", padx=24, pady=(0, 35))
        main = ct.CTkFrame(root, fg_color="#0b1013", corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        self.pages = {}
        def page(name, subtitle):
            p = ct.CTkFrame(main, fg_color="transparent")
            self.pages[name] = p
            ct.CTkLabel(p, text=name, font=("Segoe UI", 30, "bold")).pack(anchor="w", pady=(0, 2))
            ct.CTkLabel(p, text=subtitle, text_color="#91a7a0").pack(anchor="w", pady=(0, 24))
            return p
        def show(name):
            for p in self.pages.values():
                p.pack_forget()
            self.pages[name].pack(fill="both", expand=True, padx=32, pady=28)
            for key, button in nav.items():
                button.configure(fg_color="#25352d" if key == name else "transparent")
        def card(parent, title, subtitle):
            p = ct.CTkFrame(parent, fg_color="#151e22", corner_radius=18, border_width=1, border_color="#263438")
            p.pack(fill="x", pady=(0, 14))
            ct.CTkLabel(p, text=title, font=("Segoe UI", 19, "bold")).pack(anchor="w", padx=22, pady=(18, 2))
            ct.CTkLabel(p, text=subtitle, text_color="#91a7a0", wraplength=480, justify="left").pack(anchor="w", padx=22, pady=(0, 12))
            return p
        def action(parent, label, callback):
            button = ct.CTkButton(parent, text=label, command=callback, height=38, corner_radius=9, fg_color="#d2ff72", hover_color="#b5e45e", text_color="#101910", font=("Segoe UI", 13, "bold"))
            button.pack(anchor="w", padx=22, pady=(0, 12))
            self.buttons.append(button)
        dashboard = page("Overview", "Your desk companion, in one place.")
        device = card(dashboard, "Your Node", "ESP32-S3  /  USB connection")
        self.ports = ct.CTkComboBox(device, variable=self.port, values=[], state="readonly", width=230)
        self.ports.pack(anchor="w", padx=22, pady=(0, 12))
        action(device, "Scan USB ports", lambda: self.run(self.detect))
        activity = card(dashboard, "Current activity", "Live operation status")
        ct.CTkLabel(activity, textvariable=self.status, wraplength=480, justify="left").pack(anchor="w", padx=22)
        self.progress = ct.CTkProgressBar(activity, mode="indeterminate", progress_color="#d2ff72", fg_color="#293936", height=8)
        self.progress.pack(fill="x", padx=22, pady=(12, 22))
        self.progress.set(0)
        firmware = page("Firmware", "Manage Desk Buddy software over USB.")
        panel = card(firmware, "RITIK channel", "Check the latest source, select your local project and install firmware.")
        action(panel, "Check GitHub firmware", self.connect_github)
        action(panel, "Select local source", self.select)
        action(panel, "Compile and install", self.install)
        updates = page("Updates", "Keep Node Control current.")
        panel = card(updates, f"Preview build {BUILD:03d}", "Check for a newer Windows application release.")
        action(panel, "Check for app updates", self.app_updates)
        logs = page("Activity", "Live build and device diagnostics.")
        self.log = ct.CTkTextbox(logs, fg_color="#080d10", text_color="#b9d1c8", font=("Consolas", 12), wrap="word", state="disabled", corner_radius=12)
        self.log.pack(fill="both", expand=True)
        nav = {}
        for name in self.pages:
            button = ct.CTkButton(sidebar, text=name, anchor="w", height=42, corner_radius=9, fg_color="transparent", hover_color="#25352d", text_color="#e0eae5", command=lambda n=name: show(n))
            button.pack(fill="x", padx=14, pady=3)
            nav[name] = button
        ct.CTkLabel(sidebar, text=f"PREVIEW {BUILD:03d}", text_color="#81928d").pack(side="bottom", pady=24)
        show("Overview")
        self.show_page = show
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
        self.show_page("Overview")
        self.status.set("Working...")
        self.progress.start()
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
        self.progress.set(0)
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
    ct.set_appearance_mode("dark")
    root = ct.CTk()
    App(root)
    root.mainloop()
