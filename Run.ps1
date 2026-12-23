param([switch]$TestOnly, [switch]$Export)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $exe = 'python'
    $prefix = @()
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $exe = 'py'
        $prefix = @('-3')
    }
    & $exe @prefix -m unittest -v
    if ($LASTEXITCODE -ne 0) { throw 'Tests failed. Review the output above.' }
    if ($TestOnly) { return }
    if ($Export) { & $exe @prefix run.py --export }
    else { & $exe @prefix run.py --serve }
    if ($LASTEXITCODE -ne 0) { throw 'Demo failed.' }
} finally {
    Pop-Location
}
