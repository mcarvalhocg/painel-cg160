# Captura o farejador em arquivo. Uso: powershell -ExecutionPolicy Bypass -File capturar.ps1 -Porta COM4 -Saida boot -Segundos 60
param([Parameter(Mandatory = $true)][string]$Porta, [string]$Saida = "captura", [int]$Segundos = 60)
$dir = Join-Path $PSScriptRoot "capturas"
New-Item -ItemType Directory -Force $dir | Out-Null
$arq = Join-Path $dir ("{0}-{1}.log" -f $Saida, (Get-Date -Format "yyyyMMdd-HHmmss"))
$sp = New-Object System.IO.Ports.SerialPort $Porta, 115200
$sp.DtrEnable = $true
$sp.ReadBufferSize = 1048576
$w = $null
try {
    $sp.Open()
    Start-Sleep -Milliseconds 300
    [void]$sp.ReadExisting()
    $w = New-Object System.IO.StreamWriter($arq, $false, (New-Object System.Text.UTF8Encoding($false)))
    $w.AutoFlush = $true
    $sp.Write("z"); Start-Sleep -Milliseconds 100
    $sp.Write("a"); Start-Sleep -Milliseconds 100
    $sp.Write("?")
    $fim = (Get-Date).AddSeconds($Segundos)
    while ((Get-Date) -lt $fim) { $w.Write($sp.ReadExisting()); Start-Sleep -Milliseconds 20 }
    $sp.Write("?"); Start-Sleep -Milliseconds 200
    $sp.Write("d"); Start-Sleep -Milliseconds 800
    $w.Write($sp.ReadExisting())
}
finally {
    if ($w) { $w.Close() }
    if ($sp.IsOpen) { $sp.Close() }
}
"arquivo: capturas\197121Split-Path $arq -Leaf)"
