"""Check that the taskbar shows a button for the first window opened in a session that starts without one, in
disposable xmonad and openbox sessions. tint2 17.0.1 dropped the first root window property change it saw, here the
client list change of that window, so the button was missing until another window came or went
(tint2/process-first-root-event.patch). Uses a temporary HOME and config."""

import json
import os
from pathlib import Path
import re
import secrets
import struct
import subprocess
import sys
import tempfile
import time

SOURCE = Path(__file__).resolve().parents[1]
IMAGE = os.environ.get("RAVEN_IMAGE", "raven:latest")
TIMEOUT = 120
TRIALS = 3
SETTLE = 6  # seconds for the session and its taskbar to start
TASK_COLOURS = {0x444444, 0x4a5d7a}  # task button backgrounds in both default tint2 configs
TASK_MIN_WIDTH = 100  # task buttons are 200-220px; the menu button and workspace names are narrower


def run(arguments, environment):
    return subprocess.run(arguments, env=environment, capture_output=True, check=True, timeout=TIMEOUT)


def task_buttons(container, display):
    """Task buttons on screen: runs of the task backgrounds on a row of the taskbar above the button text."""
    data = subprocess.run(["docker", "exec", "-u", "raven", "-e", f"DISPLAY=:{display}", container,
                           "xwd", "-root", "-silent"], capture_output=True, check=True, timeout=TIMEOUT).stdout
    header = struct.unpack(">25I", data[:100])
    width, height, step, bytes_per_line, colors = header[4], header[5], header[11] // 8, header[12], header[19]
    pixels = data[header[0] + colors * 12:]
    row = (height - 23) * bytes_per_line
    runs = length = 0
    for x in range(width):
        if int.from_bytes(pixels[row + x * step:row + x * step + 3], "little") in TASK_COLOURS:
            length += 1
        else:
            runs += length > TASK_MIN_WIDTH
            length = 0
    return runs + (length > TASK_MIN_WIDTH)


def wait_buttons(container, display, expected):
    deadline = time.monotonic() + 8
    while (count := task_buttons(container, display)) != expected and time.monotonic() < deadline:
        time.sleep(0.5)
    return count


def main():
    scratch = Path(tempfile.mkdtemp(prefix="raven-taskbar-first-window-e2e-"))
    environment = dict(os.environ)
    environment.pop("DISPLAY", None)
    for variable, directory in (("HOME", "home"), ("XDG_CONFIG_HOME", "config"),
                                ("XDG_STATE_HOME", "state"), ("XDG_RUNTIME_DIR", "runtime")):
        (scratch / directory).mkdir(mode=0o700)
        environment[variable] = str(scratch / directory)
    environment["RAVEN_IMAGE"] = IMAGE
    previous_hostd = f"@raven-host-{os.getuid()}" in Path("/proc/net/unix").read_text()
    suffix = secrets.token_hex(3)
    failures = []
    try:
        for wm in ("xmonad", "openbox"):
            for trial in range(TRIALS):
                result = run([str(SOURCE / "raven"), "new", "-d", "-s", f"first-{wm}-{trial}-{suffix}", "-w", wm,
                              "-g", "1280x800", "sleep infinity"], environment)
                session = re.search(rb"raven: created session ([0-9]+)", result.stderr)[1].decode()
                try:
                    container = f"raven-{os.environ['USER']}-{session}"
                    display = json.loads(run(["docker", "inspect", container], environment).stdout)[0][
                        "Config"]["Labels"]["raven.display"]
                    time.sleep(SETTLE)
                    for expected in (1, 2):
                        run([str(SOURCE / "raven"), "run", "-t", session, f"xterm -T window-{expected}"],
                            environment)
                        count = wait_buttons(container, display, expected)
                        if count != expected:
                            failures.append(f"{wm} trial {trial}: {count} button(s) for {expected} window(s)")
                finally:
                    subprocess.run([str(SOURCE / "raven"), "kill", "-t", session], env=environment,
                                   capture_output=True, timeout=TIMEOUT)
            print(f"{wm}: done", flush=True)
    finally:
        if not previous_hostd:
            subprocess.run([str(SOURCE / "raven"), "hostd", "stop"], env=environment, capture_output=True,
                           timeout=TIMEOUT)
    if failures:
        sys.exit("\n".join(failures))
    print(json.dumps({"taskbar_first_window": "passed"}))


if __name__ == "__main__":
    main()
