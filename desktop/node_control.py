"""Node Control desktop prototype: explicit USB updates, no network flashing."""
import json
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from tkinter import simpledialog

REPO = "Ritikreal/Desk-buddy-"
API = "https://api.github.com/repos/" + REPO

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
        self.status = tk.StringVar(value="Connect Node using USB.")
        self.port = tk.StringVar()
        self.sketch = tk.StringVar()
        frame = ttk.Frame(root, padding=32)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="NODE CONTROL", font=("Segoe UI", 28, "bold"), foreground="#d2ff72").pack(anchor="w")
        ttk.Label(frame, textvariable=self.status, wraplength=500).pack(anchor="w", pady=12)
        ttk.Label(frame, text="DEVICE MANAGEMENT  /  USB", foreground="#91a7a0").pack(anchor="w", pady=(16, 8))
        self.ports = ttk.Combobox(frame, textvariable=self.port, state="readonly")
        self.ports.pack(fill="x")
        self.buttons = []
        for label, action in [
            ("Detect USB ports", lambda: self.run(self.detect)),
            ("Connect GitHub / check firmware", self.connect_github),
            ("Select local DeskBuddy sketch", self.select),
            ("Compile and install over USB", self.install),
        ]:
            button = ttk.Button(frame, text=label, command=action)
            button.pack(fill="x", pady=4)
            self.buttons.append(button)

    def run(self, job):
        for button in self.buttons:
            button.configure(state="disabled")
        self.status.set("Working...")
        def worker():
            try:
                result = job()
                self.root.after(0, lambda: self.finish(result))
            except Exception as exc:
                msg = str(exc)
                self.root.after(0, lambda: self.finish("Failed: " + msg[:300]))
        threading.Thread(target=worker, daemon=True).start()

    def finish(self, result):
        self.status.set(result)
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
            self.sketch.set(path)
            self.status.set(path)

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
            cli("compile", "--fqbn", "esp32:esp32:esp32s3", sketch)
            cli("upload", "--fqbn", "esp32:esp32:esp32s3", "--port", port, sketch)
            return "USB upload completed. Check the OLED and serial output."
        self.run(update)

if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
