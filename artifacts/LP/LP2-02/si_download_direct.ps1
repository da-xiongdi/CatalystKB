param([Parameter(Mandatory=$true)][ValidateRange(1,79)][int]$Row, [int]$TimeoutSeconds = 60)
# Download supplementary material for any publisher. Clicks the SI link, then captures the
# file EITHER from a direct browser download (Downloads) OR, when the link instead opens a
# PDF viewer, by reading the viewer address-bar URL and fetching it with curl.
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
function Get-Address([System.Windows.Automation.AutomationElement]$Root) {
  $all=$Root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
  for($i=0;$i -lt $all.Count;$i++){ $e=$all.Item($i); if($e.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit -and ($e.Current.AutomationId -eq 'addressEditBox' -or $e.Current.Name -match 'Address and search bar|Address bar|\u5730\u5740\u548c\u641c\u7d22\u680f|\u5730\u5740\u680f')){ try{$p=$e.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern); return [string]$p.Current.Value}catch{} } }
  return $null
}
function Get-SiLink([System.Windows.Automation.AutomationElement]$Root) {
  $all=$Root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
  $cands=@()
  $dlFile=@()
  $siContext=$false
  for($i=0;$i -lt $all.Count;$i++){ $e=$all.Item($i); $n=[string]$e.Current.Name; if(-not $n){ continue }; if($n -match '(?i)supplement|supporting info|sifile|\bESI\b|\bESM\b|supplementary'){ $siContext=$true }; $ct=$e.Current.ControlType; if($ct -ne [System.Windows.Automation.ControlType]::Hyperlink -and $ct -ne [System.Windows.Automation.ControlType]::Button){ continue }; if($n -match '(?i)supplement|supporting info|sifile|\bESI\b|\bESM\b|supplementary|^https?://.*(/s1/?$|supplement|supporting|/esm/)'){ $cands += $e } elseif($n -match '(?i)^download file$'){ $dlFile += $e } }
  $realCands=@()
  foreach($c in $cands){
    $frag=$false
    try { $val=[string]$c.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).Current.Value; if($val -match '#'){ $frag=$true } } catch {}
    if(-not $frag){ $realCands += $c }
  }
  $cands=$realCands
  $urlCands=@()
  foreach($c in $cands){
    try { $val=[string]$c.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).Current.Value; if($val -match '^https?://'){ $urlCands += $c } } catch {}
  }
  if($cands.Count -eq 0){
    if($siContext -and $dlFile.Count -eq 1){ return $dlFile[0] }
    if($siContext -and $dlFile.Count -gt 1){ throw ('STOP: multiple Download file links (' + $dlFile.Count + ')') }
    return $null
  }
  $pref=@($cands | Where-Object { [string]$_.Current.Name -match '(?i)download|PDF|zip|view' })
  if($pref.Count -eq 1){ return $pref[0] }
  if($pref.Count -gt 1){ throw ('STOP: multiple SI download links (' + $pref.Count + ')') }
  if($siContext -and $dlFile.Count -eq 1){ return $dlFile[0] }
  if($siContext -and $dlFile.Count -gt 1){ throw ('STOP: multiple Download file links (' + $dlFile.Count + ')') }
  if($urlCands.Count -eq 1){ return $urlCands[0] }
  if($urlCands.Count -gt 1){ throw ('STOP: multiple SI URL links (' + $urlCands.Count + ')') }
  if($cands.Count -eq 1){ return $cands[0] }
  throw ('STOP: multiple SI links without unique download target (' + $cands.Count + ')')
}

