param([Parameter(Mandatory=$true)][ValidateRange(31,40)][int]$Row)

# Minimal navigation for the Zotero Connector route: open a NEW tab and navigate to
# the frozen DOI regardless of the currently active tab. Reuses the guarded UIA
# binding functions from foreground_edge_guard.ps1; does not require the active tab
# to already be on the publisher, does not retry, and never closes tabs.

$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot '../../../.catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv'
$stream = [IO.File]::Open((Resolve-Path -LiteralPath $source).Path,'Open','Read','ReadWrite')
$sha = [Security.Cryptography.SHA256]::Create()
try { $digest = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','').ToLowerInvariant() }
finally { $sha.Dispose(); $stream.Dispose() }
if ($digest -cne 'e797f68762ea8a62c0639f13b7bcab1fd81886c9ea342c1b99f26c807087985e') { throw 'STOP: frozen 79-row source changed' }
$rows = @(Import-Csv -Encoding UTF8 -LiteralPath $source)
$sample = $rows[$Row - 1]
if ($rows.Count -ne 79 -or $sample.doi -notmatch '^10\.1016/[A-Za-z0-9._/-]+$') { throw 'STOP: outside frozen Elsevier probe' }

$code = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'foreground_edge_guard.ps1')
$functions = [scriptblock]::Create($code.Substring(0, $code.LastIndexOf("`ntry {")))
. $functions -ExpectedDoi $sample.doi -ExpectedTitle $sample.title -UseUniqueVisibleEdge
Add-Type -AssemblyName System.Windows.Forms

function Assert-Foreground($Target) {
  $same = Assert-SameTarget $Target
  if ([LP2Foreground]::GetForegroundWindow() -ne $same.Handle) { throw 'STOP: Edge lost foreground before address entry' }
  return $same
}

try {
  $target = Get-Target
  $window = Assert-Foreground $target
  $all = $window.Root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
  $buttons = @(for ($i=0; $i -lt $all.Count; $i++) {
    $el = $all.Item($i)
    if (-not $el.Current.IsOffscreen -and $el.Current.IsEnabled -and $el.Current.ControlType -eq [System.Windows.Automation.ControlType]::Button -and
        $el.Current.Name -match '(?i)(?:^New tab\b|\u65b0\u5efa\u6807\u7b7e\u9875)') { $el }
  })
  if ($buttons.Count -ne 1) { throw 'STOP: no unique New tab control' }
  $null = Assert-Foreground $target
  $buttons[0].GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
  Start-Sleep -Milliseconds 650
  $window = Assert-Foreground $target
  $address = Get-Address $window.Root
  if ($address -notin @($null, '', 'edge://newtab/', 'about:blank')) { throw 'STOP: active tab is not a new blank tab' }
  $focused = [System.Windows.Automation.AutomationElement]::FocusedElement
  if ($focused.Current.ProcessId -ne $target.Pid -or $focused.Current.ControlType -ne [System.Windows.Automation.ControlType]::Edit -or
      ($focused.Current.AutomationId -ne 'addressEditBox' -and $focused.Current.Name -notmatch 'Address and search bar|Address bar|\u5730\u5740\u548c\u641c\u7d22\u680f|\u5730\u5740\u680f')) { throw 'STOP: keyboard focus is not the Edge address bar' }
  $url = 'https://doi.org/' + $sample.doi
  $focused.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($url)
  $window = Assert-Foreground $target
  $now = [System.Windows.Automation.AutomationElement]::FocusedElement
  if (($now.GetRuntimeId() -join ',') -ne ($focused.GetRuntimeId() -join ',') -or (Get-Address $window.Root) -cne $url) { throw 'STOP: address entry or focus changed before navigation' }
  [System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
  [pscustomobject]@{state='one_doi_navigation_issued'; row=$Row} | ConvertTo-Json -Compress
} catch {
  [pscustomobject]@{state='stopped'; row=$Row; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}
