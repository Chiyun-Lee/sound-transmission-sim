"""Tkinter sandbox for playing with 2D sound transmission.

Run: python app.py
Move the source/observer by dragging them. Click-drag on empty canvas to draw a
wall of the selected thickness. Press Simulate to emit sound and see which ray
endpoints the observer can hear (clear line-of-sight).
"""

import tkinter as tk

import numpy as np
from PIL import Image, ImageTk

import geometry

CANVAS_W, CANVAS_H = 900, 650
HANDLE_R = 9          # drawn radius of source/observer dots
GRAB_R = 14           # click tolerance for grabbing a handle

GRID_SCALE = 2          # downsample factor for the KDE density grid
CLOUD_MAX_OPACITY = 200  # alpha of the densest part of the cloud (0-255)

DEFAULT_SOURCE = (300, 325)
DEFAULT_OBSERVER = (600, 325)

# Per-category line width (visual cue only) and slider colour.
CATEGORIES = ["low", "med", "high"]
WALL_WIDTH = {"low": 2, "med": 5, "high": 9}
WALL_COLOR = "#444444"


class SandboxApp:
    def __init__(self, root):
        self.root = root
        root.title("Sound Transmission Sandbox")

        self.source = list(DEFAULT_SOURCE)
        self.observer = list(DEFAULT_OBSERVER)
        self.walls = []  # list[geometry.Wall]

        # Drag state.
        self._dragging = None      # "source" | "observer" | None
        self._wall_start = None    # (x, y) while drawing a wall
        self._preview_id = None
        self._cloud_photo = None   # keep a reference so the cloud image isn't GC'd

        self._build_layout()
        self._redraw_scene()

    # ---- layout ----------------------------------------------------------
    def _build_layout(self):
        self.canvas = tk.Canvas(
            self.root, width=CANVAS_W, height=CANVAS_H, bg="white", highlightthickness=0
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)

        panel = tk.Frame(self.root, padx=12, pady=12)
        panel.grid(row=0, column=1, sticky="ns")

        self.density = self._add_slider(panel, "Ray density (points)", 50, 2000, 600)
        self.radius = self._add_slider(panel, "Source radius (px)", 50, 600, 300)

        tk.Label(panel, text="Wall dampening (px lost per crossing)").pack(
            anchor="w", pady=(12, 0)
        )
        self.penalty = {
            "low": self._add_slider(panel, "  low", 0, 600, 60),
            "med": self._add_slider(panel, "  med", 0, 600, 180),
            "high": self._add_slider(panel, "  high", 0, 600, 600),
        }

        tk.Label(panel, text="Cloud (KDE over red dots)").pack(anchor="w", pady=(12, 0))
        self.k = self._add_slider(panel, "  red dot K (% source→endpoint)", 5, 100, 75)
        self.bandwidth = self._add_slider(panel, "  bandwidth (px)", 5, 150, 40)
        self.threshold = self._add_slider(panel, "  density threshold (%)", 0, 100, 15)

        tk.Label(panel, text="Draw wall of thickness:").pack(anchor="w", pady=(12, 0))
        self.category = tk.StringVar(value="low")
        for cat in CATEGORIES:
            tk.Radiobutton(panel, text=cat, value=cat, variable=self.category).pack(
                anchor="w"
            )

        tk.Button(panel, text="Simulate", command=self._simulate).pack(
            fill="x", pady=(16, 4)
        )
        tk.Button(panel, text="Refresh", command=self._refresh).pack(fill="x")

        tk.Label(
            panel,
            justify="left",
            fg="#666",
            font=("TkDefaultFont", 9),
            text=(
                "Drag S / O. Click-drag canvas to draw a wall.\n"
                "Yellow = heard · red = source estimate."
            ),
        ).pack(anchor="w", pady=(10, 0))

    def _add_slider(self, parent, label, lo, hi, init):
        var = tk.IntVar(value=init)
        tk.Scale(
            parent, from_=lo, to=hi, orient="horizontal", variable=var, length=220,
            label=label, width=11, font=("TkDefaultFont", 9),
        ).pack(anchor="w")
        return var

    # ---- mouse handling --------------------------------------------------
    def _on_press(self, event):
        p = (event.x, event.y)
        if _near(p, self.source, GRAB_R):
            self._dragging = "source"
        elif _near(p, self.observer, GRAB_R):
            self._dragging = "observer"
        else:
            self._wall_start = p

    def _on_drag(self, event):
        if self._dragging == "source":
            self.source = [event.x, event.y]
            self._redraw_scene()
        elif self._dragging == "observer":
            self.observer = [event.x, event.y]
            self._redraw_scene()
        elif self._wall_start is not None:
            if self._preview_id is not None:
                self.canvas.delete(self._preview_id)
            cat = self.category.get()
            self._preview_id = self.canvas.create_line(
                *self._wall_start, event.x, event.y,
                fill="#999999", width=WALL_WIDTH[cat], dash=(4, 3),
            )

    def _on_release(self, event):
        if self._wall_start is not None:
            start = self._wall_start
            end = (event.x, event.y)
            if _dist(start, end) >= 3:  # ignore stray clicks
                self.walls.append((start, end, self.category.get()))
            self._wall_start = None
            if self._preview_id is not None:
                self.canvas.delete(self._preview_id)
                self._preview_id = None
            self._redraw_scene()
        self._dragging = None

    # ---- actions ---------------------------------------------------------
    def _simulate(self):
        points = geometry.sunflower_points(self.density.get(), self.radius.get())
        penalties = {c: self.penalty[c].get() for c in CATEGORIES}
        endpoints = geometry.simulate(
            tuple(self.source), tuple(self.observer), self.walls, points, penalties
        )
        self._redraw_scene()
        for ep in endpoints:
            if ep.heard:
                self.canvas.create_oval(
                    ep.x - 2.5, ep.y - 2.5, ep.x + 2.5, ep.y + 2.5,
                    fill="#ffd400", outline="", tags="sound",
                )
            else:
                self.canvas.create_oval(
                    ep.x - 1, ep.y - 1, ep.x + 1, ep.y + 1,
                    fill="#e0e0e0", outline="", tags="sound",
                )

        # Red dots: fraction K along source -> each heard endpoint.
        sx, sy = self.source
        k = self.k.get() / 100.0
        red_points = [
            (sx + k * (ep.x - sx), sy + k * (ep.y - sy)) for ep in endpoints if ep.heard
        ]

        # KDE cloud over the red dots (drawn beneath the red dots themselves).
        cloud = _compute_cloud_image(
            red_points, CANVAS_W, CANVAS_H,
            self.bandwidth.get(), self.threshold.get() / 100.0,
        )
        if cloud is not None:
            self._cloud_photo = ImageTk.PhotoImage(cloud)
            self.canvas.create_image(0, 0, anchor="nw", image=self._cloud_photo, tags="cloud")
        else:
            self._cloud_photo = None

        for x, y in red_points:
            self.canvas.create_oval(
                x - 2, y - 2, x + 2, y + 2, fill="#cc0000", outline="", tags="red"
            )

        # Keep handles on top of everything.
        self.canvas.tag_raise("handle")

    def _refresh(self):
        self.walls = []
        self.source = list(DEFAULT_SOURCE)
        self.observer = list(DEFAULT_OBSERVER)
        self._redraw_scene()

    # ---- drawing ---------------------------------------------------------
    def _redraw_scene(self):
        """Redraw walls + handles (clears any prior sound/cloud/red overlays)."""
        self.canvas.delete("sound")
        self.canvas.delete("cloud")
        self.canvas.delete("red")
        self.canvas.delete("scene")
        for (x1, y1), (x2, y2), cat in self.walls:
            self.canvas.create_line(
                x1, y1, x2, y2, fill=WALL_COLOR, width=WALL_WIDTH[cat], tags="scene"
            )
        self._draw_handle(self.source, "#2ecc40", "S")
        self._draw_handle(self.observer, "#0074d9", "O")

    def _draw_handle(self, pos, color, label):
        x, y = pos
        self.canvas.create_oval(
            x - HANDLE_R, y - HANDLE_R, x + HANDLE_R, y + HANDLE_R,
            fill=color, outline="black", tags=("scene", "handle"),
        )
        self.canvas.create_text(
            x, y, text=label, fill="white", tags=("scene", "handle")
        )


