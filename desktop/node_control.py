"""Node Control desktop prototype: explicit USB updates, no network flashing."""
import json
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from urllib.request import Request, urlopen

REPO = "Ritikreal/Desk-buddy-"
API = "https://api.github.com/repos/" + REPO

def latest_commit():
    request = Request(API + "/commits/RITIK", headers={"User-Agent": "Node-Control"})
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
        root.geometry("560x340")
        self.status = tk.StringVar(value="Connect Node using USB.")
        self.port = tk.StringVar()
        self.sketch = tk.StringVar()
        frame = ttk.Frame(root, padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="NODE CONTROL", font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ttk.Label(frame, textvariable=self.status, wraplength=500).pack(anchor="w", pady=12)
        self.ports = ttk.Combobox(frame, textvariable=self.port, state="readonly")
        self.ports.pack(fill="x")
        self.buttons = []
        for label, action in [
            ("Detect USB ports", lambda: self.run(self.detect)),
            ("Check GitHub RITIK", lambda: self.run(self.check)),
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

    def check(self):
        sha, message = latest_commit()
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
