param([string]$Voice='Microsoft Zira Desktop', [Parameter(Mandatory=$true)][string]$AudioDirectory)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
$root=Split-Path $PSScriptRoot
$cues=Get-Content -Raw -Encoding utf8 "$root\demo\cues.json" | ConvertFrom-Json
New-Item -ItemType Directory -Force $AudioDirectory | Out-Null
$synth=New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $synth.SelectVoice($Voice)
    foreach($cue in $cues) {
        $synth.SetOutputToWaveFile((Join-Path $AudioDirectory ($cue[2]+'.wav')))
        $synth.Speak([string]$cue[4])
        $synth.SetOutputToNull()
    }
} finally { $synth.Dispose() }
