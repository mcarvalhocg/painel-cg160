# Le a EEPROM 93Cxx pelo Pico (firmware leitor-93c66) N vezes, compara e salva .bin
# Uso:  powershell -ExecutionPolicy Bypass -File ler-eeprom.ps1 -Porta COM5 [-Chip 66] [-Org auto|8|16] [-Vezes 3] [-Saida dump]
param(
    [Parameter(Mandatory = $true)][string]$Porta,
    [int]$Chip = 66,
    [string]$Org = "16",
    [int]$Vezes = 3,
    [string]$Saida = "dump-93c$Chip"
)

$sp = New-Object System.IO.Ports.SerialPort $Porta, 115200, 'None', 8, 'One'
$sp.DtrEnable = $true          # o stdio USB do Pico so envia com DTR ativo
$sp.NewLine = "`n"
$sp.ReadTimeout = 10000
$sp.Open()
Start-Sleep -Milliseconds 300
$sp.DiscardInBuffer()

function Send-Cmd([string]$c) {
    $sp.Write("$c`r")
    $out = @()
    while ($true) {
        $l = $sp.ReadLine().TrimEnd("`r")
        if ($l -eq "OK") { break }
        $out += $l
    }
    return $out
}

Send-Cmd "chip $Chip" | Write-Host
Send-Cmd "org $Org" | Write-Host

$tamanho = @{46=128;56=256;66=512;76=1024;86=2048}[$Chip]
$ruim = $false
$hashes = @()
for ($i = 1; $i -le $Vezes; $i++) {
    $lines = Send-Cmd "d"
    $bytes = New-Object System.Collections.Generic.List[byte]
    $crc = ""
    foreach ($l in $lines) {
        if ($l -match '^[0-9A-F]{4}:') {
            foreach ($h in ($l.Substring(5).Trim() -split '\s+')) { $bytes.Add([Convert]::ToByte($h, 16)) }
        } elseif ($l -match '^END CRC32=(\w+)') { $crc = $Matches[1] }
        elseif ($l -match '^(BEGIN|AVISO)') { Write-Host $l }
    }
    $f = "$Saida-$i.bin"
    [System.IO.File]::WriteAllBytes((Join-Path (Get-Location) $f), $bytes.ToArray())
    if ($bytes.Count -ne $tamanho) { Write-Host "Leitura INCOMPLETA: $($bytes.Count) de $tamanho bytes" -ForegroundColor Red; $ruim = $true }
    elseif (($bytes | Select-Object -Unique).Count -eq 1) { Write-Host "Todos os bytes iguais: ligacao errada ou chip vazio" -ForegroundColor Red; $ruim = $true }
    Write-Host ("Leitura {0}: {1} bytes  CRC32={2}  -> {3}" -f $i, $bytes.Count, $crc, $f)
    $hashes += (Get-FileHash (Join-Path (Get-Location) $f)).Hash
}
$sp.Close()

if (-not $ruim -and @($hashes | Select-Object -Unique).Count -eq 1) {
    Copy-Item "$Saida-1.bin" "$Saida.bin" -Force
    Write-Host "TODAS AS LEITURAS IGUAIS. Arquivo final: $Saida.bin" -ForegroundColor Green
} else {
    Write-Host "LEITURAS INVALIDAS OU DIFERENTES! Verifique contatos/alimentacao/RESET do MCU antes de confiar no dump." -ForegroundColor Red
}
