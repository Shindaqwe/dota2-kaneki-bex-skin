param(
    [string]$DotaPath = "C:\Program Files (x86)\Steam\steamapps\common\dota 2 beta",
    [string]$ModSrcDir = "$PSScriptRoot\..\mod_src",
    [string]$OutVpk = "$PSScriptRoot\..\build\pak01_dir.vpk"
)

$vpkExe = Join-Path $DotaPath "game\bin\win64\vpk.exe"
if (-not (Test-Path $vpkExe)) {
    Write-Error "vpk.exe не найден по пути: $vpkExe. Укажи -DotaPath к своей папке dota 2 beta."
    exit 1
}

$outDir = Split-Path $OutVpk -Parent
if (-not (Test-Path $outDir)) {
    New-Item -ItemType Directory -Path $outDir -Force | Out-Null
}

$resolvedSrc = (Resolve-Path $ModSrcDir).Path
Write-Host "Упаковка $resolvedSrc -> $OutVpk ..."
& $vpkExe $resolvedSrc

$generatedVpk = "$resolvedSrc.vpk"
if (Test-Path $generatedVpk) {
    Move-Item -Path $generatedVpk -Destination $OutVpk -Force
    Write-Host "Готово! VPK сохранён: $OutVpk" -ForegroundColor Green
} else {
    Write-Error "Не удалось найти собранный VPK: $generatedVpk"
    exit 1
}
