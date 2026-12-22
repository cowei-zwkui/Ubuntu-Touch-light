@echo off
setlocal
set "LIGHT_USB_SSH_SCRIPT=%~f0"
set "LIGHT_USB_SSH_MODE=%~1"
set "LIGHT_USB_POWERSHELL=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
if exist "%SystemRoot%\Sysnative\WindowsPowerShell\v1.0\powershell.exe" set "LIGHT_USB_POWERSHELL=%SystemRoot%\Sysnative\WindowsPowerShell\v1.0\powershell.exe"
"%LIGHT_USB_POWERSHELL%" -NoLogo -NoProfile -Command "$t=[IO.File]::ReadAllText($env:LIGHT_USB_SSH_SCRIPT); $m='# POWERSHELL_START'; & ([ScriptBlock]::Create($t.Substring($t.LastIndexOf($m)+$m.Length)))"
set "LIGHT_USB_EXIT=%errorlevel%"
if not "%LIGHT_USB_EXIT%"=="0" pause
exit /b %LIGHT_USB_EXIT%
# POWERSHELL_START
# SPDX-License-Identifier: MIT
# Windows 10/11. Only the identified USB adapter may be configured.
$ErrorActionPreference = 'Stop'
try {
    if ($env:LIGHT_USB_SSH_MODE -eq '--help') {
        Write-Host 'Double-click to connect. Use --check for a noninteractive SSH check.'
        Write-Host 'Place id_ed25519 and known_hosts in keys beside this file.'
        exit 0
    }
    if ($env:LIGHT_USB_SSH_MODE -notin @('', '--check', $null)) {
        throw 'Supported argument: --check or --help.'
    }
    $lightCheck = $env:LIGHT_USB_SSH_MODE -eq '--check'
    $lightHere = [IO.Path]::GetDirectoryName($env:LIGHT_USB_SSH_SCRIPT)
    $lightHost = '172.16.42.1'
    if ($env:LIGHT_SSH_HOST) { $lightHost = $env:LIGHT_SSH_HOST }
    $lightLogin = 'root'
    if ($env:LIGHT_SSH_USER) { $lightLogin = $env:LIGHT_SSH_USER }
    $lightSshCommand = Get-Command ssh.exe -ErrorAction SilentlyContinue
    if (-not $lightSshCommand) { throw 'Install Windows OpenSSH Client from Optional Features, then run again.' }

    $lightUserKeyDir = Join-Path $env:USERPROFILE '.ssh\redmi-light'
    $lightSourceKey = $env:LIGHT_SSH_KEY
    if (-not $lightSourceKey) {
        $lightChoices = @(
            (Join-Path $lightHere 'linux-build\keys\id_ed25519'),
            (Join-Path $lightHere 'keys\id_ed25519'),
            (Join-Path $lightHere '..\private\ssh\id_ed25519'),
            (Join-Path $lightHere '..\..\linux-build\keys\id_ed25519'),
            (Join-Path $lightUserKeyDir 'id_ed25519')
        )
        $lightSourceKey = $lightChoices | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    }
    if (-not $lightSourceKey -or -not (Test-Path -LiteralPath $lightSourceKey -PathType Leaf)) {
        throw 'Private key missing. Copy id_ed25519 and known_hosts into keys beside this script.'
    }
    $lightSourceKey = (Resolve-Path -LiteralPath $lightSourceKey).Path
    $lightSourceKnown = $env:LIGHT_SSH_KNOWN_HOSTS
    if (-not $lightSourceKnown) { $lightSourceKnown = Join-Path ([IO.Path]::GetDirectoryName($lightSourceKey)) 'known_hosts' }
    if (-not (Test-Path -LiteralPath $lightSourceKnown -PathType Leaf)) { throw 'Pinned known_hosts file is missing.' }
    $lightSourceKnown = (Resolve-Path -LiteralPath $lightSourceKnown).Path

    # Use the current user's SID, so non-ASCII names and domain accounts work.
    $lightSid = [Security.Principal.WindowsIdentity]::GetCurrent().User
    New-Item -ItemType Directory -Path $lightUserKeyDir -Force | Out-Null
    $lightDirectoryAcl = New-Object Security.AccessControl.DirectorySecurity
    $lightDirectoryAcl.SetOwner($lightSid)
    $lightDirectoryAcl.SetAccessRuleProtection($true, $false)
    $lightDirectoryAcl.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule(
        $lightSid, 'FullControl', 'ContainerInherit, ObjectInherit', 'None', 'Allow')))
    Set-Acl -LiteralPath $lightUserKeyDir -AclObject $lightDirectoryAcl
    $lightKey = Join-Path $lightUserKeyDir 'id_ed25519'
    $lightKnown = Join-Path $lightUserKeyDir 'known_hosts'
    if ([IO.Path]::GetFullPath($lightSourceKey) -ine [IO.Path]::GetFullPath($lightKey)) {
        Copy-Item -LiteralPath $lightSourceKey -Destination $lightKey -Force
    }
    if ([IO.Path]::GetFullPath($lightSourceKnown) -ine [IO.Path]::GetFullPath($lightKnown)) {
        Copy-Item -LiteralPath $lightSourceKnown -Destination $lightKnown -Force
    }
    $lightFileAcl = New-Object Security.AccessControl.FileSecurity
    $lightFileAcl.SetOwner($lightSid)
    $lightFileAcl.SetAccessRuleProtection($true, $false)
    $lightFileAcl.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule($lightSid, 'FullControl', 'Allow')))
    Set-Acl -LiteralPath $lightKey -AclObject $lightFileAcl

    $lightAdapters = @()
    Write-Host 'Detecting Redmi USB network adapter...'
    for ($lightAttempt = 0; $lightAttempt -lt 20; $lightAttempt++) {
        if ($env:LIGHT_SSH_INTERFACE) {
            $lightAdapters = @(Get-NetAdapter -Name $env:LIGHT_SSH_INTERFACE -ErrorAction SilentlyContinue)
        } else {
            $lightAdapters = @(Get-CimInstance Win32_NetworkAdapter | Where-Object {
                $_.PNPDeviceID -match '^USB\\VID_1D6B&PID_0104' -and $_.InterfaceIndex
            })
        }
        if ($lightAdapters.Count -gt 0 -or $lightCheck) { break }
        Start-Sleep -Seconds 1
    }
    if ($lightAdapters.Count -ne 1) {
        throw 'No unique USB adapter. Boot Ubuntu Touch, connect a data cable and check the RNDIS driver; set LIGHT_SSH_INTERFACE if needed.'
    }
    $lightIndex = [int]$lightAdapters[0].InterfaceIndex
    if ($lightIndex -lt 1) { $lightIndex = [int]$lightAdapters[0].ifIndex }
    if ($lightIndex -lt 1) { throw 'Cannot determine the USB interface index.' }
    function Test-LightUsbAddress {
        return [bool](Get-NetIPAddress -InterfaceIndex $lightIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue |
            Where-Object { $_.IPAddress -eq '172.16.42.2' -and $_.PrefixLength -eq 24 })
    }
    for ($lightAttempt = 0; $lightAttempt -lt 10 -and -not (Test-LightUsbAddress); $lightAttempt++) {
        if ($lightCheck) { break }
        Start-Sleep -Seconds 1
    }
    if (-not (Test-LightUsbAddress)) {
        if ($lightCheck) { throw 'USB adapter has not obtained 172.16.42.2/24.' }
        Write-Host 'DHCP not ready. UAC may request permission to add a temporary address to this USB adapter only.'
        $lightNetworkCommand = '$ErrorActionPreference = ''Stop''; Set-NetIPInterface -InterfaceIndex {0} -AddressFamily IPv4 -Dhcp Disabled -PolicyStore ActiveStore; New-NetIPAddress -InterfaceIndex {0} -IPAddress 172.16.42.2 -PrefixLength 24 -AddressFamily IPv4 -PolicyStore ActiveStore -ErrorAction Stop | Out-Null' -f $lightIndex
        $lightPrincipal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
        if ($lightPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
            & ([ScriptBlock]::Create($lightNetworkCommand))
        } else {
            $lightChild = Start-Process -FilePath $env:LIGHT_USB_POWERSHELL -Verb RunAs -Wait -PassThru -ArgumentList @('-NoProfile', '-Command', ('"' + $lightNetworkCommand + '"'))
            if ($lightChild.ExitCode -ne 0) { throw 'USB address configuration was not completed.' }
        }
        if (-not (Test-LightUsbAddress)) { throw 'USB address is still unavailable.' }
    }
    # A config file avoids nested native-command quoting of paths with spaces.
    $lightConfig = Join-Path $lightUserKeyDir 'config'
    $lightKeyForConfig = $lightKey.Replace('\', '/')
    $lightKnownForConfig = $lightKnown.Replace('\', '/')
    $lightConfigText = @"
Host redmi-usb
    HostName $lightHost
    User $lightLogin
    IdentityFile "$lightKeyForConfig"
    UserKnownHostsFile "$lightKnownForConfig"
    IdentitiesOnly yes
    StrictHostKeyChecking yes
    PasswordAuthentication no
    ConnectTimeout 6
    ServerAliveInterval 10
    ServerAliveCountMax 3
"@
    [IO.File]::WriteAllText($lightConfig, $lightConfigText, (New-Object Text.UTF8Encoding($false)))
    Write-Host ('Connecting to {0}@{1} over USB...' -f $lightLogin, $lightHost)
    if ($lightCheck) {
        & $lightSshCommand.Source -F $lightConfig -o BatchMode=yes redmi-usb true
    } else {
        & $lightSshCommand.Source -F $lightConfig -t redmi-usb
    }
    exit $LASTEXITCODE
} catch {
    Write-Host ('USB SSH: ' + $_.Exception.Message) -ForegroundColor Red
    exit 1
}
