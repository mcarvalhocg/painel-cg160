# Roda km simulados em lotes de pulsos e para depois de N gravacoes na posicao 0 do hodometro (0x09C).
# Uso: powershell -ExecutionPolicy Bypass -File rodar-km.ps1 -Porta COM4 [-Hz 2000] [-Blocos 1] [-MaxKm 40]
param([Parameter(Mandatory = $true)][string]$Porta, [int]$Hz = 2000, [int]$Blocos = 1, [double]$MaxKm = 40, [int]$PulsosKm = 34000)
$dir = Join-Path $PSScriptRoot "capturas"
New-Item -ItemType Directory -Force $dir | Out-Null
$arq = Join-Path $dir ("rodar-km-{0}.log" -f (Get-Date -Format "yyyyMMdd-HHmmss"))
$maxPulsos = [long]($MaxKm * $PulsosKm)
$sp = New-Object System.IO.Ports.SerialPort $Porta, 115200
$sp.DtrEnable = $true; $sp.NewLine = "`n"; $sp.ReadTimeout = 200
$w = $null; $total = [long]0; $zeros = 0; $kms = 0; $buf = ""
try {
    $sp.Open(); Start-Sleep -Milliseconds 300; [void]$sp.ReadExisting()
    $w = New-Object System.IO.StreamWriter($arq, $false, (New-Object System.Text.UTF8Encoding($false))); $w.AutoFlush = $true
    $w.WriteLine("# inicio " + (Get-Date -Format "HH:mm:ss.fff") + " Hz=$Hz blocos=$Blocos maxkm=$MaxKm")
    $sp.Write("w"); Start-Sleep -Milliseconds 100
    $sp.Write("n20000`r"); Start-Sleep -Milliseconds 100
    $sp.Write("f$Hz`r")
    while ($zeros -lt $Blocos -and $total -lt $maxPulsos) {
        $buf += $sp.ReadExisting()
        while (($i = $buf.IndexOf("`n")) -ge 0) {
            $l = $buf.Substring(0, $i).TrimEnd("`r"); $buf = $buf.Substring($i + 1)
            $w.WriteLine((Get-Date -Format "HH:mm:ss.fff") + " " + $l)
            if ($l -match '^PULSOS fim: (\d+)') {
                $total += [long]$Matches[1]
                if ($zeros -lt $Blocos -and $total -lt $maxPulsos) { $sp.Write("f$Hz`r") }
            }
            elseif ($l -match ' W (0[9A-D][0-9A-F]) ') {
                $a = [Convert]::ToInt32($Matches[1], 16)
                if ($a -ge 0x9C -and $a -le 0xDA) { $kms++; Write-Host "$(Get-Date -Format T) km gravado: $l"; if ($a -eq 0x9C) { $zeros++ } }
                else { Write-Host "$(Get-Date -Format T) outra gravacao: $l" }
            }
        }
        Start-Sleep -Milliseconds 20
    }
}
finally {
    if ($sp.IsOpen) { $sp.Write("x"); Start-Sleep -Milliseconds 300; $rest = $sp.ReadExisting(); if ($w) { $w.Write($rest) }; $sp.Close() }
    if ($w) { $w.WriteLine("# fim " + (Get-Date -Format "HH:mm:ss.fff") + " pulsos_aprox=$total kms=$kms zeros=$zeros"); $w.Close() }
}
"pulsos (lotes completos)=$total  km gravados=$kms  posicao0=$zeros  arquivo: capturas\197121Split-Path $arq -Leaf)"
