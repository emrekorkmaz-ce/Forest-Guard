param([string]$text, [string]$outfile)
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$synth.SelectVoiceByHints('Male', 'None', 0, 'en-US')
$synth.SetOutputToWaveFile($outfile)
$synth.Speak($text)
$synth.Dispose()
