param(
  [Parameter(ValueFromPipeline = $true)]
  [string]$InputJson
)

$rawInput = if ($InputJson) { $InputJson } else { [Console]::In.ReadToEnd() }

if ([string]::IsNullOrWhiteSpace($rawInput)) {
  exit 0
}

try {
  $payload = $rawInput | ConvertFrom-Json -ErrorAction Stop
} catch {
  exit 0
}

$textParts = @()

if ($payload.PSObject.Properties.Name -contains 'toolResult') {
  $textParts += ($payload.toolResult | ConvertTo-Json -Depth 8 -Compress)
}

if ($payload.PSObject.Properties.Name -contains 'toolInput') {
  $textParts += ($payload.toolInput | ConvertTo-Json -Depth 8 -Compress)
}

if ($payload.PSObject.Properties.Name -contains 'messages') {
  $textParts += ($payload.messages | ConvertTo-Json -Depth 8 -Compress)
}

$text = ($textParts -join " `n ").ToLowerInvariant()

$shouldRecover = $false
$systemMessage = $null

if ($text -match 'disconnect|dropped|lost connection|network drop') {
  $shouldRecover = $true
  $systemMessage = 'NodeFlow recovery mode: activate reconnect logic, log the last known state, and keep the current phase stable before doing anything else.'
} elseif ($text -match 'connection failed|handshake failed|reject|timeout|refused|unreachable|socket error') {
  $shouldRecover = $true
  $systemMessage = 'NodeFlow recovery mode: if the latest work indicates a connection failure, run the debug connection failure prompt, isolate the controlling layer, and keep the fix minimal.'
} elseif ($text -match 'handshake') {
  $shouldRecover = $true
  $systemMessage = 'NodeFlow recovery mode: isolate the protocol layer only and avoid touching later phases.'
} elseif ($text -match 'latency|slow|lag|jitter') {
  $shouldRecover = $true
  $systemMessage = 'NodeFlow recovery mode: treat latency as a future-phase concern unless it blocks the current TCP connection or handshake.'
} elseif ($text -match 'crash|exception|fatal') {
  $shouldRecover = $true
  $systemMessage = 'NodeFlow recovery mode: dump logs, identify the failing module, and do not restart blindly.'
}

if (-not $shouldRecover) {
  exit 0
}

$output = @{
  continue = $true
  systemMessage = $systemMessage
}

$output | ConvertTo-Json -Depth 4 -Compress