#!/usr/bin/python3
"""Privileged setup for Howdy on this Fedora desktop."""

import datetime
import os
from pathlib import Path
import pwd
import re
import shutil
import subprocess
import sys
import tempfile


PAM_FILES = {
    "sudo": Path("/etc/pam.d/sudo"),
    "gdm-password": Path("/usr/lib/pam.d/gdm-password"),
    "kde": Path("/etc/pam.d/kde"),
    "mate-screensaver": Path("/usr/lib/pam.d/mate-screensaver"),
    "xscreensaver": Path("/etc/pam.d/xscreensaver"),
}
PAM_DIR = Path("/etc/pam.d")
BACKUP_DIR = Path("/var/lib/howdy-scope/pam-backups")
HOWDY_LINE = "auth        sufficient    pam_howdy.so\n"


def run(*args):
    print("Running:", " ".join(args), flush=True)
    subprocess.run(args, check=True)


def camera_path():
    path_dir = Path("/dev/v4l/by-path")
    for candidate in sorted(path_dir.glob("*video-index0")):
        if "usbv" in candidate.name:
            continue
        properties = subprocess.run(
            ["udevadm", "info", "--query=property", f"--name={candidate}"],
            capture_output=True, text=True, check=True,
        ).stdout
        if "ID_VENDOR_ID=046d" in properties and "ID_MODEL_ID=0825" in properties:
            return str(candidate)
    raise SystemExit("Logitech C270 was not found. Connect it before running setup.")


def prepare():
    release = Path("/etc/os-release").read_text()
    if 'ID=fedora' not in release or 'VERSION_ID=45' not in release:
        raise SystemExit("This installer is prepared for Fedora 45. Check COPR support before using another release.")
    if subprocess.run(["rpm", "-q", "howdy"], stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL).returncode != 0:
        run("dnf", "copr", "enable", "-y", "alvarogarinf/howdy")
        run("dnf", "install", "-y", "howdy")
    run("howdy", "set", "device_path", camera_path())
    run("howdy", "set", "timeout", "60")


def enable_service(name, source):
    target = PAM_DIR / name
    original = target if target.is_file() else source
    if not original.is_file():
        print(f"Skipping unavailable PAM service: {name}")
        return
    content = original.read_text()
    if "pam_howdy.so" in content:
        print(f"Already enabled: {name}")
        return
    lines = content.splitlines(keepends=True)
    auth_lines = [i for i, line in enumerate(lines)
                  if re.match(r"^\s*-?auth\s+", line)]
    if not auth_lines:
        raise SystemExit(f"No auth rule found in {original}")
    index = auth_lines[0]
    if "pam_selinux_permit.so" in lines[index]:
        index += 1
    lines.insert(index, HOWDY_LINE)
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.copy2(original, BACKUP_DIR / f"{name}.{stamp}")
    fd, temp = tempfile.mkstemp(prefix=f".{name}.", dir=PAM_DIR)
    try:
        os.fchmod(fd, 0o644)
        with os.fdopen(fd, "w") as output:
            output.write("".join(lines))
            output.flush()
            os.fsync(output.fileno())
        os.replace(temp, target)
        run("restorecon", str(target))
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    print(f"Enabled: {name}")


def activate(username):
    pwd.getpwnam(username)
    if not Path("/usr/lib64/security/pam_howdy.so").is_file():
        raise SystemExit("Howdy PAM module is missing")
    model = Path(f"/etc/howdy/models/{username}.dat")
    if not model.is_file():
        raise SystemExit(f"No face model for {username}; enroll first")
    profile = subprocess.run(["authselect", "current"], capture_output=True,
                             text=True, check=True).stdout
    if "with-pam-u2f-2fa" in profile:
        raise SystemExit("Required security-key authentication is enabled; refusing to bypass it")
    # Plasma checks the model as the logged-in user. Give that user's group
    # read access without exposing the biometric model to every local user.
    os.chown(model, 0, pwd.getpwnam(username).pw_gid)
    os.chmod(model, 0o640)
    for name, source in PAM_FILES.items():
        enable_service(name, source)
    run("authselect", "check")


def main():
    if os.geteuid() != 0:
        raise SystemExit("Run through pkexec as administrator")
    if len(sys.argv) != 3 or sys.argv[1] not in ("prepare", "activate"):
        raise SystemExit("Usage: setup-system.py prepare|activate USERNAME")
    username = sys.argv[2]
    pwd.getpwnam(username)
    if sys.argv[1] == "prepare":
        prepare()
    else:
        activate(username)


if __name__ == "__main__":
    main()
