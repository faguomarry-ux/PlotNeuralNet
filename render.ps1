param(
    [Parameter(Position = 0)]
    [string]$Spec = "examples/ModernPINN/navier_stokes.toml",
    [Parameter(Position = 1)]
    [string]$Output = ""
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$LocalPython = Join-Path $ProjectRoot ".venv/Scripts/python.exe"
$Python = if (Test-Path -LiteralPath $LocalPython) { $LocalPython } else { "python" }
$Arguments = @("-m", "plotneuralnet", "render", $Spec)
if ($Output) { $Arguments += @("--output", $Output) }

Push-Location $ProjectRoot
try {
    & $Python @Arguments
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
finally {
    Pop-Location
}

