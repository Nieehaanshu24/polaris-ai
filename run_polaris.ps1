$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $Root 'polaris'
$FrontendDir = Join-Path $Root 'frontend'
$BackendUrl = 'http://127.0.0.1:8000/api/health'
$FrontendUrl = 'http://127.0.0.1:5173'

function Test-Url {
  param(
    [string]$Url,
    [int]$TimeoutSeconds = 2
  )
  try {
    Invoke-WebRequest -Uri $Url -TimeoutSec $TimeoutSeconds -UseBasicParsing | Out-Null
    return $true
  } catch {
    return $false
  }
}

function Wait-ForService {
  param(
    [string]$Name,
    [string]$Url,
    [int]$TimeoutSeconds = 120
  )

  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  while ((Get-Date) -lt $deadline) {
    if (Test-Url -Url $Url) {
      Write-Host "$Name is ready at $Url"
      return
    }
    Start-Sleep -Seconds 2
  }

  throw "$Name did not become ready within $TimeoutSeconds seconds."
}

Write-Host 'Starting Polaris backend...'
Start-Process -FilePath 'cmd.exe' -WorkingDirectory $BackendDir -ArgumentList '/k', 'python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000'

Write-Host 'Starting Polaris frontend...'
Start-Process -FilePath 'cmd.exe' -WorkingDirectory $FrontendDir -ArgumentList '/k', 'npm run dev -- --host 0.0.0.0 --port 5173'

Write-Host 'Waiting for services to become healthy...'
Wait-ForService -Name 'Backend' -Url $BackendUrl
Wait-ForService -Name 'Frontend' -Url $FrontendUrl

Write-Host 'Launching browser...'
Start-Process $FrontendUrl

Write-Host 'Polaris is up.'
