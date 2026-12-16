param([Parameter(Mandatory=$true)][ValidateRange(1,79)][int]$Row, [int]$TimeoutSeconds = 120)

# Click the unique ScienceDirect supplementary-material download link and capture the
# downloaded file from the default Downloads folder into the private validation
# directory. Fail-closed: no click if the link is not unique; no file is claimed unless
# a new, stable, completed file appears and is copied successfully. 'Download full issue'
# is never treated as supplementary material.

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

$downloadDir = [Environment]::GetFolderPath('UserProfile') + '\Downloads'
if (-not (Test-Path -LiteralPath $downloadDir -PathType Container)) { throw 'STOP: default Downloads folder unavailable' }

function Get-UniqueEdgeRoot {
  $desktop = [System.Windows.Automation.AutomationElement]::RootElement
  $children = $desktop.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)
  $vis = @()
  for ($i=0; $i -lt $children.Count; $i++) {
    $w = $children.Item($i)
    $owner = Get-Process -Id $w.Current.ProcessId -ErrorAction SilentlyContinue
    if ($owner.ProcessName -eq 'msedge' -and -not $w.Current.IsOffscreen -and $w.Current.NativeWindowHandle) { $vis += [IntPtr]$w.Current.NativeWindowHandle }
  }
  if ($vis.Count -ne 1) { throw ('STOP: visible edge windows=' + $vis.Count) }
  return [System.Windows.Automation.AutomationElement]::FromHandle($vis[0])
}

function Get-SupplementLink([System.Windows.Automation.AutomationElement]$Root) {
  $all = $Root.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
  $links = @(for ($i=0; $i -lt $all.Count; $i++) {
    $e = $all.Item($i)
    $ct = $e.Current.ControlType
    if ($ct -ne [System.Windows.Automation.ControlType]::Hyperlink -and $ct -ne [System.Windows.Automation.ControlType]::Button) { continue }
    $n = [string]$e.Current.Name
    if ($n -match '^Download:\s*Download' -and $n -notmatch '(?i)full issue|high-res image|full-size image') { $e }
  })
  if ($links.Count -ne 1) { throw ('STOP: SI download links=' + $links.Count) }
  return $links[0]
}

function Get-DownloadSnapshot([string]$Dir) {
  $snap = @{}
  Get-ChildItem -LiteralPath $Dir -File -ErrorAction SilentlyContinue | ForEach-Object { $snap[$_.FullName] = [pscustomobject]@{ Length = $_.Length; LastWrite = $_.LastWriteTimeUtc.Ticks } }
  return $snap
}

try {
  $root = Get-UniqueEdgeRoot
  $link = Get-SupplementLink $root
  $linkName = [string]$link.Current.Name
  $before = Get-DownloadSnapshot $downloadDir
  $null = $link.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
  Start-Sleep -Milliseconds 1500
  $deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
  $candidate = $null
  while ([DateTime]::UtcNow -lt $deadline) {
    $nowFiles = Get-ChildItem -LiteralPath $downloadDir -File -ErrorAction SilentlyContinue
    foreach ($f in $nowFiles) {
      if ($before.ContainsKey($f.FullName)) { continue }
      if ($f.Name -match '\.(?:crdownload|tmp|partial)$') { continue }
      # require stability across two polls to avoid a mid-write file
      if ($null -eq $candidate) { $candidate = [pscustomobject]@{ Path = $f.FullName; Length = $f.Length } }
      elseif ($candidate.Path -eq $f.FullName -and $candidate.Length -eq $f.Length) {
        $dstDir = Join-Path $PSScriptRoot ('../../../.catalystkb/lp2-02-validation/row' + $Row + '-supplement')
        New-Item -ItemType Directory -Force -Path $dstDir | Out-Null
        $dst = Join-Path $dstDir $f.Name
        Copy-Item -LiteralPath $f.FullName -Destination $dst -Force
        $hash = (Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash.ToLowerInvariant()
        [pscustomobject]@{state='supplement_downloaded'; row=$Row; source_name=$f.Name; bytes=$f.Length; sha256=$hash; link_name=$linkName; copied_to=$dst} | ConvertTo-Json -Compress
        exit 0
      }
      else { $candidate = [pscustomobject]@{ Path = $f.FullName; Length = $f.Length } }
    }
    Start-Sleep -Seconds 2
  }
  [pscustomobject]@{state='no_new_download'; row=$Row; link_name=$linkName; elapsed_seconds=$TimeoutSeconds} | ConvertTo-Json -Compress
  exit 2
} catch {
  [pscustomobject]@{state='stopped'; row=$Row; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}
