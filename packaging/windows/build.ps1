[CmdletBinding()]
param(
    [string]$PythonExecutable = "python",
    [string]$InnoCompiler = ""
)

$ErrorActionPreference = "Stop"

function Invoke-Process {
    param(
        [string]$FilePath,
        [string[]]$ArgumentList
    )
    & $FilePath @ArgumentList
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed with exit code ${LASTEXITCODE}: $FilePath $ArgumentList"
    }
}

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$SharedDir = Join-Path $PSScriptRoot "..\shared"
$BuildDir = Join-Path $Root "build"
$VenvDir = Join-Path $BuildDir "packaging-venv"
$DistDir = Join-Path $Root "dist"
$InstallerDir = Join-Path $DistDir "installer"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$SpecPath = Join-Path $PSScriptRoot "pinke.spec"
$NoticesPath = Join-Path $BuildDir "THIRD_PARTY_NOTICES.txt"

Push-Location $Root
try {
    Invoke-Process -FilePath $PythonExecutable -ArgumentList @("-m", "venv", $VenvDir)
    Invoke-Process -FilePath $VenvPython -ArgumentList @("-m", "pip", "install", "--upgrade", "pip")
    Invoke-Process -FilePath $VenvPython -ArgumentList @("-m", "pip", "install", "--editable", $Root)
    Invoke-Process -FilePath $VenvPython -ArgumentList @("-m", "pip", "install", "-r", (Join-Path $SharedDir "requirements.txt"))
    Invoke-Process -FilePath $VenvPython -ArgumentList @((Join-Path $SharedDir "generate_notices.py"), "--output", $NoticesPath)

    $Version = [string](& $VenvPython -c "from pinke import __version__; print(__version__)")
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($Version)) {
        throw "Could not determine the pinke version"
    }

    if ([string]::IsNullOrWhiteSpace($InnoCompiler)) {
        $Command = Get-Command "ISCC.exe" -ErrorAction SilentlyContinue
        if ($null -ne $Command) {
            $InnoCompiler = $Command.Source
        } else {
            $Candidates = @(
                "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
                "${env:ProgramFiles}\Inno Setup 6\ISCC.exe",
                "${env:LocalAppData}\Programs\Inno Setup 6\ISCC.exe",
                "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
                "${env:ProgramFiles}\Inno Setup 7\ISCC.exe"
            )
            $InnoCompiler = $Candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
        }
    }
    if ([string]::IsNullOrWhiteSpace($InnoCompiler) -or -not (Test-Path $InnoCompiler)) {
        throw "Inno Setup ISCC.exe was not found. Install Inno Setup or pass -InnoCompiler."
    }

    Invoke-Process -FilePath $VenvPython -ArgumentList @(
        "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--workpath", (Join-Path $BuildDir "pyinstaller"),
        "--distpath", $DistDir,
        $SpecPath
    )
    Invoke-Process -FilePath $InnoCompiler -ArgumentList @("/DAppVersion=$Version", (Join-Path $PSScriptRoot "pinke.iss"))

    $Installer = Join-Path $InstallerDir "PinkeSetup-$Version-x64.exe"
    if (-not (Test-Path $Installer)) {
        throw "Expected installer was not created: $Installer"
    }
    Write-Output $Installer
} finally {
    Pop-Location
}
