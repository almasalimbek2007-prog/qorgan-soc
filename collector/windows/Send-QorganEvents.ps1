<#
.SYNOPSIS
  Sends Windows Security events from THIS computer to QORǴAN SOC. Run PowerShell as Administrator.

.DESCRIPTION
  Reads only the local Security/System logs (logons, failed logons, new accounts, admin-group changes,
  log clearing, new services) and posts them to the SOC ingest API. It does not scan or touch any
  other computer. Windows' own background logons (SYSTEM, service accounts, DWM/UMFD, COMPUTER$)
  are skipped so they do not create noise.

.EXAMPLE
  # First run: turn on Windows auditing for logons/accounts, then keep sending (asks for the key)
  .\Send-QorganEvents.ps1 -Url https://qorgan-soc.onrender.com -SetupAudit -Follow

.EXAMPLE
  # One shot: send the last 60 minutes and exit
  .\Send-QorganEvents.ps1 -Url https://qorgan-soc.onrender.com -Minutes 60
#>
param(
    [string]$Url = $env:QORGAN_URL,
    [int]$Minutes = 60,
    [switch]$Follow,
    [int]$Interval = 10,
    [switch]$SetupAudit
)

$ErrorActionPreference = 'Stop'
# Windows PowerShell 5.1 may default to old TLS versions that HTTPS hosts refuse.
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Run PowerShell as Administrator (right-click -> Run as administrator): the Security log needs it.'
}
if (-not $Url) { $Url = Read-Host 'SOC address (e.g. https://qorgan-soc.onrender.com)' }
$Url = $Url.TrimEnd('/')
if ($Url -notmatch '^https?://') { throw "Invalid SOC address: $Url" }

# The key is never passed on the command line (it would stay in shell history).
$Key = $env:QORGAN_API_KEY
if (-not $Key) {
    $secure = Read-Host 'Ingest API key (INGEST_API_KEY, input is hidden)' -AsSecureString
    $Key = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
}
if (-not $Key) { throw 'API key is required.' }

if ($SetupAudit) {
    # Subcategory GUIDs work on every Windows language (names differ in Russian/Kazakh Windows).
    $subcategories = @{
        'Logon'                     = '{0CCE9215-69AE-11D9-BED3-08002B30309D}'
        'User Account Management'   = '{0CCE9235-69AE-11D9-BED3-08002B30309D}'
        'Security Group Management' = '{0CCE9237-69AE-11D9-BED3-08002B30309D}'
    }
    foreach ($name in $subcategories.Keys) {
        auditpol /set /subcategory:"$($subcategories[$name])" /success:enable /failure:enable | Out-Null
        if ($LASTEXITCODE -ne 0) { Write-Warning "Could not enable auditing for: $name" }
        else { Write-Host "Auditing enabled: $name" -ForegroundColor Green }
    }
}

$ids = 4624, 4625, 4634, 4648, 4672, 4688, 4720, 4726, 4728, 4732, 4740, 4756, 1102, 7045
$noiseIds = 4624, 4634, 4647, 4648, 4672
$since = (Get-Date).AddMinutes(-$Minutes)

function Test-SystemAccount([string]$name) {
    if (-not $name) { return $true }
    return ($name -match '^(SYSTEM|LOCAL SERVICE|NETWORK SERVICE|ANONYMOUS LOGON|DWM-\d+|UMFD-\d+)$') -or $name.EndsWith('$')
}

function Convert-Event($e) {
    $xml = [xml]$e.ToXml()
    $data = @{}
    foreach ($d in $xml.Event.EventData.Data) { if ($d.Name) { $data[$d.Name] = $d.'#text' } }
    if ($noiseIds -contains $e.Id) {
        $user = if ($data['TargetUserName']) { $data['TargetUserName'] } else { $data['SubjectUserName'] }
        if ((Test-SystemAccount $user) -or $data['LogonType'] -eq '5') { return $null }  # Windows' own service logons
    }
    [ordered]@{
        System    = @{ EventID = $e.Id; Computer = $e.MachineName; EventRecordID = $e.RecordId
                       TimeCreated = @{ SystemTime = $e.TimeCreated.ToUniversalTime().ToString('o') } }
        EventData = $data
    }
}

function Send-Batch($batch) {
    $body = @{ events = @($batch) } | ConvertTo-Json -Depth 6 -Compress
    # Send UTF-8 bytes: Windows PowerShell 5.1 would otherwise corrupt Cyrillic user/computer names.
    $bytes = [Text.Encoding]::UTF8.GetBytes($body)
    Invoke-RestMethod -Method Post -Uri "$Url/api/v1/ingest/windows" -TimeoutSec 90 `
        -Headers @{ 'X-API-Key' = $Key } -ContentType 'application/json; charset=utf-8' -Body $bytes
}

Write-Host "Sending events from $env:COMPUTERNAME to $Url (Ctrl+C to stop)" -ForegroundColor Cyan
do {
    try {
        $events = @(Get-WinEvent -FilterHashtable @{ LogName = 'Security', 'System'; Id = $ids; StartTime = $since } -ErrorAction SilentlyContinue |
            Sort-Object TimeCreated)
        if ($events.Count) {
            $newest = $events[-1].TimeCreated.AddMilliseconds(1)
            $converted = @($events | ForEach-Object { Convert-Event $_ } | Where-Object { $_ })
            for ($i = 0; $i -lt $converted.Count; $i += 500) {
                $batch = $converted[$i..([Math]::Min($i + 499, $converted.Count - 1))]
                $res = Send-Batch $batch
                Write-Host ("{0:HH:mm:ss} sent {1}: stored={2} duplicates={3} alerts={4}" -f (Get-Date), @($batch).Count, $res.stored, $res.duplicates, $res.alerts_created)
            }
            $since = $newest  # only move forward after a successful send
        }
    } catch {
        if (-not $Follow) { throw }
        # The free hosting tier sleeps when idle and answers 502 while waking up: retry, do not stop.
        Write-Warning ("{0:HH:mm:ss} send failed, will retry: {1}" -f (Get-Date), $_.Exception.Message)
    }
    if ($Follow) { Start-Sleep -Seconds $Interval }
} while ($Follow)
