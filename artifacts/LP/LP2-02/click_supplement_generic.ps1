param([Parameter(Mandatory=$true)][int]$Row, [int]$TimeoutSeconds = 120)
# Generic supplementary-material download for non-Elsevier publishers:
# locate a hyperlink/button whose name signals SI (supplement/supporting/ESI/ESM),
# click it, and capture the new file from Downloads. ScienceDirect-specific
# 'Download: Download' matching is replaced by generic matching.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$downloadDir = [Environment]::GetFolderPath('UserProfile') + '\Downloads'

function Get-UniqueEdgeRoot {
  $desktop=[System.Windows.Automation.AutomationElement]::RootElement
  $children=$desktop.FindAll([System.Windows.Automation.TreeScope]::Children,[System.Windows.Automation.Condition]::TrueCondition)
  $vis=@()
  for($i=0;$i -lt $children.Count;$i++){ $w=$children.Item($i); $o=Get-Process -Id $w.Current.ProcessId -ErrorAction SilentlyContinue; if($o.ProcessName -eq 'msedge' -and -not $w.Current.IsOffscreen -and $w.Current.NativeWindowHandle){$vis += [IntPtr]$w.Current.NativeWindowHandle} }
  if($vis.Count -ne 1){ throw ('STOP: visible edge windows=' + $vis.Count) }
  return [System.Windows.Automation.AutomationElement]::FromHandle($vis[0])
}

function Get-SiLink([System.Windows.Automation.AutomationElement]$Root) {
  $all = $Root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
  $cands = @()
  $dlFile = @()
  $siContext = $false
  for($i=0;$i -lt $all.Count;$i++){
    $e=$all.Item($i)
    $n=[string]$e.Current.Name
    if(-not $n){ continue }
    if($n -match '(?i)supplement|supporting info|sifile|\bESI\b|\bESM\b|supplementary'){ $siContext=$true }
    $ct=$e.Current.ControlType
    if($ct -ne [System.Windows.Automation.ControlType]::Hyperlink -and $ct -ne [System.Windows.Automation.ControlType]::Button){ continue }
    if($n -match '(?i)supplement|supporting info|sifile|\bESI\b|\bESM\b|supplementary|^https?://.*(/s1/?$|supplement|supporting|/esm/)'){ $cands += $e } elseif($n -match '(?i)^download file$'){ $dlFile += $e }
  }
  $realCands = @()
  foreach($c in $cands){
    $frag = $false
    try { $val = [string]$c.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).Current.Value; if($val -match '#'){ $frag = $true } } catch {}
    if(-not $frag){ $realCands += $c }
  }
  $cands = $realCands
  $urlCands = @()
  foreach($c in $cands){
    try { $val = [string]$c.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).Current.Value; if($val -match '^https?://'){ $urlCands += $c } } catch {}
  }
  if($cands.Count -eq 0){
    if($siContext -and $dlFile.Count -eq 1){ return $dlFile[0] }
    if($siContext -and $dlFile.Count -gt 1){ throw ('STOP: multiple Download file links (' + $dlFile.Count + ')') }
    return $null
  }
  # prefer the one that is a download link
  $pref = @($cands | Where-Object { [string]$_.Current.Name -match '(?i)download|PDF|zip|view' })
  if($pref.Count -eq 1){ return $pref[0] }
  if($pref.Count -gt 1){ throw ('STOP: multiple SI download links (' + $pref.Count + ')') }
  if($siContext -and $dlFile.Count -eq 1){ return $dlFile[0] }
  if($siContext -and $dlFile.Count -gt 1){ throw ('STOP: multiple Download file links (' + $dlFile.Count + ')') }
  if($urlCands.Count -eq 1){ return $urlCands[0] }
  if($urlCands.Count -gt 1){ throw ('STOP: multiple SI URL links (' + $urlCands.Count + ')') }
  if($cands.Count -eq 1){ return $cands[0] }
  throw ('STOP: multiple SI links without a unique download target (' + $cands.Count + ')')
}

try {
  $root = Get-UniqueEdgeRoot
  $link = Get-SiLink $root
  if(-not $link){ [pscustomobject]@{state='no_supplement'; row=$Row} | ConvertTo-Json -Compress; exit 0 }
  $linkName = [string]$link.Current.Name
  $before = @{}
  Get-ChildItem $downloadDir -File -ErrorAction SilentlyContinue | ForEach-Object { $before[$_.FullName]=$_.Length }
  try { $link.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke() }
  catch {
    $r=$link.Current.BoundingRectangle; $cx=[int]($r.Left+$r.Width/2); $cy=[int]($r.Top+$r.Height/2)
    Add-Type -Namespace W -Name M -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y); [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);'
    [W.M]::SetCursorPos($cx,$cy); Start-Sleep -Milliseconds 200; [W.M]::mouse_event(2,0,0,0,[UIntPtr]::Zero); [W.M]::mouse_event(4,0,0,0,[UIntPtr]::Zero)
  }
  $deadline=[DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
  $cand=$null
  while([DateTime]::UtcNow -lt $deadline){
    foreach($f in (Get-ChildItem $downloadDir -File -ErrorAction SilentlyContinue)){
      if($before.ContainsKey($f.FullName)){ continue }
      if($f.Name -match '\.(?:crdownload|tmp|partial)$'){ continue }
      if($null -eq $cand){ $cand=[pscustomobject]@{Path=$f.FullName;Length=$f.Length} }
      elseif($cand.Path -eq $f.FullName -and $cand.Length -eq $f.Length){
        $dstDir=Join-Path $PSScriptRoot ('../../../.catalystkb/lp2-02-validation/row' + $Row + '-supplement')
        New-Item -ItemType Directory -Force -Path $dstDir | Out-Null
        $dst=Join-Path $dstDir $f.Name
        Copy-Item -LiteralPath $f.FullName -Destination $dst -Force
        $hash=(Get-FileHash $dst -Algorithm SHA256).Hash.ToLowerInvariant()
        [pscustomobject]@{state='supplement_downloaded'; row=$Row; source_name=$f.Name; bytes=$f.Length; sha256=$hash; link_name=$linkName; copied_to=$dst} | ConvertTo-Json -Compress
        exit 0
      }
      else { $cand=[pscustomobject]@{Path=$f.FullName;Length=$f.Length} }
    }
    Start-Sleep -Seconds 2
  }
  [pscustomobject]@{state='no_new_download'; row=$Row; link_name=$linkName} | ConvertTo-Json -Compress
  exit 2
} catch {
  [pscustomobject]@{state='stopped'; row=$Row; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}
