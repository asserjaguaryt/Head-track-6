import json, math, os, socket, struct, sys, threading, time, traceback
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision

APP_DIR = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
RES_DIR = getattr(sys, "_MEIPASS", APP_DIR)
CFG = os.path.join(APP_DIR, "config.json")
AXES = ["x", "y", "z", "yaw", "pitch", "roll"]
DEFAULTS = {"camera": 0, "host": "127.0.0.1", "port": 4242, "smoothing": 0.6,
            "sensitivity": 1.0, "invert": {a: False for a in AXES}}

def make_detector():
    # Load as bytes so non-English folder names work.
    with open(os.path.join(RES_DIR, "face_landmarker.task"), "rb") as f:
        model = f.read()
    return vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=mpt.BaseOptions(model_asset_buffer=model),
        running_mode=vision.RunningMode.VIDEO, num_faces=1,
        output_facial_transformation_matrixes=True))

def open_camera(index):
    for api in (cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY):
        cap = cv2.VideoCapture(index, api)
        if cap.isOpened() and cap.read()[0]:
            return cap
        cap.release()
    raise RuntimeError("Camera could not be opened. Close other apps using it, try another "
                       "camera number, and allow desktop apps in Windows camera privacy settings.")

def pose(m, ref):
    r = ref[:3, :3].T @ m[:3, :3]
    t = m[:3, 3] - ref[:3, 3]
    yaw = math.atan2(r[0, 2], r[2, 2])
    pitch = math.asin(max(-1.0, min(1.0, -r[1, 2])))
    roll = math.atan2(r[1, 0], r[1, 1])
    return np.array([*t, math.degrees(yaw), math.degrees(pitch), math.degrees(roll)])

class Tracker(threading.Thread):
    def __init__(self, cfg):
        super().__init__(daemon=True)
        self.cfg, self.stop_flag, self.recenter = cfg, threading.Event(), True
        self.frame, self.status = None, "Starting..."

    def run(self):
        cap = None
        try:
            with make_detector() as det, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                cap = open_camera(self.cfg["camera"])
                ref, smooth, last = None, np.zeros(6), 0
                while not self.stop_flag.is_set():
                    ok, frame = cap.read()
                    if not ok:
                        raise RuntimeError("Camera stopped sending frames.")
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    last = max(last + 1, int(time.monotonic() * 1000))
                    res = det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), last)
                    if res.facial_transformation_matrixes:
                        m = np.array(res.facial_transformation_matrixes[0])
                        if ref is None or self.recenter:
                            ref, smooth, self.recenter = m, np.zeros(6), False
                        a = 1.0 - self.cfg["smoothing"]
                        smooth += a * (pose(m, ref) - smooth)
                        out = [float(v) * self.cfg["sensitivity"] * (-1 if self.cfg["invert"][n] else 1)
                               for n, v in zip(AXES, smooth)]
                        sock.sendto(struct.pack("<6d", *out), (self.cfg["host"], self.cfg["port"]))
                        self.status = "Tracking  yaw %.0f  pitch %.0f  roll %.0f" % tuple(out[3:])
                    else:
                        self.status = "No face detected"
                    self.frame = cv2.resize(cv2.flip(rgb, 1), (400, 300))
        except Exception as e:
            self.status = "Error: %s" % e
        finally:
            if cap:
                cap.release()

def gui():
    import tkinter as tk
    from tkinter import ttk
    from PIL import Image, ImageTk
    cfg = json.loads(json.dumps(DEFAULTS))
    try:
        with open(CFG) as f:
            cfg.update(json.load(f))
    except (OSError, ValueError):
        pass
    root = tk.Tk()
    root.title("HeadTracker")
    try:
        root.iconbitmap(os.path.join(RES_DIR, "icon.ico"))
    except tk.TclError:
        pass
    preview = ttk.Label(root)
    preview.grid(row=0, column=0, columnspan=6, padx=8, pady=8)
    cam, port = tk.IntVar(value=cfg["camera"]), tk.IntVar(value=cfg["port"])
    smooth, sens = tk.DoubleVar(value=cfg["smoothing"]), tk.DoubleVar(value=cfg["sensitivity"])
    inv = {a: tk.BooleanVar(value=cfg["invert"][a]) for a in AXES}
    ttk.Label(root, text="Camera").grid(row=1, column=0)
    ttk.Spinbox(root, from_=0, to=9, textvariable=cam, width=5).grid(row=1, column=1)
    ttk.Label(root, text="UDP port").grid(row=1, column=2)
    ttk.Entry(root, textvariable=port, width=7).grid(row=1, column=3)
    for row, (name, var, lo, hi) in enumerate(
            [("Smoothing", smooth, 0, .95), ("Sensitivity", sens, .2, 3)], 2):
        ttk.Label(root, text=name).grid(row=row, column=0)
        ttk.Scale(root, from_=lo, to=hi, variable=var).grid(row=row, column=1, columnspan=5, sticky="ew", padx=8)
    ttk.Label(root, text="Invert:").grid(row=4, column=0, columnspan=6)
    for i, a in enumerate(AXES):
        ttk.Checkbutton(root, text=a, variable=inv[a]).grid(row=5, column=i)
    state = {"t": None}

    def sync():
        try:
            cfg.update(camera=cam.get(), port=max(1, min(65535, port.get())))
        except tk.TclError:
            pass
        cfg.update(smoothing=smooth.get(), sensitivity=sens.get(),
                   invert={a: v.get() for a, v in inv.items()})

    def toggle():
        t = state["t"]
        if t and t.is_alive():
            t.stop_flag.set()
            t.join(3)
        else:
            sync()
            state["t"] = Tracker(cfg)
            state["t"].start()

    def center():
        if state["t"]:
            state["t"].recenter = True

    btn = ttk.Button(root, command=toggle)
    btn.grid(row=6, column=0, columnspan=3, pady=6)
    ttk.Button(root, text="Center", command=center).grid(row=6, column=3, columnspan=3)
    status = ttk.Label(root, wraplength=400)
    status.grid(row=7, column=0, columnspan=6, pady=4)

    def tick():
        sync()
        t = state["t"]
        btn["text"] = "Stop" if t and t.is_alive() else "Start"
        if t:
            status["text"] = t.status
            if t.frame is not None:
                preview.img = ImageTk.PhotoImage(Image.fromarray(t.frame))
                preview["image"] = preview.img
        root.after(33, tick)

    def close():
        sync()
        if state["t"]:
            state["t"].stop_flag.set()
            state["t"].join(3)
        try:
            with open(CFG, "w") as f:
                json.dump(cfg, f, indent=2)
        except OSError:
            pass
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    tick()
    root.mainloop()

def selftest():
    try:
        import tkinter
        from PIL import ImageTk
        tkinter.Tcl()
        with make_detector() as det:
            det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,
                                          data=np.zeros((480, 640, 3), np.uint8)), 1)
        return 0
    except Exception:
        with open(os.path.join(APP_DIR, "selftest.log"), "w") as f:
            f.write(traceback.format_exc())
        return 1

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    gui()
