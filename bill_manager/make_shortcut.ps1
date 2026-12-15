$ErrorActionPreference = "Stop"
$desktop = [Environment]::GetFolderPath("Desktop")
$shell = New-Object -ComObject WScript.Shell

$legacy = Join-Path $HOME "고지서관리"
if ((Test-Path (Join-Path $legacy "고지서기록.db")) -or (Test-Path (Join-Path $legacy "bills.db"))) {
    $dataDir = $legacy
} else {
    $dataDir = Join-Path ([Environment]::GetFolderPath("MyDocuments")) "고지서관리"
}
New-Item -ItemType Directory -Force -Path (Join-Path $dataDir "전월 자료") | Out-Null

$app = $shell.CreateShortcut((Join-Path $desktop "고지서 관리.lnk"))
$app.TargetPath = Join-Path $PSScriptRoot "고지서 관리 실행.bat"
$app.WorkingDirectory = $PSScriptRoot
$app.WindowStyle = 7
$app.IconLocation = "$env:SystemRoot\System32\imageres.dll,76"
$app.Description = "고지서 관리 프로그램"
$app.Save()

$data = $shell.CreateShortcut((Join-Path $desktop "고지서 자료.lnk"))
$data.TargetPath = $dataDir
$data.Description = "전월 자료와 월별 고지서 파일이 있는 폴더"
$data.Save()

Write-Host "바탕화면에 아이콘 두 개를 만들었습니다."
Write-Host "  고지서 관리 : 프로그램 실행"
Write-Host "  고지서 자료 : $dataDir"
Write-Host "                (전월 자료 폴더에 예전 달 엑셀을 넣어 두세요)"
