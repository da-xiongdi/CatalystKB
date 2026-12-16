param([Parameter(Mandatory=$true)][ValidateRange(1,79)][int]$Row)
# Open the ACS direct-PDF URL in the current tab and navigate (no new tab).
# The PDF then opens in the Edge built-in viewer, where 'Save to Zotero (PDF)'
# creates the journalArticle + PDF. Fail-closed; no click/download here.
$ErrorActionPreference = 'Stop'
$source = Join-Path $PSScriptRoot '../../../.catalystkb/lp-stage2/priority-pool-v1.0/CatalystKB_first_batch_79.csv'
$stream = [IO.File]::Open((Resolve-Path -LiteralPath $source).Path,'Open','Read','ReadWrite')
$sha = [Security.Cryptography.SHA256]::Create()
try { $digest = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','').ToLowerInvariant() }
finally { $sha.Dispose(); $stream.Dispose() }
if ($digest -cne 'e797f68762ea8a62c0639f13b7bcab1fd81886c9ea342c1b99f26c807087985e') { throw 'STOP: frozen 79-row source changed' }
$rows = @(Import-Csv -Encoding UTF8 -LiteralPath $source)
$doi = [string]$rows[$Row - 1].doi
if ($doi -notmatch '^10\.1021/') { throw 'STOP: not an ACS DOI' }

Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
Add-Type -AssemblyName System.Windows.Forms
Add-Type -Namespace Win32Acs -Name F -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);'
function Get-UniqueEdgeRoot {
  $desktop=[System.Windows.Automation.AutomationElement]::RootElement
  $children=$desktop.FindAll([System.Windows.Automation.TreeScope]::Children,[System.Windows.Automation.Condition]::TrueCondition)
  $vis=@()
  for($i=0;$i -lt $children.Count;$i++){ $w=$children.Item($i); $o=Get-Process -Id $w.Current.ProcessId -ErrorAction SilentlyContinue; if($o.ProcessName -eq 'msedge' -and -not $w.Current.IsOffscreen -and $w.Current.NativeWindowHandle){$vis += [IntPtr]$w.Current.NativeWindowHandle} }
  if($vis.Count -ne 1){ throw ('STOP: visible edge windows=' + $vis.Count) }
  return [System.Windows.Automation.AutomationElement]::FromHandle($vis[0])
}
try {
  $root = Get-UniqueEdgeRoot
  [void][Win32Acs.F]::SetForegroundWindow([IntPtr]$root.Current.NativeWindowHandle)
  Start-Sleep -Milliseconds 300
  $all = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
  $addrBox=$null
  for($i=0;$i -lt $all.Count;$i++){ $e=$all.Item($i); if($e.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit -and ($e.Current.AutomationId -eq 'addressEditBox' -or $e.Current.Name -match 'Address and search bar|Address bar|\u5730\u5740\u548c\u641c\u7d22\u680f|\u5730\u5740\u680f')){ $addrBox=$e; break } }
  if(-not $addrBox){ throw 'STOP: address bar unavailable' }
  $url = 'https://pubs.acs.org/doi/pdf/' + $doi
  $addrBox.SetFocus()
  Start-Sleep -Milliseconds 200
  $addrBox.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue($url)
  Start-Sleep -Milliseconds 200
  $focused=[System.Windows.Automation.AutomationElement]::FocusedElement
  if(-not $focused -or (($focused.GetRuntimeId() -join ',') -ne ($addrBox.GetRuntimeId() -join ','))){ throw 'STOP: keyboard focus is not the Edge address bar' }
  [System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
  [pscustomobject]@{state='acs_pdf_navigation_issued'; row=$Row} | ConvertTo-Json -Compress
} catch {
  [pscustomobject]@{state='stopped'; row=$Row; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}
