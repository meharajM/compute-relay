$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$appDir = Join-Path $repoRoot "desktop-app"
$runtimeVersion = (Get-Content -Raw -LiteralPath (Join-Path $appDir "python-runtime-version")).Trim()
$uvVersion = (Get-Content -Raw -LiteralPath (Join-Path $appDir "uv-build-version")).Trim()
$requirements = Join-Path $appDir "python-runtime-windows-requirements.txt"
$runtimeStage = Join-Path $appDir "build/python-runtime"
$work = Join-Path $env:TEMP ("compute-relay-python-" + [guid]::NewGuid().ToString("N"))
$stageTemp = $null
$oldPythonInstallDir = $env:UV_PYTHON_INSTALL_DIR
$hadPythonInstallDir = Test-Path Env:UV_PYTHON_INSTALL_DIR

if ($runtimeVersion -notmatch '^3\.\d+\.\d+$') { throw "Invalid pinned Python runtime version: $runtimeVersion" }
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw "Install uv $uvVersion to stage the pinned CPython $runtimeVersion runtime."
}
$uvVersionOutput = (uv --version).Trim()
$uvVersionPattern = '^uv ' + [regex]::Escape($uvVersion) + '($|\s)'
if ($uvVersionOutput -notmatch $uvVersionPattern) {
    throw "uv $uvVersion is required; found '$uvVersionOutput'."
}

New-Item -ItemType Directory -Path $work -Force | Out-Null
try {
    $managed = Join-Path $work "managed"
    $runtime = Join-Path $work "runtime"
    New-Item -ItemType Directory -Path $managed, $runtime -Force | Out-Null
    $env:UV_PYTHON_INSTALL_DIR = $managed

    uv python install $runtimeVersion
    if ($LASTEXITCODE -ne 0) { throw "Could not install the pinned CPython runtime." }
    $interpreter = (uv python find --managed-python --no-project $runtimeVersion).Trim()
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $interpreter -PathType Leaf)) {
        throw "Could not locate the pinned CPython interpreter."
    }
    $pythonHome = (& $interpreter -c "import sys; print(sys.prefix)").Trim()
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $pythonHome -PathType Container)) {
        throw "Could not inspect the managed CPython runtime."
    }
    Get-ChildItem -LiteralPath $pythonHome -Force | Copy-Item -Destination $runtime -Recurse -Force

    $python = Join-Path $runtime "python.exe"
    if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
        throw "The pinned CPython runtime has no root python.exe."
    }
    & $python -c "import ssl, sys, sysconfig; assert sys.version_info[:3] == tuple(map(int, '$runtimeVersion'.split('.'))); assert sysconfig.get_platform().endswith('win-amd64'); print(sys.version)"
    if ($LASTEXITCODE -ne 0) { throw "The staged CPython runtime failed its Windows x64 check." }
    uv pip install --python $python --require-hashes --requirements-file $requirements
    if ($LASTEXITCODE -ne 0) { throw "Could not install the pinned Windows DNS-SD dependencies." }
    & $python -c "import ifaddr, zeroconf; assert zeroconf.__version__ == '0.154.1'; print('Windows DNS-SD runtime ready:', zeroconf.__version__)"
    if ($LASTEXITCODE -ne 0) { throw "The Windows DNS-SD runtime failed its import check." }
    $zeroconfLicense = Join-Path $runtime "Lib/site-packages/zeroconf-0.154.1.dist-info/licenses/COPYING"
    if (-not (Test-Path -LiteralPath $zeroconfLicense -PathType Leaf)) {
        throw "The bundled zeroconf runtime is missing its LGPL license file."
    }

    $relocated = Join-Path $work "relocated-runtime"
    New-Item -ItemType Directory -Path $relocated | Out-Null
    Get-ChildItem -LiteralPath $runtime -Force | Copy-Item -Destination $relocated -Recurse -Force
    & (Join-Path $relocated "python.exe") -c "import sys, zeroconf; print('Relocation check passed:', sys.prefix, zeroconf.__version__)"
    if ($LASTEXITCODE -ne 0) { throw "The relocated Python runtime failed its import check." }

    $buildDir = Join-Path $appDir "build"
    New-Item -ItemType Directory -Path $buildDir -Force | Out-Null
    $stageTemp = Join-Path $buildDir (".compute-relay-runtime-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $stageTemp | Out-Null
    Get-ChildItem -LiteralPath $runtime -Force | Copy-Item -Destination $stageTemp -Recurse -Force
    Set-Content -LiteralPath (Join-Path $stageTemp ".compute-relay-staged-runtime") -Value "managed by Compute Relay build" -NoNewline

    if (Test-Path -LiteralPath $runtimeStage) {
        $stageInfo = Get-Item -LiteralPath $runtimeStage -Force
        if (($stageInfo.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
            throw "Refusing to replace a reparse-point runtime staging directory: $runtimeStage"
        }
        if (-not (Test-Path -LiteralPath (Join-Path $runtimeStage ".compute-relay-staged-runtime") -PathType Leaf)) {
            throw "Refusing to replace an unmarked runtime staging directory: $runtimeStage"
        }
        $oldStage = Join-Path $buildDir (".compute-relay-runtime-old-" + [guid]::NewGuid().ToString("N"))
        Move-Item -LiteralPath $runtimeStage -Destination $oldStage
        try {
            Move-Item -LiteralPath $stageTemp -Destination $runtimeStage
            $stageTemp = $null
        } catch {
            Move-Item -LiteralPath $oldStage -Destination $runtimeStage
            throw
        }
        Remove-Item -LiteralPath $oldStage -Recurse -Force
    } else {
        Move-Item -LiteralPath $stageTemp -Destination $runtimeStage
        $stageTemp = $null
    }
} finally {
    if ($stageTemp -and (Test-Path -LiteralPath $stageTemp)) {
        Remove-Item -LiteralPath $stageTemp -Recurse -Force
    }
    if (Test-Path -LiteralPath $work) {
        Remove-Item -LiteralPath $work -Recurse -Force
    }
    if ($hadPythonInstallDir) { $env:UV_PYTHON_INSTALL_DIR = $oldPythonInstallDir }
    else { Remove-Item Env:UV_PYTHON_INSTALL_DIR -ErrorAction SilentlyContinue }
}
