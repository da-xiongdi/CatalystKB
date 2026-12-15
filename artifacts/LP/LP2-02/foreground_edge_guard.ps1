param(
  [Parameter(Mandatory=$true)][string]$ExpectedDoi,
  [Parameter(Mandatory=$true)][string]$ExpectedTitle,
  [switch]$UseUniqueVisibleEdge,
  [switch]$InvokePdf
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
if (-not ('LP2Foreground' -as [type])) {
  Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class LP2Foreground {
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint processId);
}
'@
}

function Get-WindowTarget([IntPtr]$h) {
  [uint32]$processId = 0
  [void][LP2Foreground]::GetWindowThreadProcessId($h, [ref]$processId)
  $p = Get-Process -Id $processId -ErrorAction Stop
  if ($p.ProcessName -ne 'msedge') { throw ("STOP: foreground is not Microsoft Edge") }
  $root=[System.Windows.Automation.AutomationElement]::FromHandle($h)
  if ($root.Current.IsOffscreen) { throw 'STOP: Edge window is offscreen' }
  return [pscustomobject]@{ Handle=$h; Pid=$processId; Root=$root }
}

function Get-Target {
  if (-not $UseUniqueVisibleEdge) {
    $h=[LP2Foreground]::GetForegroundWindow()
    if ($h -eq [IntPtr]::Zero) { throw 'STOP: no foreground window' }
    return Get-WindowTarget $h
  }
  $desktop=[System.Windows.Automation.AutomationElement]::RootElement
  $children=$desktop.FindAll([System.Windows.Automation.TreeScope]::Children,[System.Windows.Automation.Condition]::TrueCondition)
  $visibleEdge=@(for($i=0; $i -lt $children.Count; $i++) {
    $window=$children.Item($i)
    $owner=Get-Process -Id $window.Current.ProcessId -ErrorAction SilentlyContinue
    if ($owner.ProcessName -eq 'msedge' -and -not $window.Current.IsOffscreen -and $window.Current.NativeWindowHandle) {
      [IntPtr]$window.Current.NativeWindowHandle
    }
  })
  if ($visibleEdge.Count -ne 1) { throw 'STOP: no unique visible Edge window' }
  return Get-WindowTarget $visibleEdge[0]
}

function Get-Address([System.Windows.Automation.AutomationElement]$Root) {
  $cond = [System.Windows.Automation.Condition]::TrueCondition
  $all = $Root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
  for ($i=0; $i -lt $all.Count; $i++) {
    $e=$all.Item($i)
    if ($e.Current.ControlType -ne [System.Windows.Automation.ControlType]::Edit) { continue }
    if ($e.Current.AutomationId -eq 'addressEditBox' -or $e.Current.Name -match 'Address and search bar|Address bar|地址和搜索栏|地址栏') {
      try {
        $pattern=$e.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern)
        return [string]$pattern.Current.Value
      } catch { throw "STOP: address unavailable" }
    }
  }
  throw "STOP: address bar unavailable"
}

function Get-VisibleNames([System.Windows.Automation.AutomationElement]$Root) {
  $all=$Root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
  $names=[System.Collections.Generic.List[string]]::new()
  for ($i=0; $i -lt $all.Count; $i++) {
    $e=$all.Item($i)
    if (-not $e.Current.IsOffscreen -and $e.Current.Name) { $names.Add([string]$e.Current.Name) }
  }
  return ,$names.ToArray()
}

function Assert-SameTarget($Original) {
  $now=Get-Target
  if ($now.Handle -ne $Original.Handle -or $now.Pid -ne $Original.Pid) { throw ("STOP: foreground window changed") }
  return $now
}

function Get-ArticleState($Target) {
  $url=Get-Address $Target.Root
  $documentCondition=[System.Windows.Automation.PropertyCondition]::new(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::Document
  )
  $document=$Target.Root.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $documentCondition)
  if (-not $document) { throw 'STOP: active article document unavailable' }
  $names=Get-VisibleNames $document
  $hostOk=($url -match '^https://www\.sciencedirect\.com/science/article/pii/[A-Za-z0-9]+(?:[?#].*)?$')
  $doiOk=($names | Where-Object { $_ -match [regex]::Escape($ExpectedDoi) }).Count -gt 0
  $titleOk=($names | Where-Object { $_ -like "*$ExpectedTitle*" }).Count -gt 0
  $fullTextCount=($names | Where-Object { $_ -match '(?i)^full text access$|^full text$|全文访问|全文' }).Count
  $providedByCount=($names | Where-Object { $_ -match '(?i)^access provided by|^brought to you by|访问由|通过.*访问' }).Count
  $paywallCount=($names | Where-Object { $_ -match '(?i)^get access$|^purchase PDF$|^purchase access$|购买访问|获取访问权限' }).Count
  $blockCount=($names | Where-Object { $_ -match '(?i)verify (?:that )?you are human|human verification|security verification|^CAPTCHA\b|^Cloudflare\b|^Challenge\b|^Just a moment|^Sign in via your institution$|^Log in via your institution$|^Access denied|^Not entitled|^Too many requests|^HTTP 403\b|^HTTP 429\b|验证身份|拒绝访问|请求过多' }).Count
  $oaFlagCount=($names | Where-Object { $_ -match '(?i)^open access$|^open archive$|开放获取' }).Count
  $allElements=$document.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
  $pdfs=@(for ($i=0; $i -lt $allElements.Count; $i++) {
    $el=$allElements.Item($i)
    if (-not $el.Current.IsOffscreen -and $el.Current.IsEnabled -and
        $el.Current.ControlType -eq [System.Windows.Automation.ControlType]::Hyperlink -and
        $el.Current.Name -match '^View PDF\. Opens in a new window\.$') { $el }
  })
  $summary=[pscustomobject]@{state='inspected'; host_ok=$hostOk; doi_visible=$doiOk; title_visible=$titleOk; full_text_labels=$fullTextCount; access_provider_labels=$providedByCount; paywall_labels=$paywallCount; block_labels=$blockCount; oa_labels=$oaFlagCount; exact_pdf_control_count=$pdfs.Count}
  $ready=$hostOk -and $doiOk -and $titleOk -and $fullTextCount -gt 0 -and $oaFlagCount -eq 0 -and $blockCount -eq 0 -and $paywallCount -eq 0 -and $pdfs.Count -eq 1
  return [pscustomobject]@{Address=$url; Summary=$summary; Ready=$ready; PdfControls=$pdfs}
}

try {
  $target=Get-Target
  $initial=Get-ArticleState $target
  # Do not disclose URL, titles, DOI, page text, or UIA tree in output.
  $initial.Summary | ConvertTo-Json -Compress
  if (-not $initial.Ready) { throw 'STOP: article or official PDF control did not satisfy exact checks' }
  if ($InvokePdf) {
    $fresh=Get-ArticleState (Assert-SameTarget $target)
    if (-not $fresh.Ready -or $fresh.Address -cne $initial.Address) { throw 'STOP: article state changed before invoke' }
    $sameTarget=Assert-SameTarget $target
    if ((Get-Address $sameTarget.Root) -cne $initial.Address) { throw 'STOP: address changed before invoke' }
    $fresh.PdfControls[0].GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
    [pscustomobject]@{state='pdf_invoke_issued'; exact_control_count=1} | ConvertTo-Json -Compress
  }
} catch {
  [pscustomobject]@{state='stopped'; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}

