param([ValidateSet('Backend','Frontend')][string]$Service='Backend',[string]$Python,[string]$MediaPython)
$ErrorActionPreference='Stop'
if (!$Python) {
    $Python=@("$PSScriptRoot\.venv\Scripts\python.exe","$PSScriptRoot\..\neuroroute\.venv\Scripts\python.exe") | Where-Object {Test-Path -LiteralPath $_} | Select-Object -First 1
    if (!$Python) {$Python='python'}
}
$names='NEUROROUTE_BACKEND','NEUROROUTE_MEDIA_PYTHON','PYTHONDONTWRITEBYTECODE','NEUROROUTE_OLLAMA_ENABLED','OLLAMA_BASE_URL'
$previous=@{}
foreach($name in $names){$previous[$name]=[Environment]::GetEnvironmentVariable($name,'Process')}
Push-Location "$PSScriptRoot\source"
try {
    $env:PYTHONDONTWRITEBYTECODE='1'
    $env:NEUROROUTE_BACKEND='http://127.0.0.1:8011'
    if($MediaPython){$env:NEUROROUTE_MEDIA_PYTHON=$MediaPython}
    if($Service -eq 'Backend'){
        $env:NEUROROUTE_OLLAMA_ENABLED='true'
        $env:OLLAMA_BASE_URL='http://127.0.0.1:11434/v1'
        & $Python -m uvicorn neuroroute.api:app --host 127.0.0.1 --port 8011
    }
    else {& $Python -m uvicorn console.server:app --host 127.0.0.1 --port 8511}
    if($LASTEXITCODE){throw "Service exited with code $LASTEXITCODE"}
}finally{
    Pop-Location
    foreach($name in $names){[Environment]::SetEnvironmentVariable($name,$previous[$name],'Process')}
}
