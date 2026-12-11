# 고지서 관리 설치·업데이트. PowerShell에서 아래 한 줄을 실행한다.
#   irm https://raw.githubusercontent.com/wayneshin617-sudo/personal-sandbox/cursor/bill-manager-db1e/bill_manager/install.ps1 -OutFile "$env:TEMP\gojiseo.ps1"; powershell -ExecutionPolicy Bypass -File "$env:TEMP\gojiseo.ps1"
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$branch = if ($env:GOJISEO_BRANCH) { $env:GOJISEO_BRANCH } else { "cursor/bill-manager-db1e" }
$base = "https://raw.githubusercontent.com/wayneshin617-sudo/personal-sandbox/$branch/bill_manager"
$root = if ($env:GOJISEO_HOME) { $env:GOJISEO_HOME } else { Join-Path $env:LOCALAPPDATA "고지서관리프로그램" }
$app = Join-Path $root "bill_manager"
$files = @(
    "__init__.py", "__main__.py", "server.py", "store.py", "workbook.py", "requirements.txt", "README.md",
    "launcher.ps1", "make_shortcut.ps1", "install.ps1", "고지서 관리 실행.bat", "바탕화면 아이콘 만들기.bat",
    "static/index.html", "static/app.css", "static/app.js"
)

function Find-Python {
    if (Get-Command py -ErrorAction SilentlyContinue) { return @("py", "-3") }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -notlike "*WindowsApps*") { return @($cmd.Source) }
    $found = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1
    if ($found) { return @($found.FullName) }
    return $null
}

try {
    Write-Host "1/4 프로그램 파일을 받는 중입니다... ($root)"
    New-Item -ItemType Directory -Force -Path (Join-Path $app "static") | Out-Null
    $tmp = Join-Path $root "받는중"
    New-Item -ItemType Directory -Force -Path (Join-Path $tmp "static") | Out-Null
    foreach ($f in $files) {
        $url = $base + "/" + (($f -split "/" | ForEach-Object { [uri]::EscapeDataString($_) }) -join "/")
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile (Join-Path $tmp $f)
    }
    # GitHub raw 파일은 LF 줄바꿈이라 cmd용 bat은 CRLF로 바꾼다 (bat 내용은 ASCII)
    Get-ChildItem $tmp -Filter *.bat | ForEach-Object {
        $text = [IO.File]::ReadAllText($_.FullName) -replace "`r?`n", "`r`n"
        [IO.File]::WriteAllText($_.FullName, $text, [Text.Encoding]::ASCII)
    }
    foreach ($f in $files) { Move-Item -Force (Join-Path $tmp $f) (Join-Path $app $f) }
    Remove-Item -Recurse -Force $tmp

    Write-Host "2/4 Python을 확인하는 중입니다..."
    $py = Find-Python
    if (-not $py) {
        if (Get-Command winget -ErrorAction SilentlyContinue) {
            Write-Host "    Python이 없어 설치합니다. 잠시 기다려 주세요."
            winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Host
            $py = Find-Python
        }
        if (-not $py) {
            Start-Process "https://www.python.org/downloads/"
            throw "Python을 설치하지 못했습니다. 열린 페이지에서 Python을 설치한 뒤('Add python.exe to PATH' 체크) 이 명령을 다시 실행해 주세요."
        }
    }
    $exe = $py[0]
    $pre = @($py | Select-Object -Skip 1)

    Write-Host "3/4 필요한 구성요소(openpyxl)를 설치하는 중입니다..."
    & $exe @pre -m pip install --quiet --disable-pip-version-check --user -r (Join-Path $app "requirements.txt")
    if ($LASTEXITCODE -ne 0) { throw "구성요소 설치에 실패했습니다 (인터넷 연결을 확인해 주세요)." }

    Write-Host "4/4 바탕화면 아이콘을 만드는 중입니다..."
    & (Join-Path $app "make_shortcut.ps1")

    Write-Host ""
    Write-Host "설치가 끝났습니다. 바탕화면의 '고지서 관리'를 두 번 누르면 시작합니다." -ForegroundColor Green
    Write-Host "같은 명령을 다시 실행하면 최신 버전으로 업데이트됩니다. 입력한 자료는 그대로 남습니다."
    if ((Read-Host "지금 실행할까요? (Y/N)") -match "^[Yy예ㅛ]") {
        Start-Process (Join-Path $app "고지서 관리 실행.bat") -WorkingDirectory $app -WindowStyle Minimized
    }
}
catch {
    Write-Host ""
    Write-Host "설치 중 문제가 생겼습니다: $_" -ForegroundColor Red
    Read-Host "엔터를 누르면 창이 닫힙니다"
}