try {
  $root = Get-UniqueEdgeRoot
  $link = Get-SiLink $root
  if(-not $link){ [pscustomobject]@{state='no_supplement'; row=$Row} | ConvertTo-Json -Compress; exit 0 }
  $linkName = [string]$link.Current.Name
  $before = @{}
  Get-ChildItem $downloadDir -File -ErrorAction SilentlyContinue | ForEach-Object { $before[$_.FullName]=$_.Length }
  $addrBefore = Get-Address $root
  try { $link.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke() }
  catch { $r=$link.Current.BoundingRectangle; $cx=[int]($r.Left+$r.Width/2); $cy=[int]($r.Top+$r.Height/2); Add-Type -Namespace W -Name M -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetCursorPos(int x,int y); [DllImport("user32.dll")] public static extern void mouse_event(uint f,uint dx,uint dy,uint d,UIntPtr e);'; [W.M]::SetCursorPos($cx,$cy); Start-Sleep -Milliseconds 200; [W.M]::mouse_event(2,0,0,0,[UIntPtr]::Zero); [W.M]::mouse_event(4,0,0,0,[UIntPtr]::Zero) }
  $dstDir = Join-Path $PSScriptRoot ('../../../.catalystkb/lp2-02-validation/row' + $Row + '-supplement')
  New-Item -ItemType Directory -Force -Path $dstDir | Out-Null
  # path 1: poll for a new file in Downloads (direct download)
  $deadline=[DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
  $newFile=$null
  while([DateTime]::UtcNow -lt $deadline){
    $newFiles = @(Get-ChildItem $downloadDir -File -ErrorAction SilentlyContinue | Where-Object { -not $before.ContainsKey($_.FullName) -and $_.Name -notmatch '\.(?:crdownload|tmp|partial)$' })
    if($newFiles.Count -ge 1){
      $candidate=$newFiles[0]
      Start-Sleep -Milliseconds 1000
      $stable=Get-Item -LiteralPath $candidate.FullName -ErrorAction SilentlyContinue
      if($stable -and $stable.Length -gt 0){ $newFile=$stable; break }
    }
    Start-Sleep -Milliseconds 1500
  }
  if($newFile){
    $f=$newFile; $dst=Join-Path $dstDir $f.Name; Copy-Item -LiteralPath $f.FullName -Destination $dst -Force
    [pscustomobject]@{state='supplement_downloaded'; row=$Row; source_name=$f.Name; bytes=$f.Length; sha256=(Get-FileHash $dst -Algorithm SHA256).Hash.ToLowerInvariant(); link_name=$linkName; via='downloads'} | ConvertTo-Json -Compress; exit 0
  }
  # path 2: the link navigated to a PDF/SI viewer; fetch the viewer URL via curl
  $url = Get-Address $root
  if($url -and $url -ne $addrBefore -and $url -match '(?i)\.pdf|/esm/|MediaObjects|static-content|/content/pdf/|/articles/.*/pdf|/article-supplement/|/supplement/'){
    $clean = $url.Split('?')[0].TrimEnd('/')
    $filename = [System.Uri]::UnescapeDataString(($clean -split '/')[-1])
    if(-not $filename){ $filename = ('si-' + $Row + '.pdf') }
    if($filename -notmatch '\.[A-Za-z0-9]{2,5}$'){ $filename = $filename + '.pdf' }
    $dst = Join-Path $dstDir $filename
    curl.exe --noproxy '*' --ssl-no-revoke -L -s -o $dst $url
    if($LASTEXITCODE -eq 0 -and (Test-Path $dst) -and (Get-Item $dst).Length -gt 999){
      [pscustomobject]@{state='supplement_downloaded'; row=$Row; source_name=$filename; bytes=(Get-Item $dst).Length; sha256=(Get-FileHash $dst -Algorithm SHA256).Hash.ToLowerInvariant(); link_name=$linkName; via='direct_fetch'; url=$url} | ConvertTo-Json -Compress; exit 0
    }
  }
  [pscustomobject]@{state='no_new_download'; row=$Row; link_name=$linkName; final_url=$url} | ConvertTo-Json -Compress
  exit 2
} catch {
  [pscustomobject]@{state='stopped'; row=$Row; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}
