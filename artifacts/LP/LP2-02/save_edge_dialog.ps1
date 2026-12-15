param(
  [Parameter(Mandatory=$true)][string]$ScratchPdf,
  [ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedAssetPathHash,
  [switch]$ConfirmSave
)

$ErrorActionPreference = 'Stop'
$code = Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $PSScriptRoot 'foreground_edge_guard.ps1')
$functions = [scriptblock]::Create($code.Substring(0, $code.LastIndexOf("`ntry {")))
. $functions -ExpectedDoi 'reader-only' -ExpectedTitle 'reader-only' -UseUniqueVisibleEdge

function Find-DialogControls($Target) {
  $uri = [uri](Get-Address $Target.Root)
  if ($uri.Scheme -ne 'https' -or $uri.Host -ne 'pdf.sciencedirectassets.com') { throw 'STOP: expected official Edge reader' }
  if ($ExpectedAssetPathHash) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $digest = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($uri.AbsolutePath))).Replace('-','') }
    finally { $sha.Dispose() }
    if ($digest -ine $ExpectedAssetPathHash) { throw 'STOP: reader path differs from the paused item' }
  }
  $leaf = [Uri]::UnescapeDataString([IO.Path]::GetFileName($uri.AbsolutePath))
  if ($leaf -ne 'main.pdf') { throw 'STOP: official reader filename unavailable' }
  $all = $Target.Root.FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
  $dialogs = @(for ($i=0; $i -lt $all.Count; $i++) {
    $el = $all.Item($i)
    if (-not $el.Current.IsOffscreen -and $el.Current.ClassName -eq '#32770' -and $el.Current.Name -match '^(?:Save As|\u53e6\u5b58\u4e3a)$') { $el }
  })
  if ($dialogs.Count -ne 1) { throw 'STOP: no unique Edge Save As dialog' }
  $children = $dialogs[0].FindAll([System.Windows.Automation.TreeScope]::Descendants,[System.Windows.Automation.Condition]::TrueCondition)
  $elements = @(for ($i=0; $i -lt $children.Count; $i++) { $children.Item($i) })
  $edits = @($elements | Where-Object { -not $_.Current.IsOffscreen -and $_.Current.IsEnabled -and $_.Current.AutomationId -eq '1001' -and $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Edit })
  $buttons = @($elements | Where-Object { -not $_.Current.IsOffscreen -and $_.Current.IsEnabled -and $_.Current.AutomationId -eq '1' -and $_.Current.Name -match '^(?:Save|\u4fdd\u5b58(?:\(S\))?)$' -and $_.Current.ControlType -eq [System.Windows.Automation.ControlType]::Button })
  if ($edits.Count -ne 1 -or $buttons.Count -ne 1) { throw 'STOP: Save As controls are ambiguous' }
  $pathField = $edits[0].GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern)
  $submit = $buttons[0].GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
  return [pscustomobject]@{ Address=$uri.AbsoluteUri; AssetPath=$uri.AbsolutePath; PathField=$pathField; Submit=$submit }
}

try {
  $destination = [IO.Path]::GetFullPath($ScratchPdf)
  $privateRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../.catalystkb/lp2-02-validation')) + [IO.Path]::DirectorySeparatorChar
  if (-not $destination.StartsWith($privateRoot,[StringComparison]::OrdinalIgnoreCase) -or [IO.Path]::GetExtension($destination) -ne '.pdf' -or
      -not (Test-Path -LiteralPath (Split-Path $destination) -PathType Container) -or (Test-Path -LiteralPath $destination)) {
    throw 'STOP: destination must be a fresh PDF path in the private validation directory'
  }
  $target = Get-Target
  $dialog = Find-DialogControls $target
  $proposedName = [IO.Path]::GetFileName($dialog.PathField.Current.Value)
  $pii = [regex]::Match($proposedName,'(?i)^1-s2\.0-(S[0-9X]{16})-main\.pdf$').Groups[1].Value
  if (-not $pii -or $dialog.AssetPath.IndexOf($pii,[StringComparison]::OrdinalIgnoreCase) -lt 0) { throw 'STOP: proposed filename differs from the reader PDF' }
  [pscustomobject]@{state='save_as_inspected'; filename_matches_reader=$true; scratch_unused=$true} | ConvertTo-Json -Compress
  if ($ConfirmSave) {
    $dialog.PathField.SetValue($destination)
    $fresh = Find-DialogControls (Assert-SameTarget $target)
    if ($fresh.Address -cne $dialog.Address -or $fresh.PathField.Current.Value -cne $destination -or (Test-Path -LiteralPath $destination)) {
      throw 'STOP: Save As dialog, reader, or destination changed before confirmation'
    }
    $fresh.Submit.Invoke()
    [pscustomobject]@{state='save_as_confirmed_to_fresh_scratch'} | ConvertTo-Json -Compress
  }
} catch {
  [pscustomobject]@{state='stopped'; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}
