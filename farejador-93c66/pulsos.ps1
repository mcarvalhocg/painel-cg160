# Gera pulsos de velocidade e grava o log do barramento ao mesmo tempo.
# Uso: powershell -ExecutionPolicy Bypass -File pulsos.ps1 -Porta COM4 -Hz 20 -Pulsos 100 [-Extra 10] [-Saida pulsos]
param([Parameter(Mandatory = $true)][string]$Porta, [Parameter(Mandatory = $true)][int]$Hz,
      [Parameter(Mandatory = $true)][int]$Pulsos, [int]$Extra = 10, [string]$Saida = "pulsos")
if ($Hz -lt 1 -or $Hz -gt 2000 -or $Pulsos -lt 1 -or $Pulsos -gt 20000) { throw "fora dos limites do firmware" }
$dir = Join-Path $PSScriptRoot "capturas"
New-Item -ItemType Directory -Force $dir | Out-Null
$arq = Join-Path $dir ("{0}-{1}Hz-{2}p-{3}.log" -f $Saida, $Hz, $Pulsos, (Get-Date -Format "yyyyMMdd-HHmmss"))
$sp = New-Object System.IO.Ports.SerialPort $Porta, 115200
$sp.DtrEnable = $true
$sp.ReadBufferSize = 1048576
$w = $null
try {
    $sp.Open(); Start-Sleep -Milliseconds 300; [void]$sp.ReadExisting()
    $w = New-Object System.IO.StreamWriter($arq, $false, (New-Object System.Text.UTF8Encoding($false)))
    $w.AutoFlush = $true
    $w.WriteLine("# inicio " + (Get-Date -Format "HH:mm:ss.fff") + " Hz=$Hz pulsos=$Pulsos")
    $sp.Write("a"); Start-Sleep -Milliseconds 100
    $sp.Write("n$Pulsos`r"); Start-Sleep -Milliseconds 150
    $sp.Write("f$Hz`r")
    $fim = (Get-Date).AddSeconds($Pulsos / $Hz + $Extra)
    while ((Get-Date) -lt $fim) { $w.Write($sp.ReadExisting()); Start-Sleep -Milliseconds 20 }
    $sp.Write("x"); Start-Sleep -Milliseconds 150
    $sp.Write("?"); Start-Sleep -Milliseconds 300
    $w.Write($sp.ReadExisting())
    $w.WriteLine("# fim " + (Get-Date -Format "HH:mm:ss.fff"))
}
finally {
    if ($sp.IsOpen) { try { $sp.Write("x") } catch {}; $sp.Close() }
    if ($w) { $w.Close() }
}
Get-Content $arq | Where-Object { $_ -notmatch '^\d+ R ' }
"arquivo: $arq"
