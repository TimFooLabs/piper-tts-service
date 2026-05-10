#!/usr/bin/env bash
set -euo pipefail

# ---------------------------------------------------------------------------
# Piper TTS Service — one-command installer
# ---------------------------------------------------------------------------
# Installs piper-tts, downloads voice models, and sets up a systemd user
# service that survives reboots.
#
# Usage:
#   curl -fsSL https://raw.githubusercontent.com/TimFooLabs/piper-tts-service/main/install.sh | bash
#   # or, if you've cloned the repo:
#   bash install.sh
# ---------------------------------------------------------------------------

INSTALL_DIR="/opt/piper-tts-service"
VOICES_DIR="${HOME}/piper-voices"
SERVICE_NAME="piper-tts"

echo "=== Piper TTS Service Installer ==="

# 1. System dependencies
echo "[1/5] Installing system dependencies..."
sudo apt-get update -qq
sudo apt-get install -y -qq python3-pip ffmpeg wget

# 2. Piper TTS
echo "[2/5] Installing piper-tts..."
pip3 install --break-system-packages piper-tts

# 3. Install service files
echo "[3/5] Installing service to ${INSTALL_DIR}..."
sudo mkdir -p "${INSTALL_DIR}"
sudo cp "$(dirname "$0")/piper_tts_service.py" "${INSTALL_DIR}/"
sudo chmod +x "${INSTALL_DIR}/piper_tts_service.py"

# 4. Download default voice models
echo "[4/5] Downloading voice models to ${VOICES_DIR}..."
mkdir -p "${VOICES_DIR}"

download_voice() {
    local file="$1"
    local base="${file%.onnx}"
    local parts
    IFS='-' read -ra parts <<< "${base}"
    local lang="${parts[0]}_${parts[1]}"
    local voice_name
    voice_name=$(IFS='-'; echo "${parts[@]:2:${#parts[@]}-3}")
    local quality="${parts[-1]}"
    local url="https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/${lang}/${voice_name}/${quality}"

    if [ ! -f "${VOICES_DIR}/${file}" ]; then
        echo "  Downloading: ${file}"
        wget -q "${url}.onnx" -O "${VOICES_DIR}/${file}"
        wget -q "${url}.onnx.json" -O "${VOICES_DIR}/${file}.json"
    else
        echo "  Already cached: ${file}"
    fi
}

download_voice "en_US-ryan-medium.onnx"
download_voice "en_US-lessac-medium.onnx"
download_voice "en_GB-northern_english_male-medium.onnx"
download_voice "en_GB-alba-medium.onnx"

# 5. systemd user service
echo "[5/5] Setting up systemd service..."
mkdir -p "${HOME}/.config/systemd/user"

cat > "${HOME}/.config/systemd/user/${SERVICE_NAME}.service" << EOF
[Unit]
Description=Piper TTS Web Service
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 ${INSTALL_DIR}/piper_tts_service.py
WorkingDirectory=${INSTALL_DIR}
Restart=on-failure
RestartSec=5
Environment=PIPER_PORT=9999
Environment=PIPER_VOICES=${VOICES_DIR}

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload
systemctl --user enable --now "${SERVICE_NAME}"
sudo loginctl enable-linger "$(whoami)"

echo ""
echo "=== Installation complete ==="
echo "Service:  systemctl --user status ${SERVICE_NAME}"
echo "Logs:     journalctl --user -u ${SERVICE_NAME} -f"
echo "Test:     curl 'http://localhost:9999/tts?text=Hello%20world&voice=ryan'"
echo "Voices:   curl http://localhost:9999/voices"
