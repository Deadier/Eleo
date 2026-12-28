#!/usr/bin/env bash
# À lancer depuis le compte qui exécutera Eleo sur Raspberry Pi OS.
set -euo pipefail

root=$(cd -- "$(dirname -- "$0")" && pwd -P)
venv="$root/.venv-pi"
user=$(id -un)
service=emo-robot.service
voice=false
enable=false
dry=false
lcd=2

usage() {
    echo "Usage : $0 [--dry-run] [--service] [--voice] [--lcd 2|2.4]"
    echo "Par défaut, installe uniquement les dépendances du robot."
    echo "--service installe et active le service au prochain démarrage."
    echo "--voice ajoute le micro avec reconnaissance en ligne par Google."
}

while (($#)); do
    case "$1" in
        --dry-run) dry=true ;;
        --service) enable=true ;;
        --voice) voice=true ;;
        --lcd)
            lcd=${2:-}
            [[ $lcd == 2 || $lcd == 2.4 ]] || { usage >&2; exit 2; }
            shift ;;
        --help|-h) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
    shift
done

run() {
    if $dry; then
        printf '%q ' "$@"
        printf '\n'
    else
        "$@"
    fi
}

if ! $dry; then
    if (( EUID == 0 )); then
        echo "Lancez ce script sans sudo depuis le compte du robot." >&2
        exit 1
    fi
    if ! grep -aq 'Raspberry Pi' /proc/device-tree/model 2>/dev/null; then
        echo "Raspberry Pi non détecté. Utilisez --dry-run ou le simulateur." >&2
        exit 1
    fi
    if $enable; then
        for bus in /dev/spidev0.0 /dev/i2c-1; do
            if [[ ! -r $bus || ! -w $bus ]]; then
                echo "Bus inaccessible ($bus). Vérifiez SPI, I²C et les droits du compte." >&2
                exit 1
            fi
        done
    fi
fi
if $enable && [[ ! $root =~ ^/[a-zA-Z0-9._/\ -]+$ ]]; then
    echo "Chemin incompatible avec le modèle de service systemd." >&2
    exit 1
fi

packages=(python3-venv python3-dev build-essential python3-pil python3-numpy
          python3-rpi.gpio python3-spidev fonts-dejavu-core alsa-utils sox libsox-fmt-all espeak-ng)
deps=(-r "$root/requirements-pi.txt")
args="--lcd $lcd"
if $voice; then
    packages+=(python3-pyaudio portaudio19-dev flac)
    deps+=(-r "$root/requirements-voice.txt")
    args+=" --voice"
    echo "Micro activé au lancement avec --voice. Les phrases sont envoyées à Google."
fi
run sudo apt-get update
run sudo apt-get install -y "${packages[@]}"
run python3 -m venv --system-site-packages "$venv"
run "$venv/bin/python" -m pip install "${deps[@]}"
run "$venv/bin/python" -m pip check
run "$venv/bin/python" -c 'import PIL, numpy, smbus2, spidev, RPi.GPIO, adafruit_servokit'
if $voice; then
    run "$venv/bin/python" -c 'import speech_recognition, pyaudio'
fi

if $enable; then
    unit=$(cat <<EOF
[Unit]
Description=Eleo - robot compagnon
After=sound.target
StartLimitIntervalSec=60
StartLimitBurst=3

[Service]
Type=simple
User=$user
WorkingDirectory=$root
ExecStart="$venv/bin/python" "$root/Code/eleo.py" $args
Restart=on-failure
RestartSec=5
TimeoutStopSec=10
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
EOF
)
    if $dry; then
        printf '%s\n' "$unit"
    else
        tmp=$(mktemp -d)
        trap 'rm -f "$tmp/$service"; rmdir "$tmp"' EXIT
        printf '%s\n' "$unit" > "$tmp/$service"
        systemd-analyze verify "$tmp/$service"
        run sudo install -m 0644 "$tmp/$service" "/etc/systemd/system/$service"
    fi
    run sudo systemctl daemon-reload
    run sudo systemctl enable "$service"
fi

printf 'Lancement manuel : %q %q %s\n' "$venv/bin/python" "$root/Code/eleo.py" "$args"
