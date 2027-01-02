[CmdletBinding()]
param(
    [string]$InstallerPath = "",
    [string]$InstallDir = "",
    [string]$WorkDir = "",
    [string]$ProfileDir = ""
)

$ErrorActionPreference = "Stop"

function Invoke-Process {
    param(
        [string]$FilePath,
        [string[]]$ArgumentList
    )
    $Process = Start-Process -FilePath $FilePath -ArgumentList $ArgumentList -Wait -PassThru
    if ($Process.ExitCode -ne 0) {
        throw "Command failed with exit code $($Process.ExitCode): $FilePath $ArgumentList"
    }
}

function Install-Pinke {
    Invoke-Process -FilePath $InstallerPath -ArgumentList @(
        "/VERYSILENT",
        "/SUPPRESSMSGBOXES",
        "/NORESTART",
        "/DIR=`"$InstallDir`""
    )
    if (-not (Test-Path (Join-Path $InstallDir "pinke.exe"))) {
        throw "The installer did not create pinke.exe"
    }
    if (-not (Test-Path $ShortcutPath)) {
        throw "The installer did not create the Start menu shortcut"
    }
}

function Invoke-SelfTest {
    param([string]$ResultName)
    $ResultPath = Join-Path $WorkDir $ResultName
    $Process = Start-Process -FilePath (Join-Path $InstallDir "pinke.exe") -ArgumentList @(
        "--self-test",
        "`"$ResultPath`"",
        "--profile",
        "`"$ProfileDir`""
    ) -Wait -PassThru
    $ExitCode = $Process.ExitCode
    if (Test-Path $ResultPath) {
        $Result = Get-Content -Raw $ResultPath | ConvertFrom-Json
    } else {
        $Result = $null
    }
    if ($ExitCode -ne 0 -or $null -eq $Result -or $Result.status -ne "passed") {
        $Details = if ($null -ne $Result) { $Result | ConvertTo-Json -Depth 8 } else { "No JSON result" }
        throw "Installed self-test failed with exit code ${ExitCode}: $Details"
    }
    if ($Result.version -ne $ExpectedVersion) {
        throw "Installed version '$($Result.version)' does not match installer version '$ExpectedVersion'"
    }
    Write-Output $ResultPath
}

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
if ([string]::IsNullOrWhiteSpace($InstallerPath)) {
    $InstallerPath = Get-ChildItem (Join-Path $Root "dist\installer") -Filter "PinkeSetup-*-x64.exe" |
        Sort-Object Name -Descending |
        Select-Object -First 1 -ExpandProperty FullName
}
if ([string]::IsNullOrWhiteSpace($InstallDir)) {
    $InstallDir = Join-Path $env:LOCALAPPDATA "Programs\pinke"
}
if ([string]::IsNullOrWhiteSpace($WorkDir)) {
    $TempRoot = if ($env:RUNNER_TEMP) { $env:RUNNER_TEMP } else { $env:TEMP }
    $WorkDir = Join-Path $TempRoot "pinke-installer-smoke"
}
if ([string]::IsNullOrWhiteSpace($ProfileDir)) {
    $ProfileDir = Join-Path $WorkDir "profile"
}
if ([string]::IsNullOrWhiteSpace($InstallerPath) -or -not (Test-Path $InstallerPath)) {
    throw "Installer not found: $InstallerPath"
}
$InstallerName = [System.IO.Path]::GetFileName($InstallerPath)
$VersionMatch = [regex]::Match($InstallerName, '^PinkeSetup-(?<version>.+)-x64\.exe$')
if (-not $VersionMatch.Success) {
    throw "Installer filename does not match PinkeSetup-<version>-x64.exe: $InstallerName"
}
$ExpectedVersion = $VersionMatch.Groups["version"].Value

$ProgramsDir = [Environment]::GetFolderPath([Environment+SpecialFolder]::Programs)
$ShortcutPath = Join-Path $ProgramsDir "pinke\pinke.lnk"
$UninstallShortcutPath = Join-Path $ProgramsDir "pinke\Uninstall pinke.lnk"

if (Test-Path $WorkDir) {
    Remove-Item -Recurse -Force $WorkDir
}
New-Item -ItemType Directory -Force -Path $WorkDir | Out-Null

Push-Location $WorkDir
try {
    Install-Pinke
    Invoke-SelfTest "first.json" | Out-Null

    $Uninstaller = Join-Path $InstallDir "unins000.exe"
    Invoke-Process -FilePath $Uninstaller -ArgumentList @("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART")
    if (Test-Path (Join-Path $InstallDir "pinke.exe")) {
        throw "Uninstall left pinke.exe behind"
    }
    if ((Test-Path $ShortcutPath) -or (Test-Path $UninstallShortcutPath)) {
        throw "Uninstall left Start menu shortcuts behind"
    }
    if (-not (Test-Path (Join-Path $ProfileDir "pinke.db"))) {
        throw "Uninstall removed the isolated per-user database"
    }

    Install-Pinke
    Invoke-SelfTest "second.json" | Out-Null
    Write-Output "Installed artifact smoke tests passed: $InstallerPath"
} finally {
    Pop-Location
}
