<#
.SYNOPSIS
  Ships Windows Security events to QORǴAN SOC (lab use). Run as Administrator.
.EXAMPLE
  $env:QORGAN_URL = "http://10.10.20.5:8000"; $env:QORGAN_API_KEY = "<key>"
  .\Send-QorganEvents.ps1 -Minutes 60            # one shot: last 60 minutes
  .\Send-QorganEvents.ps1 -Follow -Interval 10   # keep sending new events
#>
param([int]$Minutes = 60, [switch]$Follow, [int]$Interval = 10)

$ErrorActionPreference = 'Stop'
if (-not $env:QORGAN_URL -or -not $env:QORGAN_API_KEY) { throw 'Set QORGAN_URL and QORGAN_API_KEY' }
$ids = 4624, 4625, 4634, 4648, 4672, 4688, 4720, 4726, 4728, 4732, 4740, 4756, 1102, 7045
$since = (Get-Date).AddMinutes(-$Minutes)

function Convert-Event($e) {
    $xml = [xml]$e.ToXml()
    $data = @{}
    foreach ($d in $xml.Event.EventData.Data) { if ($d.Name) { $data[$d.Name] = $d.'#text' } }
    [ordered]@{
        System    = @{ EventID = $e.Id; Computer = $e.MachineName; EventRecordID = $e.RecordId
                       TimeCreated = @{ SystemTime = $e.TimeCreated.ToUniversalTime().ToString('o') } }
        EventData = $data
    }
}

do {
    $events = @(Get-WinEvent -FilterHashtable @{ LogName = 'Security', 'System'; Id = $ids; StartTime = $since } -ErrorAction SilentlyContinue)
    if ($events.Count) {
        $since = ($events | Measure-Object TimeCreated -Maximum).Maximum.AddMilliseconds(1)
        for ($i = 0; $i -lt $events.Count; $i += 500) {
            $batch = $events[$i..([Math]::Min($i + 499, $events.Count - 1))] | ForEach-Object { Convert-Event $_ }
            $body = @{ events = @($batch) } | ConvertTo-Json -Depth 6 -Compress
            $res = Invoke-RestMethod -Method Post -Uri "$($env:QORGAN_URL)/api/v1/ingest/windows" `
                -Headers @{ 'X-API-Key' = $env:QORGAN_API_KEY } -ContentType 'application/json' -Body $body
            Write-Host "sent $($batch.Count): stored=$($res.stored) duplicates=$($res.duplicates) alerts=$($res.alerts_created)"
        }
    }
    if ($Follow) { Start-Sleep -Seconds $Interval }
} while ($Follow)
