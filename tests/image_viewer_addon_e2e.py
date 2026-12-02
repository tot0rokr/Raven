"""Open pictures with the image-viewer addon (Viewnior) in disposable xmonad and openbox sessions: the MIME defaults,
PNG, SVG and WebP drawn at full size through xdg-open and PCManFM, and deleting from the shared ~/Downloads without a
trash. Uses a temporary HOME, so the user's real Downloads folder is never touched. The image needs the image-viewer,
files and kime (xdotool) addons."""

import json
import os
from pathlib import Path
import re
import secrets
import shlex
import struct
import subprocess
import sys
import tempfile
import time
import zlib

from files_addon_e2e import Desktop, run, select, wait_path

SOURCE = Path(__file__).resolve().parents[1]
IMAGE = os.environ.get("RAVEN_IMAGE", "raven:latest")
TIMEOUT = 120
FOLDER = "그림 폴더 with space"
WIDTH, HEIGHT = 400, 300
PICTURES = {"빨강 그림.png": (255, 0, 0), "초록 도형.svg": (0, 255, 0), "파랑 사진.webp": (0, 0, 255)}
COLOUR_TOLERANCE = 2  # librsvg draws #00ff00 as #00fe00
DELETED = "지울 그림.png"
VIEWER_TYPES = ("image/png", "image/jpeg", "image/gif", "image/webp", "image/bmp", "image/tiff", "image/svg+xml")
REQUIRED_ADDONS = {"image-viewer", "files", "kime"}


def png(rgb):
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    rows = (b"\0" + bytes(rgb) * WIDTH) * HEIGHT
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def svg(rgb):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}">'
            f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#{bytes(rgb).hex()}"/></svg>\n').encode()