def _gaussian_blur(arr, sigma):
    """Separable Gaussian blur of a 2D float array (KDE kernel).

    Convolves each axis and crops back to the input length, so the output shape
    always matches `arr` even when the kernel is wider than a grid dimension.
    """
    radius = max(1, int(3 * sigma))
    xs = np.arange(-radius, radius + 1)
    kernel = np.exp(-(xs ** 2) / (2.0 * sigma * sigma))
    kernel /= kernel.sum()

    def conv1d(line):
        full = np.convolve(line, kernel, mode="full")
        return full[radius:radius + len(line)]

    out = np.apply_along_axis(conv1d, 1, arr)
    out = np.apply_along_axis(conv1d, 0, out)
    return out


def _compute_cloud_image(points, width, height, bandwidth, threshold_frac):
    """Gaussian KDE over `points`, returned as a full-size red RGBA cloud image.

    Points are binned onto a downsampled grid, blurred by a Gaussian of the given
    bandwidth (KDE kernel), normalised, thresholded, then mapped to a red overlay
    whose alpha scales with density. Returns None if there is nothing to draw.
    """
    if not points:
        return None
    gw, gh = width // GRID_SCALE, height // GRID_SCALE
    grid = np.zeros((gh, gw), dtype=np.float32)
    for x, y in points:
        gx, gy = int(x // GRID_SCALE), int(y // GRID_SCALE)
        if 0 <= gx < gw and 0 <= gy < gh:
            grid[gy, gx] += 1.0

    dens = _gaussian_blur(grid, max(0.5, bandwidth / GRID_SCALE))
    dmax = float(dens.max())
    if dmax <= 0.0:
        return None

    norm = dens / dmax
    norm[norm < threshold_frac] = 0.0
    rgba = np.zeros((gh, gw, 4), dtype=np.uint8)
    rgba[..., 0] = 255  # red
    rgba[..., 3] = (norm * CLOUD_MAX_OPACITY).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA").resize((width, height), Image.BILINEAR)


def _dist(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def _near(p, handle, r):
    return _dist(p, handle) <= r


if __name__ == "__main__":
    root = tk.Tk()
    SandboxApp(root)
    root.mainloop()
