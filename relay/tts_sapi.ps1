param(
    [Parameter(Mandatory=$true)][string]$TextFile,
    [Parameter(Mandatory=$true)][string]$OutFile
)
# Render the text in $TextFile to a WAV at $OutFile using the Windows
# built-in speech synthesizer (System.Speech / SAPI). No downloads,
# no cloud: the voice never leaves this machine.
Add-Type -AssemblyName System.Speech
$text = Get-Content -Raw -Path $TextFile
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$synth.SetOutputToWaveFile($OutFile)
$synth.Speak($text)
$synth.Dispose()
