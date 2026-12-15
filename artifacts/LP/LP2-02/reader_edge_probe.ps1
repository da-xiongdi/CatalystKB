param(
  [string]$ArticleDoi = 'reader-only',
  [string]$ArticleTitle = 'reader-only',
  [ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedAssetPathHash,
  [switch]$SelectMatchingReader,
  [switch]$InvokeSave
)

$ErrorActionPreference = 'Stop'
$guard = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'foreground_edge_guard.ps1')
# Reuse only the article probe's UIA binding functions. Its entry point is not run.
$sections = [scriptblock]::Create($guard.Substring(0, $guard.LastIndexOf("`ntry {")))
. $sections -ExpectedDoi $ArticleDoi -ExpectedTitle $ArticleTitle -UseUniqueVisibleEdge

function Get-ReaderState($Target) {
  $address = Get-Address $Target.Root
  $uri = [uri]$address
  $readerHost = $uri.IsAbsoluteUri -and $uri.Scheme -eq 'https' -and (
    $uri.Host -eq 'pdf.sciencedirectassets.com' -or (
      $uri.Host -eq 'www.sciencedirect.com' -and $uri.AbsolutePath -match '^/science/article/pii/[A-Za-z0-9]+/(?:pdf|pdfft)$'
    )
  )
  if ($readerHost -and $ExpectedAssetPathHash) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $digest = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($uri.AbsolutePath))).Replace('-','') }
    finally { $sha.Dispose() }
    if ($digest -ine $ExpectedAssetPathHash) { throw 'STOP: reader path differs from the paused item' }
  }
  $names = Get-VisibleNames $Target.Root
  $blockers = @($names | Where-Object { $_ -match '(?i)verify (?:that )?you are human|human verification|security verification|^CAPTCHA\b|^Cloudflare\b|^Challenge\b|^Just a moment|^Access denied|^Not entitled|^Too many requests|^HTTP 403\b|^HTTP 429\b|^(?:Sign|Log) in via your institution$' })
  $buttonCondition = [System.Windows.Automation.PropertyCondition]::new(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::Button
  )
  $all = $Target.Root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $buttonCondition)
  $saveControls = @(for ($i = 0; $i -lt $all.Count; $i++) {
    $button = $all.Item($i)
    if (-not $button.Current.IsOffscreen -and $button.Current.IsEnabled -and $button.Current.Name -match '^(?:Save\s*\(Ctrl\+S\)|\u4fdd\u5b58\s*\(Ctrl\+S\))$') { $button }
  })
  return [pscustomobject]@{ Address = $address; ReaderHost = $readerHost; Blocks = $blockers.Count; Save = $saveControls }
}

function Get-MatchingReaderTab($Target) {
  $title = [regex]::Escape($ArticleTitle.Normalize([Text.NormalizationForm]::FormKC))
  $tabCondition = [System.Windows.Automation.PropertyCondition]::new(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::TabItem
  )
  $tabs = $Target.Root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $tabCondition)
  $matches = @(for ($i = 0; $i -lt $tabs.Count; $i++) {
    $tab = $tabs.Item($i)
    $name = $tab.Current.Name.Normalize([Text.NormalizationForm]::FormKC)
    if (-not $tab.Current.IsOffscreen -and $name -match "^$title(?: - (?:\u5185\u5b58\u4f7f\u7528\u91cf|Memory usage) - [\d.,]+ [KMG]B)?$") {
      $pattern = $tab.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern)
      if (-not $pattern.Current.IsSelected) { $pattern }
    }
  })
  if ($matches.Count -ne 1) { throw 'STOP: no unique inactive reader tab with exact article title' }
  return $matches[0]
}

try {
  $target = Get-Target
  $initial = Get-ReaderState $target
  if (-not $initial.ReaderHost -and $SelectMatchingReader) {
    $article = Get-ArticleState $target
    if (-not $article.Ready) { throw 'STOP: selected tab is not the expected article' }
    $window = Assert-SameTarget $target
    $candidate = Get-MatchingReaderTab $window
    if ((Get-Address $window.Root) -cne $article.Address) { throw 'STOP: article address changed before tab selection' }
    $candidate.Select()
    $initial = Get-ReaderState (Assert-SameTarget $target)
  }
  [pscustomobject]@{ state = 'reader_inspected'; publisher_reader = $initial.ReaderHost; blocker_labels = $initial.Blocks; enabled_save_controls = $initial.Save.Count } | ConvertTo-Json -Compress
  if ($InvokeSave) {
    $fresh = Get-ReaderState (Assert-SameTarget $target)
    if (-not $initial.ReaderHost -or $initial.Blocks -ne 0 -or $initial.Save.Count -ne 1 -or
        -not $fresh.ReaderHost -or $fresh.Blocks -ne 0 -or $fresh.Save.Count -ne 1 -or $fresh.Address -cne $initial.Address) {
      throw 'STOP: reader or native Save did not satisfy exact checks'
    }
    $window = Assert-SameTarget $target
    if ((Get-Address $window.Root) -cne $initial.Address) { throw 'STOP: reader address changed before save' }
    $fresh.Save[0].GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
    [pscustomobject]@{ state = 'native_save_invoke_issued' } | ConvertTo-Json -Compress
  }
} catch {
  [pscustomobject]@{ state = 'stopped'; reason = $_.Exception.Message } | ConvertTo-Json -Compress
  exit 2
}
