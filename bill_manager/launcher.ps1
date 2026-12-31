$ErrorActionPreference = "Stop"
$Host.UI.RawUI.WindowTitle = "고지서 관리 (이 창을 닫으면 프로그램이 끝납니다)"
Set-Location (Split-Path $PSScriptRoot -Parent)

function Find-Python {
    if (Get-Command py -ErrorAction SilentlyContinue) { return @("py", "-3") }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    # WindowsApps 안의 python.exe는 설치 안내용 가짜 파일이다
    if ($cmd -and $cmd.Source -notlike "*WindowsApps*") { return @($cmd.Source) }
    # 방금 설치해서 PATH에 아직 없는 경우
    $found = Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1
    if ($found) { return @($found.FullName) }
    return $null
}

try {
    $py = Find-Python
    if (-not $py) {
        Add-Type -AssemblyName System.Windows.Forms
        [System.Windows.Forms.MessageBox]::Show(
            "Python이 설치되어 있지 않습니다.`n`n열리는 페이지에서 Python을 설치해 주세요.`n설치 첫 화면에서 'Add python.exe to PATH'를 꼭 체크해 주세요.",
            "고지서 관리") | Out-Null
        Start-Process "https://www.python.org/downloads/"
        exit 1
    }
    $exe = $py[0]
    $pre = @($py | Select-Object -Skip 1)
    Write-Host "필요한 구성요소를 확인하는 중입니다..."
    & $exe @pre -m pip install --quiet --disable-pip-version-check -r "bill_manager\requirements.txt"
    & $exe @pre -m bill_manager
    if ($LASTEXITCODE -ne 0) { throw "프로그램이 오류로 끝났습니다 (코드 $LASTEXITCODE)." }
}
catch {
    Write-Host ""
    Write-Host "문제가 생겼습니다: $_" -ForegroundColor Red
    Read-Host "엔터를 누르면 창이 닫힙니다"
}
