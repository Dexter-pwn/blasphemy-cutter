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
Write-Host "Blasphemy Stack Memory plugin installed into: $dst"
Write-Host "Start Cutter and open/analyse a binary: the 'Blasphemy — Stack Memory' dock will appear."
