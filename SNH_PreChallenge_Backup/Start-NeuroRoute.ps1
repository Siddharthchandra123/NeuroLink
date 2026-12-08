param([ValidateSet('Backend','Frontend')][string]$Service='Backend', [string]$Python)
$ErrorActionPreference = 'Stop'
if (!$Python) {
    $Python = @("$PSScriptRoot\.venv\Scripts\python.exe","$PSScriptRoot\..\neuroroute\.venv\Scripts\python.exe") | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
    if (!$Python) { $Python = 'python' }
}
$names = @('PYTHONDONTWRITEBYTECODE','NEUROROUTE_OPENAI_ENABLED','NEUROROUTE_GEMINI_ENABLED',
    'NEUROROUTE_ANTHROPIC_ENABLED','NEUROROUTE_MUSE_ENABLED','NEUROROUTE_OLLAMA_ENABLED',
    'NEUROROUTE_OLLAMA_MODEL','OLLAMA_BASE_URL')
$previous = @{}
foreach ($name in $names) { $previous[$name] = [Environment]::GetEnvironmentVariable($name,'Process') }
Push-Location "$PSScriptRoot\source"
try {
    $env:PYTHONDONTWRITEBYTECODE = '1'
    if ($Service -eq 'Backend') {
        foreach ($provider in 'OPENAI','GEMINI','ANTHROPIC','MUSE') {
            Set-Item "Env:NEUROROUTE_${provider}_ENABLED" 'false'
        }
        $env:NEUROROUTE_OLLAMA_ENABLED = 'true'
        $env:OLLAMA_BASE_URL = 'http://127.0.0.1:11434/v1'
        if (!$env:NEUROROUTE_OLLAMA_MODEL) { $env:NEUROROUTE_OLLAMA_MODEL = 'qwen2.5:7b' }
        & $Python -m uvicorn neuroroute.api:app --host 127.0.0.1 --port 8010
    } else {
        & $Python -m uvicorn console.server:app --host 127.0.0.1 --port 8510
    }
    if ($LASTEXITCODE) { throw "Service exited with code $LASTEXITCODE" }
} finally {
    Pop-Location
    foreach ($name in $names) { [Environment]::SetEnvironmentVariable($name,$previous[$name],'Process') }
}
