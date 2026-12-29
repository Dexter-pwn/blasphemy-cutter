param(
    [string]$PluginRoot = (Join-Path $env:APPDATA 'rizin\cutter\plugins\python')
)

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$src = Join-Path $here 'plugins\blasphemy_stack'
$dst = Join-Path $PluginRoot 'blasphemy_stack'

if (-not (Test-Path $src)) { throw "Plugin not found: $src" }
New-Item -ItemType Directory -Force -Path $PluginRoot | Out-Null
if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
Copy-Item $src $dst -Recurse
Get-ChildItem -Path $dst -Recurse -Directory -Filter '__pycache__' -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force

# Install the Rizin/Cutter colour theme (the plugin also refreshes it at startup)
$themeDir = Join-Path $env:USERPROFILE '.local\share\cons'
New-Item -ItemType Directory -Force -Path $themeDir | Out-Null
Copy-Item (Join-Path $src 'assets\blasphemy') (Join-Path $themeDir 'blasphemy') -Force

Write-Host "Blasphemy Stack Memory plugin installed into: $dst"
Write-Host "Blasphemy colour theme installed into: $themeDir"
Write-Host "Start Cutter and open/analyse a binary: the paper/red Blasphemy theme and 'Blasphemy - Stack Memory' dock will appear."
