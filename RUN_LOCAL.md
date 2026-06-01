# Forest Guard — Yerel çalıştırma

## 1. Ağ ayarı (ESP32)

`main/wifi_config.h` dosyasını düzenleyin (Git’e gitmez):

- `WIFI_SSID` / `WIFI_PASS` → modem Wi‑Fi
- `STT_URL` / `TTS_URL` → PC IP’niz (`ipconfig` → IPv4, örn. `10.44.164.181`)

Şablon: `main/wifi_config.h.example`

## 2. Python sunucusu (PC)

```powershell
cd c:\Users\emre2\Desktop\ForestGuard_Project
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Ollama:

```powershell
ollama run llama3
```

Başka bir terminalde:

```powershell
.\.venv\Scripts\Activate.ps1
python voice_assistant_server.py
```

Test: tarayıcıda `http://127.0.0.1:5000/health` → `{"status":"ok",...}`

Windows güvenlik duvarında **5000** portuna izin verin.

## 3. ESP32 firmware

```powershell
idf.py set-target esp32s3
idf.py build flash monitor
```

ESP32 ve PC **aynı Wi‑Fi** ağında olmalı.

## 4. Test sırası

1. Sunucu log’unda `Running on http://0.0.0.0:5000`
2. ESP32 monitor’da `Wi-Fi baglandi`
3. Mikrofona konuşun veya duman/alev sensörünü test edin

## Sorun giderme

| Sorun | Çözüm |
|--------|--------|
| HTTP hata / bağlanamıyor | `wifi_config.h` IP’si = `ipconfig` IPv4 |
| Ollama hatası | `ollama run llama3` çalışıyor mu? |
| STT boş | PC’de internet (Google STT) |
| TTS bozuk ses | pyttsx3 Windows sesi; ESP32 16 kHz |
