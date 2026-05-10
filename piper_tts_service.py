#!/usr/bin/env python3
"""Piper TTS web service — local, free, privacy-preserving text-to-speech.

Usage:
    python3 piper_tts_service.py

Environment variables:
    PIPER_PORT     Listen port (default: 9999)
    PIPER_HOST     Bind address (default: 0.0.0.0)
    PIPER_VOICES   Path to voice models directory (default: ~/piper-voices)
    PIPER_BIN      Path to piper binary (default: ~/.local/bin/piper)

Endpoints:
    GET /tts?text=Hello&voice=ryan    — Generate TTS audio (MP3)
    GET /voices                        — List available voices
    GET /health                        — Health check
"""

import subprocess
import os
import sys
import json
import tempfile
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration (override via environment variables)
# ---------------------------------------------------------------------------
DATA_DIR = Path(os.environ.get("PIPER_VOICES", Path.home() / "piper-voices"))
PIPER = Path(os.environ.get("PIPER_BIN", Path.home() / ".local/bin/piper"))
LISTEN_HOST = os.environ.get("PIPER_HOST", "0.0.0.0")
LISTEN_PORT = int(os.environ.get("PIPER_PORT", 9999))

# ---------------------------------------------------------------------------
# Voice registry
# Add your own voices here — see README for download instructions.
# Format: "alias": "model-file.onnx"
# ---------------------------------------------------------------------------
VOICES = {
    "ryan":    "en_US-ryan-medium.onnx",
    "lessac":  "en_US-lessac-medium.onnx",
    "northern": "en_GB-northern_english_male-medium.onnx",
    "alba":    "en_GB-alba-medium.onnx",
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def ensure_voice(name: str) -> Path:
    """Download a voice model if it is not already cached."""
    model_file = DATA_DIR / VOICES[name]
    if model_file.exists():
        return model_file

    base = VOICES[name].replace(".onnx", "")
    parts = base.split("-")
    lang = f"{parts[0]}_{parts[1]}"
    voice_name = "-".join(parts[2:-1])
    quality = parts[-1]
    url_base = (
        f"https://huggingface.co/rhasspy/piper-voices"
        f"/resolve/v1.0.0/en/{lang}/{voice_name}/{quality}"
    )
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["wget", "-q", f"{url_base}.onnx", "-O", str(model_file)], check=True
    )
    subprocess.run(
        ["wget", "-q", f"{url_base}.onnx.json", "-O", str(model_file) + ".json"],
        check=True,
    )
    return model_file


def run_piper(text: str, voice: str, output_path: str) -> bool:
    """Run Piper TTS and convert the WAV output to MP3."""
    model_file = ensure_voice(voice)
    wav_path = output_path + ".wav"
    result = subprocess.run(
        [str(PIPER), "-m", str(model_file), "-f", wav_path, "--", text],
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode not in (0, None):
        print(f"[Piper] Error: {result.stderr}", file=sys.stderr)
        return False
    subprocess.run(
        ["ffmpeg", "-y", "-i", wav_path, "-b:a", "64k", str(output_path)],
        capture_output=True, timeout=15,
    )
    Path(wav_path).unlink(missing_ok=True)
    return Path(output_path).exists()


# ---------------------------------------------------------------------------
# HTTP handler
# ---------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

        if parsed.path == "/tts":
            text = urllib.parse.unquote(params.get("text", [""])[0])
            voice = params.get("voice", ["northern"])[0]

            if not text:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(b"Missing text parameter")
                return

            if voice not in VOICES:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(
                    f"Unknown voice: {voice}. Available: {', '.join(VOICES.keys())}".encode()
                )
                return

            try:
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
                    tmp_path = tmp.name
                if not run_piper(text, voice, tmp_path):
                    self.send_response(500)
                    self.end_headers()
                    self.wfile.write(b"Piper failed")
                    return
                with open(tmp_path, "rb") as f:
                    audio_data = f.read()
                os.unlink(tmp_path)
                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg")
                self.send_header("Content-Length", str(len(audio_data)))
                self.end_headers()
                self.wfile.write(audio_data)
            except Exception as e:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(str(e).encode())

        elif parsed.path == "/voices":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(VOICES).encode())

        elif parsed.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")

        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        pass  # Suppress request log spam


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    server = HTTPServer((LISTEN_HOST, LISTEN_PORT), Handler)
    print(f"[Piper TTS] Running on {LISTEN_HOST}:{LISTEN_PORT}")
    print(f"[Piper TTS] Voices: {', '.join(VOICES.keys())}")
    server.serve_forever()
