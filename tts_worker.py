import sys
import base64
import subprocess
import os

if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(1)
    
    try:
        # Gelen metni Base64'ten çöz
        text = base64.b64decode(sys.argv[1]).decode('utf-8')
        output_file = sys.argv[2]
        
        # PowerShell scriptini oluştur
        ps_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts_ps.ps1")
        with open(ps_script, 'w', encoding='utf-8') as f:
            f.write("param([string]$text, [string]$outfile)\n")
            f.write("Add-Type -AssemblyName System.Speech\n")
            f.write("$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer\n")
            f.write("$synth.SelectVoiceByHints('Male', 'None', 0, 'en-US')\n")
            f.write("$synth.SetOutputToWaveFile($outfile)\n")
            f.write("$synth.Speak($text)\n")
            f.write("$synth.Dispose()\n")
            
        # PowerShell'i çağır
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass", "-File", ps_script, "-text", text, "-outfile", output_file], check=True)
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
