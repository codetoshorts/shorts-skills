"""Shared by every tool: where things are, and how to get the free Python packages without touching the system Python."""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
W, H = 1080, 1920


def home():
    """one small folder shared by all the skills: the private Python packages live here"""
    if os.environ.get("SHORTS_SKILLS_HOME"):
        return os.path.abspath(os.path.expanduser(os.environ["SHORTS_SKILLS_HOME"]))
    if os.name == "nt":
        return os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "shorts-skills")
    return os.path.join(os.path.expanduser("~"), ".cache", "shorts-skills")


def venv_python():
    return os.path.join(home(), "venv", *(("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")))


def need(*modules):
    """if a package is missing here, start again with the private Python that setup.py made"""
    miss = []
    for m in modules:
        try:
            __import__(m)
        except ImportError:
            miss.append(m)
    if not miss:
        return
    py = venv_python()
    if os.path.exists(py) and not os.environ.get("SHORTS_SKILLS_CHILD"):
        env = dict(os.environ, SHORTS_SKILLS_CHILD="1")
        sys.exit(subprocess.run([py, os.path.abspath(sys.argv[0]), *sys.argv[1:]], env=env).returncode)
    extra = " --voice" if "faster_whisper" in miss else ""
    sys.exit(f"Missing free Python packages: {', '.join(miss)}. Run once: {os.path.basename(sys.executable)} \"{os.path.join(HERE, 'setup.py')}\"{extra}")


def ffmpeg():
    """FFMPEG, then the one on the computer, then the copy that setup.py brings with imageio-ffmpeg"""
    p = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if p:
        return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        r = subprocess.run([venv_python(), "-c", "import imageio_ffmpeg as i;print(i.get_ffmpeg_exe())"], capture_output=True, text=True) if os.path.exists(venv_python()) else None
        if r and r.returncode == 0:
            return r.stdout.strip()
    sys.exit(f"ffmpeg not found. Run once: {os.path.basename(sys.executable)} \"{os.path.join(HERE, 'setup.py')}\"")


def xy(s, n=2):
    v = [float(q) for q in s.replace(" ", "").split(",")]
    if len(v) != n:
        sys.exit(f"'{s}' must be {n} numbers with commas")
    return v


def fit(im, w=W, h=H):
    """any picture -> w x h. Same shape: scaled. Other shape: scaled to fill and cut in the middle (never stretched)"""
    from PIL import Image
    im = im.convert("RGB")
    s = max(w / im.width, h / im.height)
    cut = abs((im.width / im.height) / (w / h) - 1)
    if im.size != (w, h):
        im = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
        x, y = (im.width - w) // 2, (im.height - h) // 2
        im = im.crop((x, y, x + w, y + h))
    return im, cut


def font(name, size, weight=None):
    from PIL import ImageFont
    p = name if os.path.exists(name) else os.path.join(FONTS, name)
    if not os.path.exists(p):
        sys.exit(f"font not found: {name}")
    f = ImageFont.truetype(p, max(1, round(size)))
    if weight:
        f.set_variation_by_axes([weight if b"eight" in bytes(a["name"]) else a["default"] for a in f.get_variation_axes()])
    return f


def rgb(h):
    h = h.lstrip("#")
    if len(h) != 6:
        sys.exit(f"color '{h}' must look like #RRGGBB")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexa(c):
    return "#%02X%02X%02X" % tuple(int(round(float(v))) for v in c[:3])


def keep_old(path):
    """never write over a finished result: the old file moves to NAME_old1, NAME_old2..."""
    if os.path.exists(path):
        a, b = os.path.splitext(path)
        i = 1
        while os.path.exists(f"{a}_old{i}{b}"):
            i += 1
        os.rename(path, f"{a}_old{i}{b}")
