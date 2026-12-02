"""Check the taskbar's resource use item (raven-usage) in disposable xmonad and openbox sessions: its place in
the panel next to addon buttons, the line format and limits, a limit changed while the session runs, and CPU
load. Uses a temporary HOME and config. The image needs the kime addon (its taskbar button)."""

import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time

from files_addon_e2e import Desktop, run

SOURCE = Path(__file__).resolve().parents[1]
IMAGE = os.environ.get("RAVEN_IMAGE", "raven:latest")
TIMEOUT = 120
PANEL_ITEMS = {"xmonad": "PTEPC", "openbox": "TEPC"}  # usage (E) before the kime button (P) and the clock
LINE = re.compile(r"^CPU +([0-9]+)%/([0-9.]+|none)  MEM +([0-9]+MiB|[0-9]+\.[0-9]GiB)/([0-9.]+[MG]iB|none)$")


def usage_lines(desktop, seconds=3.5):
    """Lines raven-usage prints in the session with a one-second interval; it skips a line equal to the last."""
    result = desktop.x("timeout", str(seconds), "raven-usage", "1", check=False)
    assert result.returncode == 124, (result.returncode, result.stderr)
    lines = result.stdout.splitlines()
    assert lines, result.stderr
    for line in lines:
        assert LINE.match(line), repr(line)
    assert all(a != b for a, b in zip(lines, lines[1:])), lines
    return [LINE.match(line).groups() for line in lines]


def wait_for(condition, what):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.5)
    raise AssertionError(what)


def check(desktop, scratch, wm):
    wait_for(lambda: desktop.x("pgrep", "-x", "tint2", check=False).returncode == 0, "tint2 did not start")
    config = desktop.x("cat", "/tmp/raven-tint2rc").stdout
    assert f"panel_items = {PANEL_ITEMS[wm]}\n" in config, re.findall(r"panel_items = .*", config)
    assert "execp_command = raven-usage\n" in config
    wait_for(lambda: desktop.x("pgrep", "-f", "^/bin/sh /usr/local/bin/raven-usage$", check=False).returncode == 0,
             "tint2 did not start raven-usage")

    cpu, cores, used, limit = usage_lines(desktop)[-1]
    assert (cores, limit) == ("1.5", "1GiB"), (cores, limit)

    run([str(SOURCE / "raven"), "limit", desktop.session, "-m", "1.5g", "-c", "2"], desktop.environment)
    cpu, cores, used, limit = usage_lines(desktop)[-1]
    assert (cores, limit) == ("2", "1.5GiB"), (cores, limit)

    # One busy loop uses about one core, which raven-usage shows as about 100%.
    desktop.x("sh", "-c", "setsid sh -c 'while :; do :; done' >/dev/null 2>&1 &")
    try:
        loads = [int(sample[0]) for sample in usage_lines(desktop)]
        assert all(80 <= load <= 130 for load in loads), loads
        time.sleep(6)  # let the panel show the load in the screenshot
        desktop.screenshot(scratch / f"{wm}-panel.png")
    finally:
        desktop.x("pkill", "-f", "^sh -c while :; do :; done$", check=False)


def main():
    labels = json.loads(subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, check=True,
                                       timeout=TIMEOUT).stdout)[0]["Config"]["Labels"]
    if "kime" not in labels["raven.addons"].split():
        sys.exit(f"{IMAGE} lacks the kime addon")

    scratch = Path(tempfile.mkdtemp(prefix="raven-panel-usage-e2e-"))
    environment = dict(os.environ)
    environment.pop("DISPLAY", None)
    for variable, directory in (("HOME", "home"), ("XDG_CONFIG_HOME", "config"),
                                ("XDG_STATE_HOME", "state"), ("XDG_RUNTIME_DIR", "runtime")):
        (scratch / directory).mkdir(mode=0o700)
        environment[variable] = str(scratch / directory)
    environment["RAVEN_IMAGE"] = IMAGE
    previous_hostd = f"@raven-host-{os.getuid()}" in Path("/proc/net/unix").read_text()
    suffix = secrets.token_hex(3)
    sessions = []
    try:
        for wm in ("xmonad", "openbox"):
            result = run([str(SOURCE / "raven"), "new", "-d", "-s", f"usage-{wm}-{suffix}", "-w", wm,
                          "-g", "1280x800", "-m", "1g", "-c", "1.5", "xterm"], environment)
            sessions.append(re.search(rb"raven: created session ([0-9]+)", result.stderr)[1].decode())
            check(Desktop(environment, sessions[-1]), scratch, wm)
            print(f"{wm}: passed", flush=True)
        print(json.dumps({"panel_usage": "passed", "screenshots": str(scratch)}))
    finally:
        for session in sessions:
            subprocess.run([str(SOURCE / "raven"), "kill", "-t", session], env=environment, capture_output=True,
                           timeout=TIMEOUT)
        if not previous_hostd:
            subprocess.run([str(SOURCE / "raven"), "hostd", "stop"], env=environment, capture_output=True,
                           timeout=TIMEOUT)


if __name__ == "__main__":
    sys.exit(main())
