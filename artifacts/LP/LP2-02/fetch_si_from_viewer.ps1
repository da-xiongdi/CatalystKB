param([Parameter(Mandatory=$true)][ValidateRange(1,79)][int]$Row)
# For the 'SI link opens a PDF viewer' case (Nature etc.): read the current address bar
# (now the SI content URL) and fetch it directly via curl to the validation dir.
# Nature SI is open-access on static-content.springer.com, so no cookies are needed.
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
  $url=$null
  for($i=0;$i -lt $all.Count;$i++){ $e=$all.Item($i); if($e.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit -and ($e.Current.AutomationId -eq 'addressEditBox' -or $e.Current.Name -match 'Address and search bar|Address bar|\u5730\u5740\u548c\u641c\u7d22\u680f|\u5730\u5740\u680f')){ try{$p=$e.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern); $url=[string]$p.Current.Value}catch{}; break } }
  if(-not $url){ throw 'STOP: address bar unavailable' }
  if($url -notmatch '(?i)\.pdf|/esm/|MediaObjects|static-content|/content/pdf/|/articles/.*/pdf|supplement'){ throw ('STOP: address is not an SI content URL: ' + $url) }
  $filename = [IO.Path]::GetFileName([Uri]::UnescapeDataString($url))
  if(-not $filename -or $filename -eq '/'){ $filename = ('si-' + $Row + '.pdf') }
  $dstDir = Join-Path $PSScriptRoot ('../../../.catalystkb/lp2-02-validation/row' + $Row + '-supplement')
  New-Item -ItemType Directory -Force -Path $dstDir | Out-Null
  $dst = Join-Path $dstDir $filename
  curl.exe --noproxy '*' -L -s -o $dst $url
  if($LASTEXITCODE -ne 0 -or -not (Test-Path $dst)){ throw 'STOP: curl download failed' }
  $bytes = (Get-Item $dst).Length
  if($bytes -lt 1000){ throw ('STOP: downloaded file too small: ' + $bytes) }
  $hash = (Get-FileHash $dst -Algorithm SHA256).Hash.ToLowerInvariant()
  [pscustomobject]@{state='supplement_downloaded'; row=$Row; source_name=$filename; bytes=$bytes; sha256=$hash; url=$url; copied_to=$dst} | ConvertTo-Json -Compress
} catch {
  [pscustomobject]@{state='stopped'; row=$Row; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}
