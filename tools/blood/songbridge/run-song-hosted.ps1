# Experimental SongBridge .28 gate; exact shared R5 process-only SDK bootstrap reused.
param(
  [Parameter(Mandatory=$true)][string]$Scratch,
  [Parameter(Mandatory=$true)][string]$Checkout
)
$ErrorActionPreference = 'Stop'
$Shared = Join-Path (Split-Path -Parent $PSScriptRoot) 'shared'
$Kit = Join-Path $Shared 'windows'
$Engine = Join-Path $Shared 'engine'
$Version = '0.0.28'
$Proof = Join-Path $Scratch 'proof'
$Archive = Join-Path $Scratch "blood-$Version-windows-x86_64.zip"
if (!(Test-Path -LiteralPath (Join-Path $Proof 'receipt.json'))) { throw 'Missing actual first-stage compiler fixture receipt' }
$VsWhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
if (!(Test-Path -LiteralPath $VsWhere)) { throw 'Microsoft C++ build tools missing: no native qualification' }
$VS = (& $VsWhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath | Select-Object -First 1)
if (!$VS) { throw 'Visual Studio x64 target toolchain not installed; no native qualification' }
$DevCmd = Join-Path $VS 'Common7\Tools\VsDevCmd.bat'
$HostArch = 'x64'
# This is only linker/toolchain setup, not host-architecture evidence.
$Setup = 'call "{0}" -no_logo -arch=x64 -host_arch={1} >nul && set' -f $DevCmd,$HostArch
$Lines = & $env:ComSpec /d /c $Setup
if ($LASTEXITCODE -ne 0) { throw 'x64-target Visual Studio environment initialization failed; no native qualification' }
$Allowed = 'PATH','INCLUDE','LIB','LIBPATH','VSINSTALLDIR','VCINSTALLDIR','VCToolsInstallDir','WindowsSdkDir','WindowsSDKVersion','UniversalCRTSdkDir','UCRTVersion','VSCMD_ARG_TGT_ARCH'
foreach ($Line in $Lines) {
  if ($Line -match '^([^=]+)=(.*)$' -and $Allowed -contains $Matches[1]) {
    [Environment]::SetEnvironmentVariable($Matches[1],$Matches[2],'Process')
  }
}
if ($env:VSCMD_ARG_TGT_ARCH -ne 'x64') { throw 'Wrong SDK target architecture' }
$Clang = Get-Command clang.exe -CommandType Application -ErrorAction Stop | Select-Object -First 1
Get-Command lld-link.exe -CommandType Application -ErrorAction Stop | Out-Null
$env:BLOOD_CC = $Clang.Source
$PythonName = if ($env:pythonLocation) { Join-Path $env:pythonLocation 'python.exe' } else { 'python.exe' }
$Python = Get-Command -Name $PythonName -CommandType Application -ErrorAction Stop | Select-Object -First 1
& $Python.Source -c 'import sys; assert sys.version_info >= (3,11)'
if ($LASTEXITCODE -ne 0) { throw 'Python 3.11+ required' }
$Output = Join-Path $Scratch 'songbridge-component'
& $Python.Source -B (Join-Path $PSScriptRoot 'run_song_windows_component.py') --checkout $Checkout --foundation-dir $Kit --engine-dir $Engine --generic-proof $Proof --archive $Archive --out $Output
$Status = $LASTEXITCODE
$Receipt = Join-Path $Output 'receipt.json'
# Public-runner review surface receives only the sanitized receipt, never executable or raw logs.
if ($env:GITHUB_STEP_SUMMARY -and (Test-Path -LiteralPath $Receipt)) {
  Add-Content -LiteralPath $env:GITHUB_STEP_SUMMARY -Value '### Experimental SongBridge x64 CLI: file-backed and live-pipe gates; full release held'
  Add-Content -LiteralPath $env:GITHUB_STEP_SUMMARY -Value '~~~json'
  Get-Content -LiteralPath $Receipt | Add-Content -LiteralPath $env:GITHUB_STEP_SUMMARY
  Add-Content -LiteralPath $env:GITHUB_STEP_SUMMARY -Value '~~~'
}
exit $Status