def webp(rgb):
    """Lossless WebP (VP8L) of one colour: each of the five prefix codes has a single symbol, so pixels take no
    bits. Built by hand because the host and the session have no WebP encoder."""
    value = length = 0

    def put(bits, count):
        nonlocal value, length
        value |= bits << length
        length += count

    put(0x2f, 8)
    put(WIDTH - 1, 14)
    put(HEIGHT - 1, 14)
    put(0, 1 + 3)  # alpha hint, version
    put(0, 1 + 1 + 1)  # no transform, no colour cache, no meta prefix codes
    red, green, blue = rgb
    for symbol in (green, red, blue, 255, 0):  # green, red, blue, alpha, distance
        put(1, 1)  # simple code
        put(0, 1)  # one symbol
        if symbol < 2:
            put(0, 1)
            put(symbol, 1)
        else:
            put(1, 1)
            put(symbol, 8)
    data = value.to_bytes((length + 7) // 8, "little")
    chunk = b"VP8L" + struct.pack("<I", len(data)) + data + b"\0" * (len(data) % 2)
    return b"RIFF" + struct.pack("<I", 4 + len(chunk)) + b"WEBP" + chunk


def count_pixels(desktop, rgb):
    data = subprocess.run(["docker", "exec", "-u", "raven", "-e", f"DISPLAY=:{desktop.display}", desktop.container,
                           "xwd", "-root", "-silent"], capture_output=True, check=True, timeout=TIMEOUT).stdout
    header = struct.unpack(">25I", data[:100])
    width, height, step, bytes_per_line, colors = header[4], header[5], header[11] // 8, header[12], header[19]
    pixels = data[header[0] + colors * 12:]
    count = 0
    for y in range(height):
        line = pixels[y * bytes_per_line:y * bytes_per_line + width * step]
        count += sum(1 for blue, green, red in zip(line[0::step], line[1::step], line[2::step])
                     if max(abs(red - rgb[0]), abs(green - rgb[1]), abs(blue - rgb[2])) <= COLOUR_TOLERANCE)
    return count


def viewer_windows(desktop):
    return desktop.x("xdotool", "search", "--onlyvisible", "--class", "viewnior", check=False).stdout.split()


def wait_viewer_windows(desktop, count):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        windows = viewer_windows(desktop)
        if len(windows) == count:
            return windows
        time.sleep(0.3)
    raise AssertionError(f"Viewnior has {viewer_windows(desktop)} windows, expected {count}")


def show(desktop, name, rgb):
    """Wait for Viewnior to show NAME at 100% and check that the whole picture is on screen."""
    pattern = re.sub(r"([.^$*+?()\[\]{}|\\])", r"\\\1", name) + f" - [0-9]+/[0-9]+ - {WIDTH}x{HEIGHT} - 100%$"
    window = desktop.wait_window(pattern)[0]
    deadline = time.monotonic() + 10
    while (count := count_pixels(desktop, rgb)) < WIDTH * HEIGHT and time.monotonic() < deadline:
        time.sleep(0.5)
    assert count >= WIDTH * HEIGHT, f"{name}: {count} pixels of {rgb} on screen"
    return window


def close_viewer(desktop):
    desktop.x("pkill", "-x", "viewnior", check=False)
    wait_viewer_windows(desktop, 0)


def check(desktop, downloads, scratch, wm):
    menu = run([str(SOURCE / "raven"), "menu", "show", "-t", desktop.session], desktop.environment).stdout.decode()
    assert "Viewnior\tviewnior\n" in menu, menu
    for kind in VIEWER_TYPES:
        assert desktop.x("xdg-mime", "query", "default", kind).stdout == "viewnior.desktop\n", kind
    assert desktop.x("xdg-mime", "query", "default", "inode/directory").stdout == "pcmanfm.desktop\n"

    folder = f"/home/raven/Downloads/{FOLDER}"
    # raven run hands its arguments to sh -c in the session, like ssh, so quote the path for that shell.
    for name, rgb in PICTURES.items():
        run([str(SOURCE / "raven"), "run", "-t", desktop.session, "xdg-open " + shlex.quote(f"{folder}/{name}")],
            desktop.environment)
        show(desktop, name, rgb)
        close_viewer(desktop)

    # Viewnior steps through the pictures of the folder in name order and closes on q (Escape below).
    first, second = sorted(PICTURES)[:2]
    run([str(SOURCE / "raven"), "run", "-t", desktop.session, "viewnior " + shlex.quote(f"{folder}/{first}")],
        desktop.environment)
    window = show(desktop, first, PICTURES[first])
    for forward, backward in (("Right", "Left"), ("space", "BackSpace")):
        desktop.keys(window, forward)
        show(desktop, second, PICTURES[second])
        desktop.keys(window, backward)
        show(desktop, first, PICTURES[first])
    desktop.keys(window, "q")
    wait_viewer_windows(desktop, 0)

    # PCManFM opens files through GIO, which reads the same defaults as xdg-open.
    run([str(SOURCE / "raven"), "run", "-t", desktop.session, "pcmanfm " + shlex.quote(folder)], desktop.environment)
    files = desktop.wait_window(f"^{FOLDER}$")[0]
    for name, rgb in PICTURES.items():
        select(desktop, files, name.split()[0])
        desktop.keys(files, "Return")
        window = show(desktop, name, rgb)
        desktop.screenshot(scratch / f"{wm}-{Path(name).suffix[1:]}.png")
        desktop.keys(window, "Escape")
        wait_viewer_windows(desktop, 0)

    deleted = downloads / FOLDER / DELETED
    deleted.write_bytes(png(PICTURES["빨강 그림.png"]))
    run([str(SOURCE / "raven"), "run", "-t", desktop.session, "viewnior " + shlex.quote(f"{folder}/{DELETED}")],
        desktop.environment)
    window = show(desktop, DELETED, PICTURES["빨강 그림.png"])
    desktop.keys(window, "Delete")
    confirm = [found for found in wait_viewer_windows(desktop, 2) if found != window][0]
    desktop.screenshot(scratch / f"{wm}-confirm-delete.png")
    desktop.keys(confirm, "Escape")
    wait_viewer_windows(desktop, 1)
    assert deleted.exists(), "Cancelling the confirmation still deleted the picture"
    desktop.keys(window, "Delete")
    confirm = [found for found in wait_viewer_windows(desktop, 2) if found != window][0]
    desktop.keys(confirm, "Tab", "Return")  # Cancel has the focus
    wait_path(deleted, exists=False)
    trash = [path for directory in (downloads, downloads / FOLDER) for path in directory.iterdir()
             if path.name.startswith(".Trash")]
    assert not trash, trash
    close_viewer(desktop)


def main():
    labels = json.loads(subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, check=True,
                                       timeout=TIMEOUT).stdout)[0]["Config"]["Labels"]
    missing = REQUIRED_ADDONS - set(labels["raven.addons"].split())
    if missing:
        sys.exit(f"{IMAGE} lacks the addons {', '.join(sorted(missing))}")

    scratch = Path(tempfile.mkdtemp(prefix="raven-image-viewer-e2e-"))
    environment = dict(os.environ)
    environment.pop("DISPLAY", None)
    for variable, directory in (("HOME", "home"), ("XDG_CONFIG_HOME", "config"),
                                ("XDG_STATE_HOME", "state"), ("XDG_RUNTIME_DIR", "runtime")):
        (scratch / directory).mkdir(mode=0o700)
        environment[variable] = str(scratch / directory)
    environment["RAVEN_IMAGE"] = IMAGE
    previous_hostd = f"@raven-host-{os.getuid()}" in Path("/proc/net/unix").read_text()
    downloads = scratch / "home" / "Downloads"
    suffix = secrets.token_hex(3)
    sessions = []
    try:
        for wm in ("xmonad", "openbox"):
            result = run([str(SOURCE / "raven"), "new", "-d", "-s", f"images-{wm}-{suffix}", "-w", wm,
                          "-g", "1280x800", "xterm"], environment)
            sessions.append(re.search(rb"raven: created session ([0-9]+)", result.stderr)[1].decode())
            (downloads / FOLDER).mkdir(mode=0o2775, exist_ok=True)
            (downloads / FOLDER).chmod(0o2775)
            for name, rgb in PICTURES.items():
                encode = {".png": png, ".svg": svg, ".webp": webp}[Path(name).suffix]
                (downloads / FOLDER / name).write_bytes(encode(rgb))
            check(Desktop(environment, sessions[-1]), downloads, scratch, wm)
            print(f"{wm}: passed", flush=True)
        print(json.dumps({"image_viewer_addon": "passed", "screenshots": str(scratch)}))
    finally:
        for session in sessions:
            subprocess.run([str(SOURCE / "raven"), "kill", "-t", session], env=environment, capture_output=True,
                           timeout=TIMEOUT)
        if not previous_hostd:
            subprocess.run([str(SOURCE / "raven"), "hostd", "stop"], env=environment, capture_output=True,
                           timeout=TIMEOUT)


if __name__ == "__main__":
    sys.exit(main())
