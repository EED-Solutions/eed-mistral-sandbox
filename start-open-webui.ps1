Set-Location -LiteralPath $PSScriptRoot

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker CLI was not found. Install Docker Desktop and ensure docker.exe is on PATH."
}

& docker info *> $null
$dockerInfoExitCode = $LASTEXITCODE

if ($dockerInfoExitCode -ne 0) {
    Write-Host "Starting Docker Desktop..."
    & docker desktop start
    $desktopStartExitCode = $LASTEXITCODE

    $deadline = [DateTime]::UtcNow.AddMinutes(3)
    do {
        Start-Sleep -Seconds 2
        & docker info *> $null
        $dockerInfoExitCode = $LASTEXITCODE
    } while ($dockerInfoExitCode -ne 0 -and [DateTime]::UtcNow -lt $deadline)

    if ($dockerInfoExitCode -ne 0) {
        throw "Docker Engine did not become ready within three minutes (docker desktop start exit code: $desktopStartExitCode)."
    }

    if ($desktopStartExitCode -ne 0) {
        Write-Warning "docker desktop start returned exit code $desktopStartExitCode, but the engine is available."
    }
}

Write-Host "Building and starting Open WebUI..."
& docker compose up --build --detach open-webui
if ($LASTEXITCODE -ne 0) {
    throw "Could not build or start the Open WebUI container (exit code: $LASTEXITCODE)."
}

Write-Host "Enter the vault passphrase when prompted. Keep this window open while using Open WebUI."
$browserJob = Start-Job -ArgumentList "http://localhost:3000" -ScriptBlock {
    param($url)

    $deadline = [DateTime]::UtcNow.AddMinutes(5)
    while ([DateTime]::UtcNow -lt $deadline) {
        $client = [System.Net.Sockets.TcpClient]::new()
        try {
            $client.Connect("127.0.0.1", 3000)
            Start-Process $url
            return $true
        } catch [System.Net.Sockets.SocketException] {
            Start-Sleep -Seconds 2
        } finally {
            $client.Dispose()
        }
    }

    return $false
}

try {
    & docker compose exec --interactive --tty open-webui bash /usr/local/bin/open-webui-entrypoint
    $webUiExitCode = $LASTEXITCODE
} finally {
    if ($browserJob.State -eq "Running") {
        Stop-Job -Job $browserJob
    }
    $browserOpened = Receive-Job -Job $browserJob -ErrorAction SilentlyContinue
    if ($browserJob.State -eq "Failed") {
        $browserError = $browserJob.ChildJobs[0].JobStateInfo.Reason
        Write-Warning "Failed to open the browser: $browserError"
    } elseif ($browserOpened -notcontains $true) {
        Write-Warning "Open WebUI did not become reachable; the browser was not opened."
    }
    Remove-Job -Job $browserJob -Force
}

exit $webUiExitCode
