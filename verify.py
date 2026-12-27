#!/usr/bin/python3
"""Read-only checks for the graphical Howdy setup."""

import configparser
from pathlib import Path
import pwd
import subprocess
import sys


def main(username):
    errors = []
    if subprocess.run(["rpm", "-q", "howdy"], stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL).returncode:
        errors.append("Howdy package is missing")

    settings = configparser.ConfigParser()
    if not settings.read("/etc/howdy/config.ini"):
        errors.append("Howdy configuration is missing")
    else:
        device = Path(settings.get("video", "device_path", fallback="none"))
        if not device.exists():
            errors.append("Configured camera is missing")
        if settings.getint("video", "timeout", fallback=0) < 60:
            errors.append("Face detection timeout is under 60 seconds")

    model = Path(f"/etc/howdy/models/{username}.dat")
    if not model.is_file() or model.stat().st_size == 0:
        errors.append(f"Face model for {username} is missing")
    else:
        model_info = model.stat()
        if (model_info.st_gid != pwd.getpwnam(username).pw_gid
                or not (model_info.st_mode & 0o040)):
            errors.append("Face model is not readable by the user's Plasma lock screen")
        if model_info.st_mode & 0o007:
            errors.append("Face model is readable by other local users")

    services = ("sudo", "gdm-password", "kde", "mate-screensaver", "xscreensaver")
    for service in services:
        pam_file = Path("/etc/pam.d") / service
        if not pam_file.is_file():
            errors.append(f"PAM service is missing: {service}")
            continue
        rules = pam_file.read_text()
        if "auth        sufficient    pam_howdy.so" not in rules:
            errors.append(f"Howdy is not enabled for: {service}")
        if service == "sudo":
            auth_rules = [line for line in rules.splitlines() if line.lstrip().startswith("auth ")]
            if not auth_rules or "pam_howdy.so" not in auth_rules[0]:
                errors.append("Howdy must run before sudo's password authentication")
        if service == "gdm-password" and "gdm-password-auth-substack" not in rules:
            errors.append("GDM password fallback is missing")
        if service != "gdm-password" and not any(
            needle in rules for needle in ("include login", "include\tsystem-auth",
                                           "substack      password-auth", "include      system-auth")
        ):
            errors.append(f"Password fallback needs review: {service}")

    if subprocess.run(["authselect", "check"], stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL).returncode:
        errors.append("authselect reports an invalid configuration")

    if errors:
        print("Setup needs attention:")
        for error in errors:
            print("-", error)
        return 1
    print("Howdy setup verified: camera, face model, 60-second timeout, sudo, graphical PAM services, and password fallback.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: verify.py USERNAME")
    sys.exit(main(sys.argv[1]))
