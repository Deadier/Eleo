"""Interfaces locales du simulateur, sans accès au micro ni aux GPIO."""

import os
import select
from collections import deque

from PIL import ImageEnhance


class Console:
    def __init__(self, robot):
        self.robot = robot
        self.pending = deque()
        self.buffer = b""
        print(
            "Simulation • touche, vibration, bonjour, jeu, danse, clap, arrêt, quitter", flush=True
        )

    def update(self):
        if not self.pending and select.select([0], [], [], 0)[0]:
            data = os.read(0, 4096)
            lines = (self.buffer + data).split(b"\n")
            self.buffer = lines.pop() if data else b""
            self.pending.extend(line.decode(errors="replace").strip() for line in lines if line)
            if not data:
                self.pending.append("quitter")
        if self.pending:
            text = self.pending.popleft()
            if text == "quitter":
                self.robot.running = False
            else:
                self.robot.post(text)

    def close(self):
        pass


MODE_LABELS = {
    "normal": "Normal",
    "menu": "Jeux",
    "puppet": "Marionnette",
    "parrot": "Perroquet",
    "left_right": "Gauche droite",
    "shooting": "Tir",
    "dance": "Danse",
}


class Window:
    def __init__(self, robot):
        import tkinter as tk
        from tkinter import ttk

        self.robot = robot
        self.photo = tk.PhotoImage
        try:
            self.root = root = tk.Tk()
        except tk.TclError as exc:
            raise RuntimeError("Écran indisponible, utilisez --simulate sans --window.") from exc
        root.title("Eleo · Simulation locale")
        root.protocol("WM_DELETE_WINDOW", self.quit)
        root.bind("<Escape>", lambda event: self.quit())
        panel = ttk.Frame(root, padding=16)
        panel.pack()
        self.screen = tk.Label(panel, borderwidth=0, highlightthickness=0, padx=0, pady=0)
        self.screen.pack()
        self.screen.bind("<Button-1>", lambda event: robot.post("touche", (event.x, event.y)))
        self.last = None
        self.status = ttk.Label(panel)
        self.status.pack(pady=8)
        row = ttk.Frame(panel)
        row.pack(fill="x")
        for label in ("Touche", "Vibration", "Clap", "Arrêt"):
            ttk.Button(row, text=label, command=lambda cmd=label: robot.post(cmd)).pack(
                side="left", fill="x", expand=True
            )
        ttk.Label(panel, text="Commande ou phrase à répéter").pack(anchor="w", pady=(14, 4))
        self.entry = ttk.Entry(panel)
        self.entry.pack(fill="x")
        self.entry.bind("<Return>", self.submit)
        self.entry.focus_set()
        ttk.Label(panel, text="Essaie « bonjour », « jeu » ou « danse »").pack(anchor="w", pady=5)
        self.reply = ttk.Label(panel, wraplength=320)
        self.reply.pack(anchor="w")

    def submit(self, event):
        text = self.entry.get().strip()
        if text:
            self.robot.post(text)
            self.entry.delete(0, "end")

    def quit(self):
        self.robot.running = False

    def update(self):
        robot = self.robot
        board = robot.board
        key = (board.image, board.brightness)
        if board.image is not None and (
            not self.last or self.last[0] is not board.image or self.last[1] != board.brightness
        ):
            self.last = key
            image = ImageEnhance.Brightness(board.image).enhance(board.brightness / 100)
            # Transfert RGB via le format natif de Tk, sans extension binaire ImageTk.
            header = f"P6\n{image.width} {image.height}\n255\n".encode("ascii")
            self.frame = self.photo(master=self.root, data=header + image.tobytes(), format="PPM")
            self.screen.configure(image=self.frame)
        angles = " / ".join(f"{angle}°" for angle in board.angles)
        state = "Démo" if robot.demo else "Sommeil" if robot.sleeping else MODE_LABELS[robot.mode]
        self.status.configure(text=f"{state}   ·   Servos {angles}")
        self.reply.configure(text=robot.audio.last_text)
        self.root.update()

    def close(self):
        self.root.destroy()
