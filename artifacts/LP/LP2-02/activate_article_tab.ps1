param([Parameter(Mandatory=$true)][ValidateRange(1,79)][int]$Row)

# Activate the ScienceDirect article tab by selecting its TabItem (SelectionItemPattern).
# Reads the frozen row title to locate the tab. Fail-closed: selects nothing unless
# exactly one article tab matches; never touches other tabs or the New tab control.

$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot '../../../.catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv'
$stream = [IO.File]::Open((Resolve-Path -LiteralPath $source).Path,'Open','Read','ReadWrite')
$sha = [Security.Cryptography.SHA256]::Create()
try { $digest = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','').ToLowerInvariant() }
finally { $sha.Dispose(); $stream.Dispose() }
if ($digest -cne 'e797f68762ea8a62c0639f13b7bcab1fd81886c9ea342c1b99f26c807087985e') { throw 'STOP: frozen 79-row source changed' }
$rows = @(Import-Csv -Encoding UTF8 -LiteralPath $source)
if ($rows.Count -ne 79) { throw 'STOP: frozen source row count mismatch' }
$expectedTitle = [string]$rows[$Row - 1].title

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

function Get-ArticleTab([System.Windows.Automation.AutomationElement]$Root, [string]$Title) {
  $all = $Root.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
  $tabs = @(for ($i=0; $i -lt $all.Count; $i++) {
    $e = $all.Item($i)
    if ($e.Current.ControlType.ProgrammaticName -ne 'ControlType.TabItem') { continue }
    if ([string]$e.Current.Name -like "*$Title*") { $e }
  })
  if ($tabs.Count -ne 1) { throw ('STOP: matching article tabs=' + $tabs.Count) }
  return $tabs[0]
}

try {
  $root = Get-UniqueEdgeRoot
  $tab = Get-ArticleTab $root $expectedTitle
  $sel = $tab.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern)
  if (-not $sel.Current.IsSelected) { $sel.Select(); Start-Sleep -Milliseconds 600 }
  $fresh = Get-ArticleTab $root $expectedTitle
  $selFresh = $fresh.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern)
  if (-not $selFresh.Current.IsSelected) { throw 'STOP: article tab not selected after activate' }
  [pscustomobject]@{state='article_tab_activated'; row=$Row} | ConvertTo-Json -Compress
} catch {
  [pscustomobject]@{state='stopped'; row=$Row; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}