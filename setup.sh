#!/usr/bin/env bash
set -euo pipefail

setup_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
account=$(id -un)

if [[ ${1:-} == --verify ]]; then
    exec python3 "$setup_dir/verify.py" "$account"
fi
if [[ $# -ne 0 ]]; then
    echo "Usage: $0 [--verify]" >&2
    exit 2
fi

echo "Preparing Howdy and the Logitech C270 camera..."
pkexec python3 "$setup_dir/setup-system.py" prepare "$account"

install -Dm755 "$setup_dir/howdy-scope.py" "$HOME/.local/bin/howdy-scope"
mkdir -p "$HOME/.local/share/applications"
cat > "$HOME/.local/share/applications/howdy-scope.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Howdy Scope
Comment=Guided face preview and enrollment for Howdy
Exec=$HOME/.local/bin/howdy-scope
Icon=camera-web
Terminal=false
Categories=Settings;Utility;
EOF

# LXDE already starts XScreenSaver. Standalone Openbox needs its own startup.
if [[ -f /usr/share/xsessions/openbox.desktop ]]; then
    mkdir -p "$HOME/.config/openbox"
    openbox_startup="$HOME/.config/openbox/autostart"
    if [[ ! -f $openbox_startup ]]; then
        printf '#!/bin/sh\nxscreensaver -no-splash &\n' > "$openbox_startup"
        chmod 755 "$openbox_startup"
    elif ! grep -q 'xscreensaver' "$openbox_startup"; then
        printf '\nxscreensaver -no-splash &\n' >> "$openbox_startup"
    fi
fi

if [[ ! -s /etc/howdy/models/$account.dat ]]; then
    echo "The guided camera window will open. Center your face and press E to enroll."
    python3 "$setup_dir/howdy-scope.py"
fi
if [[ ! -s /etc/howdy/models/$account.dat ]]; then
    echo "Face enrollment did not finish. Run this script again and press E in Howdy Scope." >&2
    exit 1
fi

echo "Enabling face authentication for graphical login and lock screens..."
pkexec python3 "$setup_dir/setup-system.py" activate "$account"
python3 "$setup_dir/verify.py" "$account"
