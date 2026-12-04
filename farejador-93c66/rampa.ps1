# Teste de rampa: mede ate que frequencia o painel conta 1 km por volta corretamente.
# Para cada frequencia, envia ~KmPorPasso km em lotes e mede o intervalo real entre
# gravacoes de km (enderecos 0x09C..0x0DA), pelo carimbo de microssegundos do firmware.
# Compara os pulsos/km efetivos com a base (~34000). Quando subir muito, achamos o limite.
# Uso: powershell -ExecutionPolicy Bypass -File rampa.ps1 -Porta COM4
param([Parameter(Mandatory = $true)][string]$Porta,
      [int[]]$Hz = @(1000, 2000, 3000, 4000, 6000, 8000, 10000, 12000, 15000, 20000),
      [int]$KmPorPasso = 6, [int]$PulsosKm = 34000, [int]$Lote = 20000)
$dir = Join-Path $PSScriptRoot "capturas"
New-Item -ItemType Directory -Force $dir | Out-Null
$arq = Join-Path $dir ("rampa-{0}.log" -f (Get-Date -Format "yyyyMMdd-HHmmss"))
$sp = New-Object System.IO.Ports.SerialPort $Porta, 115200
$sp.DtrEnable = $true; $sp.ReadTimeout = 300; $sp.ReadBufferSize = 1048576
$w = New-Object System.IO.StreamWriter($arq, $false, (New-Object System.Text.UTF8Encoding($false))); $w.AutoFlush = $true
"{0,-7} {1,-5} {2,-9} {3,-11} {4,-11} {5}" -f "Hz", "kms", "int.med(s)", "pulsos/km", "km/h_efet", "situacao" | Tee-Object -Variable hdr | Out-Host
$w.WriteLine($hdr)
try {
    $sp.Open(); Start-Sleep -Milliseconds 300; [void]$sp.ReadExisting()
    $sp.Write("w"); Start-Sleep -Milliseconds 100
    foreach ($f in $Hz) {
        $alvo = $KmPorPasso * $PulsosKm
        $enviados = 0
        $ts = New-Object System.Collections.Generic.List[double]
        $buf = ""
        while ($enviados -lt $alvo) {
            $sp.Write("n$Lote`r"); Start-Sleep -Milliseconds 60
            $sp.Write("f$f`r")
            $fimLote = $false
            while (-not $fimLote) {
                try { $buf += $sp.ReadExisting() } catch {}
                while (($i = $buf.IndexOf("`n")) -ge 0) {
                    $l = $buf.Substring(0, $i).TrimEnd("`r"); $buf = $buf.Substring($i + 1)
                    $w.WriteLine("$f $l")
                    if ($l -match '^(\d+) W (0[9A-D][0-9A-F]) ') {
                        $a = [Convert]::ToInt32($Matches[2], 16)
                        if ($a -ge 0x9C -and $a -le 0xDA) { $ts.Add([double]$Matches[1]) }
                    }
                    elseif ($l -match '^PULSOS fim') { $fimLote = $true }
                }
                Start-Sleep -Milliseconds 10
            }
            $enviados += $Lote
        }
        # intervalos entre gravacoes consecutivas de km (us -> s), mediana
        $int = for ($k = 1; $k -lt $ts.Count; $k++) { ($ts[$k] - $ts[$k - 1]) / 1e6 }
        $int = @($int | Where-Object { $_ -gt 0 } | Sort-Object)
        if ($int.Count -ge 1) {
            $med = $int[[int]($int.Count / 2)]
            $ppk = [int]($f * $med)
            $kmh = [math]::Round(3600 / $med, 1)
            $sit = if ($ppk -lt $PulsosKm * 1.15) { "ok" } else { "PERDENDO PULSOS" }
        }
        else { $med = 0; $ppk = 0; $kmh = 0; $sit = "sem gravacao" }
        $linha = "{0,-7} {1,-5} {2,-9} {3,-11} {4,-11} {5}" -f $f, $ts.Count, ([math]::Round($med, 3)), $ppk, $kmh, $sit
        $linha | Out-Host
        $w.WriteLine("# " + $linha)
    }
}
finally {
    if ($sp.IsOpen) { $sp.Write("x"); Start-Sleep -Milliseconds 200; $sp.Close() }
    $w.Close()
}
"arquivo: capturas\$(Split-Path $arq -Leaf)"
