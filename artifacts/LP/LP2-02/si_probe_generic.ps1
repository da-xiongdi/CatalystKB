param([int]$Row=0)
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$desktop=[System.Windows.Automation.AutomationElement]::RootElement
$children=$desktop.FindAll([System.Windows.Automation.TreeScope]::Children,[System.Windows.Automation.Condition]::TrueCondition)
$vis=@(for($i=0;$i -lt $children.Count;$i++){ $w=$children.Item($i); $o=Get-Process -Id $w.Current.ProcessId -ErrorAction SilentlyContinue; if($o.ProcessName -eq 'msedge' -and -not $w.Current.IsOffscreen -and $w.Current.NativeWindowHandle){[IntPtr]$w.Current.NativeWindowHandle} })
$root=[System.Windows.Automation.AutomationElement]::FromHandle($vis[0])
$all=$root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
$addr=$null; for($i=0;$i -lt $all.Count;$i++){ $e=$all.Item($i); if($e.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit -and ($e.Current.AutomationId -eq 'addressEditBox' -or $e.Current.Name -match 'Address and search bar|Address bar|\u5730\u5740\u548c\u641c\u7d22\u680f|\u5730\u5740\u680f')){ try{$p=$e.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern); $addr=[string]$p.Current.Value}catch{}; break } }
Write-Output ('ADDR=' + $addr)
$seen=[System.Collections.Generic.HashSet[string]]::new()
for($i=0;$i -lt $all.Count;$i++){
  $e=$all.Item($i)
  $ct=$e.Current.ControlType
  if($ct -ne [System.Windows.Automation.ControlType]::Hyperlink -and $ct -ne [System.Windows.Automation.ControlType]::Button -and $ct -ne [System.Windows.Automation.ControlType]::Text){ continue }
  $n=[string]$e.Current.Name
  if(-not $n){ continue }
  if($n -match '(?i)supplement|supporting|sifile|\bESI\b|\bESM\b|data availab|appendix|download|PDF|zip|\u8865\u5145|\u652f\u6491|\u9644\u5f55|\u4e0b\u8f7d'){
    $off = if($e.Current.IsOffscreen){' [OFF]'}else{''}
    if($seen.Add($n + $off)){ Write-Output ('ELEM[' + $ct.ProgrammaticName + ']' + $off + ' ' + $n) }
  }
}
