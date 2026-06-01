import sys
import base64
import pyttsx3

if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(1)
    
    try:
        # Gelen metni Base64'ten çöz (Windows karakter bozulmalarını önler)
        text = base64.b64decode(sys.argv[1]).decode('utf-8')
        output_file = sys.argv[2]
        
        engine = pyttsx3.init()
        
        # İngilizce sesi bul ve seç
        voices = engine.getProperty('voices')
        for voice in voices:
            if 'EN' in voice.id.upper() or 'English' in voice.name or 'David' in voice.name or 'Zira' in voice.name:
                engine.setProperty('voice', voice.id)
                break
                
        engine.setProperty('rate', 150)
        engine.save_to_file(text, output_file)
        engine.runAndWait()
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
