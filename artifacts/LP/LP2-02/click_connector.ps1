param()

# Standardized one-shot click of the Zotero Connector toolbar button.
# The Connector button exposes no InvokePattern in Edge's UIA tree, so this
# clicks its bounding-rectangle center. Requires a unique visible Edge window
# and the Connector button pinned/visible in the toolbar.

$ErrorActionPreference = 'Stop'
Add-Type -Namespace Win32 -Name ClickConn -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd); [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow(); [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y); [DllImport("user32.dll")] public static extern void mouse_event(uint dwFlags, uint dx, uint dy, uint dwData, UIntPtr dwExtraInfo);'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

function Get-UniqueEdgeHwnd {
  $desktop = [System.Windows.Automation.AutomationElement]::RootElement
  $children = $desktop.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)
  $vis = @()
  for ($i=0; $i -lt $children.Count; $i++) {
    $w = $children.Item($i)
    $p = Get-Process -Id $w.Current.ProcessId -ErrorAction SilentlyContinue
    if ($p -and $p.ProcessName -eq 'msedge' -and -not $w.Current.IsOffscreen) { $vis += [IntPtr]$w.Current.NativeWindowHandle }
  }
  if ($vis.Count -ne 1) { throw "visible edge windows=$($vis.Count)" }
  return $vis[0]
}

try {
  $edge = Get-UniqueEdgeHwnd
  [void][Win32.ClickConn]::SetForegroundWindow($edge)
  Start-Sleep -Milliseconds 300
  $root = [System.Windows.Automation.AutomationElement]::FromHandle($edge)
  $cond = [System.Windows.Automation.Condition]::TrueCondition
  $all = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
  $btn = $null
  for ($i=0; $i -lt $all.Count; $i++) {
    $e = $all.Item($i)
    if ([string]$e.Current.Name -match 'Save to Zotero') { $btn = $e; break }
  }
  if (-not $btn) { throw 'connector button not found' }
  $rect = $btn.Current.BoundingRectangle
  if ($rect.Width -le 0 -or $rect.Height -le 0) { throw 'connector button has no screen rect' }
  $cx = [int]($rect.Left + $rect.Width / 2)
  $cy = [int]($rect.Top + $rect.Height / 2)
  [void][Win32.ClickConn]::SetCursorPos($cx, $cy)
  Start-Sleep -Milliseconds 150
  [Win32.ClickConn]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
  [Win32.ClickConn]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
  [pscustomobject]@{state='connector_clicked'; button_name=([string]$btn.Current.Name).Split("`n")[0]} | ConvertTo-Json -Compress
} catch {
  [pscustomobject]@{state='stopped'; reason=$_.Exception.Message} | ConvertTo-Json -Compress
  exit 2
}
