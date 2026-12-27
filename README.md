# Howdy face login setup

This folder recreates the face login setup on a Fedora 45 desktop.

![Howdy Scope demo with a simulated camera view](demo/scope-preview.png)

The image is rendered with the same overlay code as the live camera window.
The camera view is simulated; it contains no biometric photo.

## Run

Open a terminal in this folder and run:

```bash
./setup.sh
```

The script installs Howdy from the `alvarogarinf/howdy` Fedora COPR if needed,
selects the Logitech C270 camera, and sets face detection to **60 seconds**.
On a fresh setup, **Howdy Scope** opens. Center your face in the oval and press
**E** to enroll; press **Q** to quit. Administrator prompts appear for the
system changes and enrollment. Once a face model exists, the script enables
Howdy in the graphical authentication files and checks the result. Running
the installer again is safe; it skips already enabled PAM entries.

To check the setup without changing anything:

```bash
./setup.sh --verify
```

To reopen the guided scope window later, launch **Howdy Scope** from the app
menu, or run `~/.local/bin/howdy-scope`.

## Screens covered

- GDM login for all installed desktop sessions and GNOME's lock screen
- `sudo` in a terminal
- Plasma lock screen (`kde` PAM service)
- MATE lock screen (`mate-screensaver` PAM service)
- LXDE and Openbox XScreenSaver lock screens

The script also starts XScreenSaver when entering a standalone Openbox session.
It leaves `polkit`, shared `system-auth`, and `password-auth` alone.
The existing password rules remain available after Howdy times out or fails.

The scope reticle is an enrollment preview. Desktop login and lock screens
continue to use their own interface while Howdy checks the camera.

PAM originals are backed up under `/var/lib/howdy-scope/pam-backups` before
their first change. The enrolled face model stays in `/etc/howdy/models/` and
is not copied into this folder. The installer sets it to mode `0640`, with
read access for the enrolled user's group so Plasma can use it. Accounts
outside that group cannot read it.

For an existing installation, rerun `./setup.sh` with the camera connected to
apply the model permission change. The verifier will flag an older model that
is still world-readable. If verification reports a missing camera, check that
the Logitech C270 is connected and run the check from the desktop host rather
than a container without camera access.

## Files

- `setup.sh`: installer and verification entry point
- `setup-system.py`: privileged package, camera, timeout, and PAM setup
- `howdy-scope.py`: camera window with scope reticle and face guide
- `verify.py`: read-only configuration check
- `render-demo.py`: recreates the simulated scope preview image
