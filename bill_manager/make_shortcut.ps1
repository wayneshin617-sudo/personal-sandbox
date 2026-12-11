$ErrorActionPreference = "Stop"
$target = Join-Path $PSScriptRoot "start.bat"
$desktop = [Environment]::GetFolderPath("Desktop")
$link = Join-Path $desktop "고지서 관리.lnk"
$shell = New-Object -ComObject WScript.Shell
$sc = $shell.CreateShortcut($link)
$sc.TargetPath = $target
$sc.WorkingDirectory = Split-Path $PSScriptRoot -Parent
$sc.WindowStyle = 7
$sc.IconLocation = "$env:SystemRoot\System32\imageres.dll,76"
$sc.Description = "고지서 관리"
$sc.Save()
Write-Host "바탕화면에 '고지서 관리' 아이콘을 만들었습니다: $link"
