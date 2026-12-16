param([Parameter(Mandatory=$true)][ValidateRange(1,79)][int]$Row)

# Read-only detection of the ScienceDirect supplementary-material download link on
# the currently visible article page. Performs no click, navigation, download, or
# tab operation. Reports whether a unique SI download link exists and its name;
# 'Download full issue' is excluded. A paper with no matching link is reported as
# having no supplementary material.

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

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

function Get-Address([System.Windows.Automation.AutomationElement]$Root) {
  $all = $Root.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
  for ($i=0; $i -lt $all.Count; $i++) {
    $e = $all.Item($i)
    if ($e.Current.ControlType -ne [System.Windows.Automation.ControlType]::Edit) { continue }
    if ($e.Current.AutomationId -eq 'addressEditBox' -or $e.Current.Name -match 'Address and search bar|Address bar|\u5730\u5740\u548c\u641c\u7d22\u680f|\u5730\u5740\u680f') {
      try { $p = $e.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern); return [string]$p.Current.Value } catch { return $null }
    }
  }
  return $null
}

try {
  $root = Get-UniqueEdgeRoot
  $address = Get-Address $root
  if ($address -notmatch '^https://www\.sciencedirect\.com/science/article/pii/[A-Za-z0-9]+(?:[?#].*)?$') { throw 'STOP: not on a ScienceDirect article page' }
  $all = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
  $indicators = [System.Collections.Generic.List[string]]::new()
  $downloadLinks = [System.Collections.Generic.List[System.Windows.Automation.AutomationElement]]::new()
  $downloadNames = [System.Collections.Generic.List[string]]::new()
  for ($i=0; $i -lt $all.Count; $i++) {
    $e = $all.Item($i)
    $ct = $e.Current.ControlType
    if ($ct -ne [System.Windows.Automation.ControlType]::Hyperlink -and $ct -ne [System.Windows.Automation.ControlType]::Button) { continue }
    $n = [string]$e.Current.Name
    if (-not $n) { continue }
    if ($n -match '(?i)supplement|supporting information|supporting material|supplementary') { $indicators.Add($n) }
    if ($n -match '^Download:\s*Download' -and $n -notmatch '(?i)full issue|high-res image|full-size image') { $downloadLinks.Add($e); $downloadNames.Add($n) }
  }
  $hasSupplement = $downloadLinks.Count -gt 0
  if ($downloadLinks.Count -gt 1) { throw 'STOP: multiple SI download links (ambiguous)' }
  [pscustomobject]@{state='inspected'; row=$Row; has_supplement=$hasSupplement; indicator_count=$indicators.Count; download_link_count=$downloadLinks.Count; download_link_name=$(if($downloadLinks.Count -eq 1){$downloadNames[0]}else{$null})} | ConvertTo-Json -Compress
} catch {
  [pscustomobject]@{state='stopped'; row=$Row; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}
