[CmdletBinding()]
param(
    [ValidateRange(1024, 65535)]
    [int]$Port = 18080,
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false

function Wait-Until {
    param([scriptblock]$Condition, [int]$Seconds, [string]$Message)

    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    do {
        if (& $Condition) { return }
        Start-Sleep -Seconds 2
    } while ($timer.Elapsed.TotalSeconds -lt $Seconds)

    throw $Message
}

$repo = Split-Path -Parent $PSScriptRoot
$kubeConfigPath = Join-Path (Split-Path -Parent $repo) 'iv-calico.kubeconfig'
if (!(Test-Path -LiteralPath $kubeConfigPath -PathType Leaf)) {
    throw "The saved kind kubeconfig is missing at $kubeConfigPath."
}

$docker = (Get-Command docker.exe -ErrorAction Stop).Source
$kubectl = (Get-Command kubectl.exe -ErrorAction Stop).Source
$dockerContext = 'desktop-linux'
$cluster = 'kind-iv-calico-stage'
$node = 'iv-calico-stage-control-plane'
$registry = 'iv-acceptance-registry'
$namespace = 'idea-validator'
$ingressNamespace = 'idea-validator-ingress'
$kube = @('--kubeconfig', $kubeConfigPath, '--context', $cluster)
$baseUrl = "http://127.0.0.1:$Port"
$url = "$baseUrl/ui/"

$dockerReady = {
    try {
        & $docker --context $dockerContext version --format '{{.Server.Version}}' 2>$null | Out-Null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    }
}
if (!(& $dockerReady)) {
    Write-Host 'Starting Docker Desktop and waiting for its Linux engine...'
    & $docker desktop start --detach
    Wait-Until $dockerReady 180 'The Docker Desktop Linux engine did not become ready.'
}

Write-Host 'Starting the saved kind cluster and local image registry...'
& $docker --context $dockerContext start $registry $node | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw 'Could not start the saved kind node and registry. Check that both containers exist in Docker Desktop.'
}

Wait-Until {
    try {
        $result = & $kubectl @kube --request-timeout=5s get node $node -o json 2>$null
        if ($LASTEXITCODE -ne 0) { return $false }
        $ready = (($result -join [Environment]::NewLine) | ConvertFrom-Json).status.conditions |
            Where-Object { $_.type -eq 'Ready' }
        return ($ready.status -eq 'True')
    } catch {
        return $false
    }
} 180 'The kind control-plane node did not become ready.'

Write-Host 'Waiting for the fine-tuned scoring service...'
& $kubectl @kube -n $namespace rollout status deployment/scoring --timeout=300s
if ($LASTEXITCODE -ne 0) { throw 'The scoring deployment did not become ready.' }

$modelProbe = @'
import json
from urllib.request import urlopen

with urlopen("http://127.0.0.1:8000/model-status", timeout=10) as response:
    print(json.dumps(json.load(response)))
'@
$result = $modelProbe | & $kubectl @kube -n $namespace exec -i deployment/scoring -- python -
if ($LASTEXITCODE -ne 0) { throw 'Could not check the scoring backend.' }
$model = ($result -join [Environment]::NewLine) | ConvertFrom-Json
if (!$model.primary_configured -or $model.primary_backend -ne 'fine-tuned-lora@m10') {
    throw "The scoring deployment reports backend $($model.primary_backend). Expected fine-tuned-lora@m10."
}
Write-Host "Fine-tuned scorer $($model.primary_backend) is ready."

& $kubectl @kube -n $namespace rollout status deployment/gateway --timeout=180s
if ($LASTEXITCODE -ne 0) { throw 'The application gateway did not become ready.' }
& $kubectl @kube -n $ingressNamespace rollout status deployment/traefik --timeout=120s
if ($LASTEXITCODE -ne 0) { throw 'The Kubernetes ingress did not become ready.' }

$listeners = @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
foreach ($listener in $listeners) {
    $owner = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)"
    if ($owner.Name -ne 'kubectl.exe' -or
        $owner.CommandLine -notmatch 'port-forward' -or
        $owner.CommandLine -notmatch [regex]::Escape($cluster) -or
        $owner.CommandLine -notmatch [regex]::Escape($ingressNamespace) -or
        $owner.CommandLine -notmatch 'svc/traefik') {
        throw "Port $Port is already in use. Use -Port to select another port."
    }
}

$forward = $null
if ($listeners.Count -eq 0) {
    $state = Join-Path $repo '.staging-state'
    $null = New-Item -ItemType Directory -Path $state -Force
    $errorLog = Join-Path $state "start-kubernetes-$Port.err.log"
    $forwardOptions = @{
        FilePath = $kubectl
        ArgumentList = @(
            '--kubeconfig', ('"{0}"' -f $kubeConfigPath), '--context', $cluster,
            '-n', $ingressNamespace, 'port-forward', '--address', '127.0.0.1',
            'svc/traefik', "${Port}:8000"
        )
        WindowStyle = 'Hidden'
        RedirectStandardOutput = Join-Path $state "start-kubernetes-$Port.log"
        RedirectStandardError = $errorLog
        PassThru = $true
    }
    $forward = Start-Process @forwardOptions
} else {
    Write-Host "Reusing the Kubernetes port-forward on port $Port."
}

try {
    Wait-Until {
        if ($forward -and $forward.HasExited) {
            throw "The port-forward exited. See $errorLog for details."
        }
        try {
            $ready = Invoke-RestMethod -Uri "$baseUrl/api/ready" -TimeoutSec 4
            if ($ready.service -ne 'gateway' -or $ready.status -ne 'ready') { return $false }
            $page = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 4
            return ($page.StatusCode -eq 200 -and $page.Content -match '<title>Idea Validator</title>')
        } catch {
            return $false
        }
    } 60 "The UI and API did not become reachable at $baseUrl."
} catch {
    if ($forward -and !$forward.HasExited) {
        Stop-Process -Id $forward.Id -ErrorAction SilentlyContinue
    }
    throw
}

Write-Host "Idea Validator is ready at $url"
if (!$NoBrowser) { Start-Process $url }
