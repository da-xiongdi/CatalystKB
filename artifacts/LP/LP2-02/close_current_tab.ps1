param()
# Close the ACTIVE tab in the unique visible Edge window. Used when the tab has
# navigated away from the article page (e.g. into a SI PDF viewer), so the title
# no longer matches the article. Finds the selected TabItem and clicks its close button.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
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
  $all = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
  $active=$null
  for($i=0;$i -lt $all.Count;$i++){
    $e=$all.Item($i)
    if($e.Current.ControlType.ProgrammaticName -ne 'ControlType.TabItem'){ continue }
    $sel=$e.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern)
    if($sel.Current.IsSelected){ $active=$e; break }
  }
  if(-not $active){ throw 'STOP: no active tab found' }
  $desc=$active.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
  $closeBtn=$null
  for($i=0;$i -lt $desc.Count;$i++){ $e=$desc.Item($i); $n=[string]$e.Current.Name; if($n -match 'close tab|\u5173\u95ed\u6807\u7b7e\u9875'){ $closeBtn=$e; break } }
  if(-not $closeBtn){ throw 'STOP: active tab close button unavailable' }
  $null=$closeBtn.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
  Start-Sleep -Milliseconds 600
  [pscustomobject]@{state='current_tab_closed'} | ConvertTo-Json -Compress
} catch {
  [pscustomobject]@{state='stopped'; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}