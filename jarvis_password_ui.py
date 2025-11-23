import tkinter as tk
from tkinter import ttk
import os
import sys
import threading
import math
import random
import time
import pyttsx3
import pygame
import subprocess

# ------------------------------
# Configuration
# ------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
AGENT_PATH = os.path.join(BASE_DIR, "agent.py")         # adjust if agent.py elsewhere
BOOT_SOUND = os.path.join(BASE_DIR, "mixkit-sci-fi-confirmation-914.wav")
CLICK_SOUND = os.path.join(BASE_DIR, "mixkit-sci-fi-click-900.wav")

VALID_PASSWORDS = ["Radha", "radha", "Nexon", "senpai@123"]
MAX_TRIALS = 3

# Colors (teal/blue Marvel-ish)
BG = "#05080a"
TEAL = "#00f0ea"
AQUA = "#00d4ff"
ACCENT = "#ffb27a"
WHITE = "#dfefff"
DANGER = "#ff4b4b"

WIDTH, HEIGHT = 900, 480
FPS = 60

# ------------------------------
# Sound (pygame mixer)
# ------------------------------
pygame.mixer.init()
boot_sound = None
click_sound = None
try:
    if os.path.exists(BOOT_SOUND):
        boot_sound = pygame.mixer.Sound(BOOT_SOUND)
    if os.path.exists(CLICK_SOUND):
        click_sound = pygame.mixer.Sound(CLICK_SOUND)
except Exception as e:
    print("Audio load error:", e)

def play_once(sound):
    if not sound:
        return
    try:
        sound.stop()
        sound.play(loops=0)   # play once
    except Exception:
        pass

# ------------------------------
# Voice
# ------------------------------
engine = pyttsx3.init()
engine.setProperty("rate", 155)
def speak_async(text):
    def _s():
        engine.say(text)
        engine.runAndWait()
    threading.Thread(target=_s, daemon=True).start()

