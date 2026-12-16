param([Parameter(Mandatory=$true)][string]$Url)

# Open a NEW Edge tab and navigate to an explicit official URL. Mirrors
# open_doi_article.ps1 without the frozen-DOI lookup. Fail-closed; no click/download.

$ErrorActionPreference = 'Stop'
if ($Url -notmatch '^https?://') { throw 'STOP: URL must use http(s)' }

$code = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'foreground_edge_guard.ps1')
$functions = [scriptblock]::Create($code.Substring(0, $code.LastIndexOf("`ntry {")))
. $functions -ExpectedDoi 'url-only' -ExpectedTitle 'url-only' -UseUniqueVisibleEdge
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
  $focused.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($Url)
  $window = Assert-Foreground $target
  $now = [System.Windows.Automation.AutomationElement]::FocusedElement
  if (($now.GetRuntimeId() -join ',') -ne ($focused.GetRuntimeId() -join ',') -or (Get-Address $window.Root) -cne $Url) { throw 'STOP: address entry or focus changed before navigation' }
  [System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
  [pscustomobject]@{state='one_url_navigation_issued'; url=$Url} | ConvertTo-Json -Compress
} catch {
  [pscustomobject]@{state='stopped'; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}
