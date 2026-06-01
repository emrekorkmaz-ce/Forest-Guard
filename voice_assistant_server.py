import io
import json
import logging
import wave
import base64
import subprocess
import sys
import requests
import pyttsx3
import speech_recognition as sr
from flask import Flask, request, jsonify

import os
from config import Config
from database import insert_alert, insert_reading, init_db

app = Flask(__name__)
app.json.ensure_ascii = False  # Türkçe karakterlerin bozulmasını engeller (Flask 3.0+)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")
logger = logging.getLogger("voice_assistant")

def send_to_ollama(text, temp, hum, smoke, fire, gas_level):
    """Metni ve sensör verilerini yerel Ollama modeline gönderir."""
    system_prompt = "You are 'Forest Guard', an IoT assistant. Speak ONLY in ENGLISH. Keep it to 1 short sentence. Never use code. If the user asks for the level/amount of smoke or gas, you MUST state the exact Gas Level number."
    user_prompt = f"Sensors: Temp {temp}°C, Humidity {hum}%, Gas Level: {gas_level}, Smoke Detected: {'Yes' if smoke == 'true' else 'No'}, Fire Detected: {'Yes' if fire == 'true' else 'No'}. The user said: '{text}'. Reply ONLY in ENGLISH."
    
    try:
        url = Config.OLLAMA_URL.replace("generate", "chat")
        payload = {
            "model": Config.OLLAMA_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "stream": False
        }
        response = requests.post(url, json=payload, timeout=30)
        
        if response.status_code == 200:
            return response.json().get("message", {}).get("content", "Yanıt okunamadı.").strip()
        else:
            logger.error(f"Ollama Hatası: {response.status_code}")
            return "Zeka modülüne ulaşılamıyor."
    except Exception as e:
        logger.error(f"Ollama Bağlantı Hatası: {e}")
        return "Yapay zeka sistemine bağlanılamadı."

@app.route('/health', methods=['GET'])
def health():
    """Quick check that the PC server is running."""
    return jsonify({"status": "ok", "service": "Forest Guard"})


@app.route('/stt', methods=['POST'])
def stt_endpoint():
    """ESP32'den gelen raw ses verisini metne çevirir, Ollama'ya sorar, yanıtı JSON döner."""
    audio_data = request.data
    
    # Header'lardan sensör verilerini al
    temp = request.headers.get("X-Temperature", "Bilinmiyor")
    hum = request.headers.get("X-Humidity", "Bilinmiyor")
    smoke = request.headers.get("X-Smoke", "false")
    fire = request.headers.get("X-Fire", "false")
    gas_level = request.headers.get("X-GasLevel", "Unknown")
    
    node_id = "node_1" # Varsayılan node

    # Gelen veriyi veritabanına kaydet
    try:
        insert_reading(node_id, {
            'temp': float(temp) if temp != "Bilinmiyor" else 0.0,
            'hum': float(hum) if hum != "Bilinmiyor" else 0.0,
            'fire': fire == "true",
            'smoke': smoke == "true",
            'mq2_raw': 0 # ESP32'den gönderilecek raw değer de eklenebilir
        })
    except Exception as e:
        logger.error(f"DB Kayıt Hatası: {e}")
    
    # Kritik durum kontrolü (Ollama'yı beklemeden acil müdahale)
    if fire == "true" or smoke == "true":
        msg = "WARNING! Fire or heavy smoke detected! Please evacuate the area immediately!"
        insert_alert(node_id, "emergency", "critical", "Fire/Smoke detected - Voice assistant alerted.")
        return jsonify({
            "text": "",
            "reply": msg,
            "command": "ALARM"
        })

    # Sesi WAV formatına çevir (SpeechRecognition için)
    wav_io = io.BytesIO()
    with wave.open(wav_io, 'wb') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2) # 16-bit
        wav_file.setframerate(16000)
        wav_file.writeframes(audio_data)
    
    wav_io.seek(0)
    
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(wav_io) as source:
            audio_content = recognizer.record(source)
            
        # Offline kullanım için sphinx kullanılabilir veya local Whisper entegre edilebilir.
        # Kolaylık açısından ve varsayılan olarak Google STT bırakılmıştır. 
        # (Tam offline için: pip install SpeechRecognition[pocketsphinx])
        text = recognizer.recognize_google(audio_content, language="en-US")
        logger.info(f"Kullanıcı Sesi: {text}")
        
        reply = send_to_ollama(text, temp, hum, smoke, fire, gas_level)
        logger.info(f"Ollama Yanıtı: {reply}")
        
        return jsonify({
            "text": text,
            "reply": reply,
            "command": ""
        })
    except sr.UnknownValueError:
        logger.warning("Ses anlaşılamadı.")
        return jsonify({"text": "", "reply": "I couldn't catch that, could you repeat?", "command": ""})
    except Exception as e:
        logger.error(f"STT Hatası: {e}")
        return jsonify({"text": "", "reply": "Speech recognition error.", "command": ""})

@app.route('/tts', methods=['POST'])
def tts_endpoint():
    """Ollama'nın ürettiği metni sese dönüştürüp ESP32'ye gönderir."""
    raw_text = request.data.decode('utf-8')
    try:
        # Eğer log ekranında unicode escape geldiyse (örn: \u00f6) bunu normal karaktere çevir
        text = raw_text.encode('utf-8').decode('unicode_escape')
    except:
        text = raw_text
        
    logger.info(f"TTS İsteği: {text}")
    
    try:
        # Flask multi-threading ile çalıştığı için pyttsx3 motoru (Windows COM objesi)
        # hatalarını önlemek adına TTS işlemini ayrı bir işlem (process) olarak çalıştırıyoruz.
        temp_wav = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.wav")
        worker_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts_worker.py")
        
        # Eğer text boşsa boş bir yanıt döndür
        if not text or text.strip() == "" or text.strip() == "\\":
            text = "I couldn't understand that."
            
        # Windows CMD üzerinden gönderirken Türkçe karakterlerin bozulmasını engellemek için Base64 kullanıyoruz.
        encoded_text = base64.b64encode(text.encode('utf-8')).decode('utf-8')
            
        subprocess.run([sys.executable, worker_script, encoded_text, temp_wav], check=True)
        
    except Exception as e:
        logger.error(f"pyttsx3 Worker Hatası: {e}")
        return "TTS Engine Error", 500
    
    # Çıktı wav dosyasının sadece veri kısmını (Header olmadan, raw PCM) okuyup döndür
    try:
        with wave.open(temp_wav, 'rb') as wav_file:
            pcm_data = wav_file.readframes(wav_file.getnframes())
            # pyttsx3 genelde 22050Hz veya 44100Hz üretir. ESP32 16000Hz bekler.
            # Profesyonel kullanımda SOX veya librosa ile resample edilmelidir.
            # Şu an standart olarak raw veriyi döndürüyoruz.
            return pcm_data, 200, {'Content-Type': 'application/octet-stream'}
    except Exception as e:
        logger.error(f"TTS Dosya Okuma Hatası: {e}")
        return "TTS Error", 500

if __name__ == '__main__':
    # Veritabanı tablolarını kontrol et ve oluştur
    init_db()
    
    # Flask sunucusunu başlat
    app.run(host='0.0.0.0', port=Config.SERVER_PORT, debug=False)
