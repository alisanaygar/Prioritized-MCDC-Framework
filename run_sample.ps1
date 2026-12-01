param (
    [string]$SampleName = 'sample_new',
    [switch]$SkipStatic
)

$ErrorActionPreference = 'Stop'
[console]::OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host '=============================================='
Write-Host 'MC/DC Prioritization Framework - Sample Runner'
Write-Host '=============================================='
Write-Host "Sample: $SampleName"
Write-Host ''

$ResultsDir = "results/$SampleName"
if (-not (Test-Path $ResultsDir)) {
    New-Item -ItemType Directory -Force -Path $ResultsDir | Out-Null
}

$PythonExe = 'python'
if (Get-Command 'python' -ErrorAction SilentlyContinue) {
    $PythonExe = 'python'
} elseif (Get-Command 'python3' -ErrorAction SilentlyContinue) {
    $PythonExe = 'python3'
}

$env:PYTHONIOENCODING = 'utf-8'

if ($SkipStatic) {
    & $PythonExe scripts/playbook.py --sample $SampleName --skip-static
} else {
    & $PythonExe scripts/playbook.py --sample $SampleName
}

Write-Host ''
Write-Host 'Running statistical analysis...'
& $PythonExe analysis/statistical_analysis.py --output-dir $ResultsDir

Write-Host ''
Write-Host 'Generating publication-ready figures...'
& $PythonExe analysis/plots.py --output-dir $ResultsDir

if (Test-Path 'config/config.yaml') {
    Copy-Item -Path 'config/config.yaml' -Destination $ResultsDir -Force
}

Write-Host ''
Write-Host '=============================================='
Write-Host "Sample complete: $ResultsDir"
Write-Host '=============================================='
Write-Host ''
Write-Host 'Files generated:'
Get-ChildItem $ResultsDir | Select-Object Name, Length, LastWriteTime
