# CLI do cérebro no PowerShell. Uso: .\bin\cerebro.ps1 <comando> [opções]
$cli = Join-Path $PSScriptRoot "cerebrolib\cli.py"
if (Get-Command py -ErrorAction SilentlyContinue) { & py -3 -I $cli @args } else { & python -I $cli @args }
exit $LASTEXITCODE