# ------------------------------
# HUD Application
# ------------------------------
class JarvisHUD(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("JARVIS Secure Login")
        self.geometry(f"{WIDTH}x{HEIGHT}")
        self.configure(bg=BG)
        self.resizable(False, False)

        # Canvas (fast)
        self.canvas = tk.Canvas(self, width=WIDTH, height=HEIGHT, bg=BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # password state
        self.attempts = 0
        self.locked = False

        # UI elements coords (center)
        self.box_w, self.box_h = 560, 64
        self.box_x = (WIDTH - self.box_w) // 2
        self.box_y = HEIGHT//2 - 10

        # Entry widget placed on top of canvas (transparent bg simulated)
        self.entry_var = tk.StringVar()
        self.entry = tk.Entry(self, textvariable=self.entry_var, show="*", font=("Orbitron", 20),
                              fg=TEAL, bg="#001018", insertbackground=TEAL, bd=0, justify="center")
        # place using place() to keep it over canvas
        self.entry.place(x=self.box_x+12, y=self.box_y+12, width=self.box_w-24, height=self.box_h-24)

        # Button
        self.login_btn = tk.Button(self, text="ENTER", command=self.on_submit,
                                   bg=TEAL, fg="#001018", bd=0, font=("Orbitron", 12, "bold"),
                                   activebackground=AQUA)
        self.login_btn.place(x=self.box_x + self.box_w + 10, y=self.box_y + self.box_h/4, width=90, height=self.box_h/2)

        # small hint text
        self.hint = self.canvas.create_text(WIDTH//2, self.box_y - 40, text="PLEASE IDENTIFY YOURSELF",
                                            fill=TEAL, font=("Orbitron", 18), anchor="s")

        # animation state
        self.angle = 0.0
        self.rings = [
            {"r": 90, "speed": 0.6, "w": 3},
            {"r": 140, "speed": -0.4, "w": 2},
            {"r": 200, "speed": 0.25, "w": 1.5}
        ]
        self.particles = []
        self.last_time = time.time()
        self.scan_progress = 0.0
        self.scanning = False

        # start loop
        self.running = True
        self.loop()

    def draw_glow_box(self):
        # outer neon stroke
        x, y, w, h = self.box_x, self.box_y, self.box_w, self.box_h
        # thin border
        self.canvas.create_rectangle(x, y, x+w, y+h, outline="#00333a", width=2)
        # glowing rounded rect simulated by many outlines
        steps = 6
        for i in range(steps):
            alpha = int(120 - i * 16)
            col = TEAL
            width = 1 + (steps - i) * 0.6
            self.canvas.create_rectangle(x- i, y- i, x+w + i, y+h + i, outline=col, width=width)

        # inner subtle fill
        self.canvas.create_rectangle(x+6, y+6, x+w-6, y+h-6, fill="#001016", outline="")

    def draw_scan_lines(self, t):
        # moving horizontal scan line inside input
        x, y, w, h = self.box_x+8, self.box_y+8, self.box_w-16, self.box_h-16
        offset = (t * 180) % (h*2)
        for i in range(-1, 3):
            yy = y + (offset/2) - (i*20)
            self.canvas.create_line(x, yy, x+w, yy, fill="#003b3f", width=1)

        # vignette small vertical shimmer
        shimmer = (math.sin(t*3)+1)/2
        sx = x + shimmer * w
        self.canvas.create_line(sx, y, sx, y+h, fill=AQUA, width=1, stipple="gray50")

    def draw_rings(self):
        cx, cy = WIDTH//2, HEIGHT//2 - 60
        for ring in self.rings:
            ring["r"] += 0  # radius static for visual
            ring_ang = self.angle * ring["speed"]
            # compute 6 arc segments rotating
            for k in range(6):
                start = (ring_ang + k*60) % 360
                # dynamic width + alpha
                w = ring["w"]
                self.canvas.create_arc(cx-ring["r"], cy-ring["r"], cx+ring["r"], cy+ring["r"],
                                       start=start, extent=20, style="arc", outline=TEAL, width=w)

    def draw_arc_reactor(self):
        # complex arc-reactor style shape (multiple rotated triangles + inner ring)
        cx, cy = WIDTH//2, HEIGHT//2 - 60
        outer = 70
        # rotating blades
        blades = 8
        for i in range(blades):
            ang = math.radians(self.angle*2 + (360/blades)*i)
            x1 = cx + math.cos(ang) * (outer + 6)
            y1 = cy + math.sin(ang) * (outer + 6)
            x2 = cx + math.cos(ang + 0.3) * (outer - 12)
            y2 = cy + math.sin(ang + 0.3) * (outer - 12)
            x3 = cx + math.cos(ang - 0.3) * (outer - 12)
            y3 = cy + math.sin(ang - 0.3) * (outer - 12)
            self.canvas.create_polygon(cx,cy, x2,y2, x1,y1, x3,y3,
                                       outline="", fill="#002a2f", stipple="", smooth=True)
            # small bright edge
            self.canvas.create_line(cx,cy, x1,y1, fill=AQUA, width=1)

        # inner rings
        for r in [22, 34, 50]:
            self.canvas.create_oval(cx-r, cy-r, cx+r, cy+r, outline=TEAL, width=1.5)

        # pulse core
        pulse = 6 + (math.sin(self.angle*1.8)+1)*3
        self.canvas.create_oval(cx-pulse, cy-pulse, cx+pulse, cy+pulse, fill=AQUA, outline="")

    def spawn_particle(self):
        cx, cy = WIDTH//2, HEIGHT//2 - 60
        ang = random.uniform(0, math.pi*2)
        speed = random.uniform(0.7, 3.0)
        self.particles.append({
            "x": cx, "y": cy,
            "vx": math.cos(ang)*speed, "vy": math.sin(ang)*speed,
            "life": random.uniform(0.5, 1.4),
            "t": 0
        })

    def update_particles(self, dt):
        alive = []
        for p in self.particles:
            p["t"] += dt
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            alpha = max(0, 1 - p["t"]/p["life"])
            r = 1 + (1 - alpha) * 3
            col = AQUA if random.random() > 0.3 else TEAL
            self.canvas.create_oval(p["x"]-r, p["y"]-r, p["x"]+r, p["y"]+r,
                                    fill=col, outline="")
            if p["t"] < p["life"]:
                alive.append(p)
        self.particles = alive

    def draw_scan_progress_bar(self):
        # tiny progress bar below the input that fills while scanning
        if not self.scanning:
            return
        x = self.box_x
        w = self.box_w
        y = self.box_y + self.box_h + 12
        self.scan_progress = min(1.0, self.scan_progress + 0.6/FPS)
        self.canvas.create_rectangle(x, y, x + w, y+6, fill="#002026", outline="")
        self.canvas.create_rectangle(x, y, x + int(w*self.scan_progress), y+6, fill=TEAL, outline="")

    def start_scanning_sequence(self):
        # called on successful password submit to show boot hologram
        if self.locked:
            return
        self.scanning = True
        self.scan_progress = 0.0
        # play boot sound once
        play_once(boot_sound)
        speak_async("Password Accepted. Initializing systems. Welcome Harshit.")
        # after progress completes -> launch agent
        def wait_and_launch():
            # wait for progress to fill up (approx)
            while self.scan_progress < 1.0 and not self.locked:
                time.sleep(0.05)
            # small final flash
            for i in range(3):
                self.canvas.after(0, lambda: None)
                time.sleep(0.08)
            # Launch agent (console mode)
            if os.path.exists(AGENT_PATH):
                # Use sys.executable, pass "console" argument if desired
                subprocess.Popen([sys.executable, AGENT_PATH, "console"], cwd=BASE_DIR)
            else:
                speak_async("Agent file not found.")
            # close UI
            self.running = False
            self.after(300, self.destroy)

        threading.Thread(target=wait_and_launch, daemon=True).start()

    def on_submit(self):
        if self.locked:
            return
        pwd = self.entry_var.get().strip()
        # play click once
        play_once(click_sound)
        if pwd in VALID_PASSWORDS:
            # disable inputs
            self.entry.configure(state="disabled")
            self.login_btn.configure(state="disabled")
            self.start_scanning_sequence()
        else:
            self.attempts += 1
            left = MAX_TRIALS - self.attempts
            # shake and speak
            self.shake()
            speak_async(f"Incorrect password. {left} attempts left." if left>0 else "You have entered wrong password three times. Bye bye.")
            if left <= 0:
                self.locked = True
                # final audio & close
                play_once(click_sound)
                self.after(1200, self.destroy)

    def shake(self):
        # window shake
        x = self.winfo_x()
        y = self.winfo_y()
        for i in range(6):
            offset = (-1)**i * 12
            self.geometry(f"+{x+offset}+{y}")
            self.update()
            time.sleep(0.03)
        self.geometry(f"+{x}+{y}")

    def loop(self):
        # main animation loop using after (non-blocking)
        if not self.running:
            return
        self.canvas.delete("all")
        now = time.time()
        dt = now - self.last_time
        self.last_time = now
        t = now

        # background subtle grid stripes (non full grid to keep fast)
        for i in range(0, WIDTH, 40):
            col = "#001318" if (i//40) % 2 == 0 else "#00121a"
            self.canvas.create_rectangle(i, 0, i+20, HEIGHT, fill=col, outline="")

        # central arc reactor + rings + particles
        self.angle += 60 * dt  # degrees per second ~60
        self.draw_rings()
        self.draw_arc_reactor()

        # spawn small particles occasionally
        if random.random() < 0.08:
            self.spawn_particle()
        self.update_particles(dt)

        # draw the password glowing input box (top)
        self.draw_glow_box()
        self.draw_scan_lines(t)

        # draw progress if scanning
        self.draw_scan_progress_bar()

        # label / face mask intro (small)
        self.canvas.create_text(WIDTH//2, 80, text="WELCOME, HARSHIT", fill=TEAL, font=("Orbitron", 22))

        # small floating icons / hologram ticker
        if int(t) % 2 == 0:
            self.canvas.create_text(40, HEIGHT-20, text="IRON-MAN HUD PACK", fill="#004d46", font=("Arial", 10), anchor="w")

        # schedule next frame
        self.after(int(1000/FPS), self.loop)

# ------------------------------
# Run app
# ------------------------------
if __name__ == "__main__":
    app = JarvisHUD()
    # Focus entry so user can type immediately
    app.entry.focus_set()
    app.mainloop()
