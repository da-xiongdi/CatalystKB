param([Parameter(Mandatory=$true)][ValidateRange(1,79)][int]$Row)
# Generic read-only probe (any publisher): report the active-tab address and the visible
# hyperlink/button names related to full text, PDF, or supplementary material. No click.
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
  # address
  $addr = $null
  for($i=0;$i -lt $all.Count;$i++){ $e=$all.Item($i); if($e.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit -and ($e.Current.AutomationId -eq 'addressEditBox' -or $e.Current.Name -match 'Address and search bar|Address bar|\u5730\u5740\u548c\u641c\u7d22\u680f|\u5730\u5740\u680f')){ try{$p=$e.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern); $addr=[string]$p.Current.Value}catch{}; break } }
  Write-Output ('ADDRESS=' + $addr)
  # collect names of hyperlinks/buttons related to full text / PDF / SI
  $seen=[System.Collections.Generic.HashSet[string]]::new()
  for($i=0;$i -lt $all.Count;$i++){
    $e=$all.Item($i)
    if($e.Current.IsOffscreen){ continue }
    $ct=$e.Current.ControlType
    if($ct -ne [System.Windows.Automation.ControlType]::Hyperlink -and $ct -ne [System.Windows.Automation.ControlType]::Button -and $ct -ne [System.Windows.Automation.ControlType]::Text){ continue }
    $n=[string]$e.Current.Name
    if(-not $n){ continue }
    if($n -match '(?i)supplement|supporting info|supporting material|\bESI\b|\bESM\b|download|view pdf|full text|PDF|\u8865\u5145|\u652f\u6491|\u9644\u5f55|\u4e0b\u8f7d|\u5168\u6587'){
      if($seen.Add($n)){ Write-Output ('ELEM[' + $ct.ProgrammaticName + '] ' + $n) }
    }
  }
} catch {
  [pscustomobject]@{state='stopped'; row=$Row; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}
