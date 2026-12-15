param(
  [switch]$SelfTest,
  [string]$InputCsv = (Join-Path $PSScriptRoot '../../../.catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv'),
  [string]$ValidatedRow31Pdf = (Join-Path $PSScriptRoot '../../../.catalystkb/lp2-02-validation/row31-1dfdad45ceb94a13bebf726c1625e4b0/row31.pdf')
)
$ErrorActionPreference = 'Stop'
$FrozenCsvSha256 = 'e797f68762ea8a62c0639f13b7bcab1fd81886c9ea342c1b99f26c807087985e'
$Row31Doi = '10.1016/j.apcata.2026.121163'
$Row31Title = 'Construction of Cu/Mo2C interfaces for tuning product distribution in CO2 hydrogenation to methanol'
$Row31PdfSha256 = '3d0f67755aa0b4937a7c0e5d9a74a7ea4c1745141025b81a7ffe917061191341'

function Get-Sha256Shared([string]$Path) {
  $stream=[IO.File]::Open((Resolve-Path -LiteralPath $Path).Path,[IO.FileMode]::Open,[IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
  $sha=[Security.Cryptography.SHA256]::Create()
  try { return ([BitConverter]::ToString($sha.ComputeHash($stream))).Replace('-','').ToLowerInvariant() }
  finally { $sha.Dispose(); $stream.Dispose() }
}

function Get-Queue([string]$Path, [switch]$Fixture) {
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { throw 'STOP: frozen candidate input unavailable' }
  if (-not $Fixture) {
    try { $actual=Get-Sha256Shared $Path }
    catch { throw 'STOP: frozen candidate input is locked or unreadable; no queue constructed' }
    if ($actual -ne $FrozenCsvSha256) { throw 'STOP: frozen candidate hash mismatch' }
  }
  $rows=@(Import-Csv -LiteralPath $Path -Encoding UTF8)
  if ($rows.Count -lt 40) { throw 'STOP: candidate input shorter than expected slice' }
  $slice=@($rows[30..39]) # data rows 31–40; slicing precedes any filter or sort
  $queue=@()
  for($i=0; $i -lt $slice.Count; $i++) {
    $r=$slice[$i]
    $doi=[string]$r.DOI
    if (-not $doi) { $doi=[string]$r.'DOI号' }
    if (-not $doi -or $doi -notmatch '^10\.1016/') { throw 'STOP: row in frozen slice is not expected Elsevier DOI' }
    $oa=[string]$r.is_oa
    if (-not $oa) { $oa=[string]$r.OA状态 }
    $oaContext=if((31+$i) -eq 32 -or (31+$i) -eq 34){'parent-reported Scopus: Green OA'}else{'not present in frozen priority CSV'}
    $queue += [pscustomobject]@{ ordinal=31+$i; doi=$doi; oa_metadata=$oa; oa_context=$oaContext; state='pending' }
  }
  $firstTitle=[string]($slice[0].title)
  if ($queue.Count -ne 10 -or $queue[0].doi -ne $Row31Doi -or $firstTitle -cne $Row31Title) { throw 'STOP: ten-row order or row31 DOI/title identity mismatch' }
  return ,$queue
}

function Get-ValidatedRow31State([string]$PdfPath) {
  if (-not (Test-Path -LiteralPath $PdfPath -PathType Leaf)) { throw 'STOP: validated row31 PDF unavailable' }
  $hash=Get-Sha256Shared $PdfPath
  if ($hash -ne $Row31PdfSha256) { throw 'STOP: validated row31 PDF hash mismatch' }
  return 'validated_skip'
}

function Simulate-Run($Queue, [string[]]$Outcomes, [string]$ValidatedState) {
  $events=[System.Collections.Generic.List[object]]::new()
  $stopped=$false
  for($i=0; $i -lt $Queue.Count; $i++) {
    $row=$Queue[$i]
    if ($stopped) { throw 'STOP: controller attempted a row after latched failure' }
    if ($row.ordinal -eq 31 -and $ValidatedState -eq 'validated_skip') {
      $events.Add([pscustomobject]@{ordinal=31; state='validated_skip'})
      continue
    }
    $outcome=$Outcomes[$i]
    if ($outcome -ne 'success') {
      $events.Add([pscustomobject]@{ordinal=$row.ordinal; state='stop_first_anomaly'; reason=$outcome})
      $stopped=$true
      break
    }
    $events.Add([pscustomobject]@{ordinal=$row.ordinal; state='success'})
  }
  return ,$events.ToArray()
}

if ($SelfTest) {
  $fixture=Join-Path $env:TEMP ('lp2-02-batch-fixture-' + [guid]::NewGuid().ToString('N') + '.csv')
  try {
    $lines=[System.Collections.Generic.List[string]]::new()
    $lines.Add('priority,title,doi,is_oa')
    for($i=1; $i -le 79; $i++) {
      $doi=if($i -ge 31 -and $i -le 40){ if($i -eq 31){$Row31Doi}else{"10.1016/fixture.$i"} }else{"10.1007/outside.$i"}
      $title=if($i -eq 31){$Row31Title}else{"synthetic title $i"}
      $oa=if($i -eq 32 -or $i -eq 34){'Green OA'}else{''}
      $lines.Add("$i,$title,$doi,$oa")
    }
    [IO.File]::WriteAllLines($fixture,$lines,[Text.UTF8Encoding]::new($false))
    $q=Get-Queue $fixture -Fixture
    if ($q.Count -ne 10 -or $q[0].ordinal -ne 31 -or $q[9].ordinal -ne 40 -or $q[1].oa_metadata -ne 'Green OA') { throw 'SELFTEST FAIL: slice order' }
    $sim=Simulate-Run $q (@('success')*10) 'validated_skip'
    if ($sim.Count -ne 10 -or $sim[0].state -ne 'validated_skip' -or $sim[1].state -ne 'success') { throw 'SELFTEST FAIL: validated skip' }
    $outcomes=@('success')*10; $outcomes[1]='challenge'
    $sim=Simulate-Run $q $outcomes 'validated_skip'
    if ($sim.Count -ne 2 -or $sim[1].state -ne 'stop_first_anomaly' -or $sim[1].ordinal -ne 32) { throw 'SELFTEST FAIL: first anomaly stop' }
    'Self-test passed: slice-before-filter 31–40, row31 verified skip, Green OA metadata retained, row32 anomaly latches stop; 0 browser/network calls.'
  } finally { Remove-Item -LiteralPath $fixture -Force -ErrorAction SilentlyContinue }
  exit 0
}

try {
  $queue=Get-Queue $InputCsv
  $row31=Get-ValidatedRow31State $ValidatedRow31Pdf
  $queue[0].state=$row31
  $safeQueue=@($queue | ForEach-Object { $bytes=[Text.Encoding]::UTF8.GetBytes($_.doi); $sha=[Security.Cryptography.SHA256]::Create(); try {$doiHash=([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant()} finally {$sha.Dispose()}; [pscustomobject]@{ordinal=$_.ordinal; doi_sha256=$doiHash; oa_metadata=$_.oa_metadata; oa_context=$_.oa_context; state=$_.state} })
  [pscustomobject]@{state='offline_queue_ready'; frozen_input_sha256=$FrozenCsvSha256; count=$queue.Count; ordinals=@($queue.ordinal); rows=$safeQueue; browser_calls=0; external_calls=0} | ConvertTo-Json -Depth 5 -Compress
} catch {
  [pscustomobject]@{state='stopped'; reason=$_.Exception.Message; browser_calls=0; external_calls=0} | ConvertTo-Json -Compress
  exit 2
}






