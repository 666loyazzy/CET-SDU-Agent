param([Parameter(Mandatory=$true)][string]$Ffmpeg, [int]$Limit=0, [int]$Workers=4)
$ErrorActionPreference = 'Stop'
$catalogPath = Join-Path (Split-Path -Parent $PSScriptRoot) 'speech_service/word_assets/catalog.json'
$assetPath = Split-Path -Parent $catalogPath
$destination = Join-Path $assetPath 'references'
New-Item -ItemType Directory -Force -Path $destination | Out-Null
$items = (Get-Content -LiteralPath $catalogPath -Raw | ConvertFrom-Json).items
if ($Limit -gt 0) { $items = @($items | Select-Object -First $Limit) }
$outcomes = 0..($Workers-1) | ForEach-Object -Parallel {
    $slot = $_
    $source = $using:items
    $dir = $using:destination
    $binary = $using:Ffmpeg
    $count = $using:Workers
    Add-Type -AssemblyName System.Speech
    $speaker = [System.Speech.Synthesis.SpeechSynthesizer]::new()
    $speaker.SelectVoice('Microsoft Zira Desktop')
    $speaker.Rate = -1
    $format = [System.Speech.AudioFormat.SpeechAudioFormatInfo]::new(16000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono)
    try {
        for ($i=$slot; $i -lt $source.Count; $i+=$count) {
            $item = $source[$i]
            $target = Join-Path $dir ($item.reference_id + '.flac')
            if ((Test-Path -LiteralPath $target) -and (Get-Item -LiteralPath $target).Length -gt 100) { continue }
            $wav = Join-Path $dir ($item.reference_id + '.wav')
            try {
                $text = [System.Security.SecurityElement]::Escape($item.en)
                # System.Speech accepts the equivalent decomposed rhotic vowels and ASCII g.
                $ipa = [System.Security.SecurityElement]::Escape(($item.ipa -replace '\.','' -replace 'ɡ','g' -replace 'ɝ','ɜ˞' -replace 'ɚ','ə˞'))
                $speaker.SetOutputToWaveFile($wav,$format)
                $speaker.SpeakSsml('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US"><break time="200ms"/><phoneme alphabet="ipa" ph="'+$ipa+'">'+$text+'</phoneme><break time="200ms"/></speak>')
                $speaker.SetOutputToNull()
                & $binary -hide_banner -loglevel error -y -i $wav -ac 1 -ar 16000 -c:a flac -compression_level 8 $target
                if ($LASTEXITCODE -ne 0) { throw 'FLAC encode failed' }
                Remove-Item -LiteralPath $wav
            } catch {
                $speaker.SetOutputToNull()
                @{en=$item.en; error=$_.Exception.Message}
            }
        }
    } finally { $speaker.Dispose() }
} -ThrottleLimit $Workers
$failures = @($outcomes)
$failures | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $assetPath 'generation-errors.json') -Encoding utf8
$manifest = @{}
foreach ($item in $items) {
    $file = Join-Path $destination ($item.reference_id + '.flac')
    if (Test-Path -LiteralPath $file) {
        $manifest[$item.en] = @{id=$item.reference_id; sha256=(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant(); bytes=(Get-Item -LiteralPath $file).Length}
    }
}
@{version='zira-us-1';voice='Microsoft Zira Desktop';sample_rate=16000;items=$manifest} | ConvertTo-Json -Depth 4 -Compress | Set-Content -LiteralPath (Join-Path $assetPath 'references.json') -Encoding utf8
Write-Output ('References: '+$manifest.psbase.Count+'; failures: '+$failures.Count)
