param(
    [string]$Version = 'v2.4.1'
)

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$versionNumber = $Version.TrimStart('v')
$zipName = "Cutter-$Version-Windows-x86_64.zip"
$url = "https://github.com/rizinorg/cutter/releases/download/$Version/$zipName"
$vendor = Join-Path $here 'vendor'
$zipPath = Join-Path $vendor $zipName
$bundle = Join-Path $here 'BlasphemyCutter'

if (-not (Test-Path $bundle)) {
    New-Item -ItemType Directory -Force -Path $vendor | Out-Null
    if (-not (Test-Path $zipPath)) {
        Write-Host "Downloading $url ..."
        curl.exe -L --fail --retry 2 -o $zipPath $url
        if ($LASTEXITCODE -ne 0) { throw "Download failed" }
    }
    $tmp = Join-Path $vendor 'extract'
    New-Item -ItemType Directory -Force -Path $tmp | Out-Null
    tar.exe -xf $zipPath -C $tmp
    $inner = Get-ChildItem $tmp -Directory | Select-Object -First 1
    if (-not $inner) { throw "Unexpected archive layout" }
    Move-Item $inner.FullName $bundle
    Remove-Item $tmp -Recurse -Force
}

$pyPlugins = Join-Path $bundle 'plugins\python'
New-Item -ItemType Directory -Force -Path $pyPlugins | Out-Null
$target = Join-Path $pyPlugins 'blasphemy_stack'
if (Test-Path $target) { Remove-Item $target -Recurse -Force }
Copy-Item (Join-Path $here 'plugins\blasphemy_stack') $target -Recurse
Get-ChildItem -Path $target -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force

# Install the Rizin/Cutter colour theme where Cutter looks for custom themes
$themeDir = Join-Path $env:USERPROFILE '.local\share\cons'
New-Item -ItemType Directory -Force -Path $themeDir | Out-Null
Copy-Item (Join-Path $here 'plugins\blasphemy_stack\assets\blasphemy') (Join-Path $themeDir 'blasphemy') -Force

Write-Host "Blasphemy Cutter is ready: $(Join-Path $bundle 'cutter.exe')"
