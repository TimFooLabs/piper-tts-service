# Piper TTS Service

A lightweight, self-hosted text-to-speech web service built on [Piper](https://github.com/rhasspy/piper). Free, local, and privacy-preserving — no cloud APIs, no API keys.

## Features

- **Local & private** — all processing happens on your machine
- **Free** — no API keys, no usage limits
- **Multiple voices** — male, female, various accents (easily extensible)
- **MP3 output** — compatible with web players, Home Assistant, etc.
- **Systemd integration** — auto-starts on boot, restarts on failure
- **~10MB RAM** — extremely lightweight

## Quick Start

```bash
git clone https://github.com/TimFooLabs/piper-tts-service.git
cd piper-tts-service
bash install.sh
```

Or one-liner:

```bash
curl -fsSL https://raw.githubusercontent.com/TimFooLabs/piper-tts-service/main/install.sh | bash
```

## API

### `GET /tts?text=Hello&voice=ryan`

Generate TTS audio. Returns MP3.

| Parameter | Required | Default | Description |
|-----------|----------|---------|-------------|
| `text`    | Yes      | —       | Text to speak |
| `voice`   | No       | `northern` | Voice alias (see below) |

```bash
curl -o hello.mp3 'http://localhost:9999/tts?text=Hello%20world&voice=ryan'
```

### `GET /voices`

List available voices as JSON.

```bash
curl http://localhost:9999/voices
```

### `GET /health`

Health check. Returns `200 OK`.

## Default Voices

| Alias | Voice | Language | Gender |
|-------|-------|----------|--------|
| `ryan` | Ryan | US English | Male |
| `lessac` | Lessac | US English | Female |
| `northern` | Northern English Male | GB English | Male |
| `alba` | Alba | GB English | Female |

## Adding More Voices

1. Browse available voices at [rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices)
2. Add an entry to the `VOICES` dict in `piper_tts_service.py`:
   ```python
   VOICES = {
       ...
       "newvoice": "en_US-newvoice-medium.onnx",
   }
   ```
3. The model will be auto-downloaded on first use, or pre-download with the install script.

## Home Assistant Integration

### Option 1: `rest_command` (simplest)

Add to `configuration.yaml`:

```yaml
rest_command:
  piper_tts:
    url: "http://<HOST_IP>:9999/tts?text={{ text }}&voice={{ voice | default('northern') }}"
    method: GET
```

Then call from automations:

```yaml
service: rest_command.piper_tts
data:
  text: "Motion detected at the front door"
  voice: "ryan"
```

### Option 2: Cast to speakers

Generate the MP3, serve it via HA's `www` directory, and play on any `media_player`:

```yaml
- service: rest_command.piper_tts
  data:
    text: "Good morning!"
- service: media_player.play_media
  target:
    entity_id: media_player.living_room
  data:
    media_content_type: music
    media_content_id: /local/piper/greeting.mp3
```

## Configuration

Environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `PIPER_PORT` | `9999` | Listen port |
| `PIPER_HOST` | `0.0.0.0` | Bind address |
| `PIPER_VOICES` | `~/piper-voices` | Voice model directory |
| `PIPER_BIN` | `~/.local/bin/piper` | Piper binary path |

## Service Management

```bash
systemctl --user status piper-tts
systemctl --user restart piper-tts
journalctl --user -u piper-tts -f
```

## Requirements

- Python 3.10+
- `piper-tts` (auto-installed)
- `ffmpeg` (auto-installed)
- `wget` (auto-installed)
- Linux (systemd-based — Ubuntu, Debian, etc.)

## License

MIT
