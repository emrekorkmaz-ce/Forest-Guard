# Forest Guard

IoT forest fire early-warning station with a **LAN-based voice assistant** on **ESP32-S3**. Sensors detect smoke and flame; audio is processed on a local PC (Flask + Ollama + TTS) over Wi-Fi. No commercial cloud LLM APIs (e.g. OpenAI).

## Features

- **Multi-sensor monitoring:** DHT11 (temperature/humidity), MQ-2 (smoke/gas), IR flame sensor
- **Voice assistant:** INMP441 microphone → local server → Ollama (Llama 3) → MAX98357A speaker
- **Hands-free:** energy-based voice activity (no push button)
- **Emergency path:** fire/smoke triggers immediate spoken alert (bypasses silence gate)
- **Logging:** SQLite sensor snapshots via `database.py`

> **Note:** LLM and TTS run locally (Ollama, pyttsx3). Speech recognition uses Google STT on the PC by default (`recognize_google`); Internet may be required on the PC for STT.

## Architecture

```
[ESP32-S3] sensors + I2S mic
    → HTTP POST /stt (PCM + sensor headers)
    → [PC] Flask → STT → Ollama → JSON reply
    → HTTP POST /tts → PCM playback on speaker
```

## Hardware (ESP32-S3)

| Component | GPIO / bus |
|-----------|------------|
| DHT11 | GPIO 8 |
| MQ-2 (ADC) | GPIO 4 (ADC1 CH3) |
| IR flame | GPIO 9 |
| INMP441 BCK / WS / SD | 16 / 15 / 17 |
| MAX98357 BCLK / LRC / DIN | 5 / 6 / 7 |

See `docs/circuit_design.png` for breadboard wiring.

## Requirements

- ESP32-S3, ESP-IDF v5.x
- Python 3.10+
- [Ollama](https://ollama.com) with `llama3` (or `llama3.2`)

## Setup

### 1. Firmware (ESP32-S3)

Copy `main/wifi_config.h.example` → `main/wifi_config.h` and edit Wi-Fi + PC IP (`ipconfig`):

```c
#define WIFI_SSID           "YOUR_WIFI_SSID"
#define WIFI_PASS           "YOUR_WIFI_PASSWORD"
#define STT_URL             "http://<YOUR_PC_LAN_IP>:5000/stt"
#define TTS_URL             "http://<YOUR_PC_LAN_IP>:5000/tts"
```

See [RUN_LOCAL.md](RUN_LOCAL.md) for step-by-step (Turkish).

Build and flash:

```bash
idf.py set-target esp32s3
idf.py build flash monitor
```

### 2. Python server (PC)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
ollama run llama3
python voice_assistant_server.py
```

Allow port **5000** through the PC firewall. ESP32 and PC must be on the **same Wi-Fi subnet**.

### 3. Optional environment variables

| Variable | Default |
|----------|---------|
| `OLLAMA_URL` | `http://localhost:11434/api/generate` |
| `OLLAMA_MODEL` | `llama3` |

## Project structure

```
ForestGuard_Project/
├── main/main.c              # ESP-IDF firmware
├── voice_assistant_server.py
├── tts_worker.py
├── database.py
├── config.py
├── requirements.txt
├── sdkconfig.defaults
├── partitions.csv
└── docs/
```

## Authors

CEN322 — Internet of Things (RTEU Computer Engineering)

## License

Academic / educational use. Add a license file if you publish publicly.
