$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function Invoke-Checked {
    param([string]$Command, [string[]]$Arguments)
    & $Command @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed: $Command $($Arguments -join ' ')"
    }
}

$dockerInfo = & docker info --format '{{.ServerVersion}}' 2>$null
if ($LASTEXITCODE -ne 0) {
    $desktop = 'C:\Program Files\Docker\Docker\Docker Desktop.exe'
    if (-not (Test-Path $desktop)) {
        throw 'Docker Desktop is required. Install it and start it, then try again.'
    }
    Start-Process -FilePath $desktop
    $ready = $false
    for ($i = 0; $i -lt 90; $i++) {
        Start-Sleep -Seconds 2
        $dockerInfo = & docker info --format '{{.ServerVersion}}' 2>$null
        if ($LASTEXITCODE -eq 0) {
            $ready = $true
            break
        }
    }
    if (-not $ready) {
        throw 'Docker Desktop did not become ready. Start it manually and retry.'
    }
}

$credentialFile = Join-Path $PSScriptRoot '.env.local'
if (-not (Test-Path $credentialFile)) {
    $volumeExists = $null -ne (& docker volume ls --quiet --filter 'name=^cinemalink-neo4j-data$')
    if ($volumeExists) {
        throw 'The local password file is missing while the CinemaLink database volume exists. Restore .env.local; the database was not changed.'
    }
    $bytes = New-Object byte[] 24
    $random = [Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $random.GetBytes($bytes)
    }
    finally {
        $random.Dispose()
    }
    $password = [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
    "NEO4J_PASSWORD=$password" | Set-Content -Path $credentialFile -Encoding ascii
}

$passwordLine = Get-Content $credentialFile | Where-Object { $_ -match '^NEO4J_PASSWORD=' } | Select-Object -First 1
if (-not $passwordLine) {
    throw '.env.local must contain NEO4J_PASSWORD.'
}
$password = $passwordLine.Substring('NEO4J_PASSWORD='.Length)
if ($password.Length -lt 20 -or $password -notmatch '^[A-Za-z0-9_-]+$') {
    throw '.env.local contains an invalid NEO4J_PASSWORD. Use at least 20 letters, digits, underscores, or hyphens.'
}

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    Invoke-Checked 'py' @('-3.12', '-m', 'venv', '.venv')
}
if (-not (Test-Path $python)) {
    throw 'Python 3.12 is required. Install it and retry.'
}
Invoke-Checked $python @('-m', 'pip', 'install', '--only-binary=:all:', '-r', 'requirements-live.txt', '--extra-index-url', 'https://abetlen.github.io/llama-cpp-python/whl/cpu')

$modelDirectory = Join-Path $PSScriptRoot 'models'
$modelPath = Join-Path $modelDirectory 'Qwen3-4B-Q4_K_M.gguf'
$partialPath = Join-Path $modelDirectory 'Qwen3-4B-Q4_K_M.gguf.partial'
$expectedModelSize = 2497280256
$expectedModelHash = '7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5'
New-Item -ItemType Directory -Force -Path $modelDirectory | Out-Null
if ((-not (Test-Path $modelPath)) -or (Get-Item $modelPath).Length -ne $expectedModelSize) {
    if (Test-Path $partialPath) {
        Remove-Item $partialPath
    }
    $modelUrl = 'https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/bc640142c66e1fdd12af0bd68f40445458f3869b/Qwen3-4B-Q4_K_M.gguf'
    Invoke-Checked 'curl.exe' @('-fL', '--retry', '3', $modelUrl, '-o', $partialPath)
    if ((Get-Item $partialPath).Length -ne $expectedModelSize) {
        throw 'The downloaded Qwen model has an unexpected size.'
    }
    Move-Item -Force $partialPath $modelPath
}
$modelHash = (Get-FileHash -Algorithm SHA256 $modelPath).Hash.ToLowerInvariant()
if ($modelHash -ne $expectedModelHash) {
    throw 'The Qwen model checksum does not match the published file.'
}

Invoke-Checked 'docker' @('compose', '--env-file', '.env.local', 'up', '-d')

$env:NEO4J_URI = 'bolt://127.0.0.1:17687'
$env:NEO4J_USER = 'neo4j'
$env:NEO4J_PASSWORD = $password
$ready = $false
for ($i = 0; $i -lt 90; $i++) {
    $neo4jLogs = & docker logs --tail 30 cinemalink-neo4j 2>$null
    if ($LASTEXITCODE -eq 0 -and ($neo4jLogs -match 'Started\.')) {
        $ready = $true
        break
    }
    Start-Sleep -Seconds 2
}
if (-not $ready) {
    throw 'Neo4j did not finish starting. Check its container logs with: docker logs cinemalink-neo4j'
}

Invoke-Checked $python @('-X', 'utf8', '-m', 'backend.import_neo4j')
& $python '-X' 'utf8' 'app.py' '--live' '--open'
if ($LASTEXITCODE -ne 0) {
    throw 'CinemaLink stopped with an error.'
}
