# Test GitHub (en-ligne.yml), Windows : clic.ps1 <x> <y> droit|gauche|touche, comme clic.swift
param([int]$X, [int]$Y, [string]$Geste)
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class U {
  public struct P { public int X, Y; }
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref P p);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(int f, int x, int y, int d, int e);
  [DllImport("user32.dll")] public static extern void keybd_event(byte k, byte s, int f, int e);
}
'@
[void][U]::SetProcessDPIAware()
$h = (Get-Process flashplayer | Where-Object MainWindowHandle -ne 0)[0].MainWindowHandle
[void][U]::SetForegroundWindow($h)
$p = New-Object U+P; $p.X = $X; $p.Y = $Y
[void][U]::ClientToScreen($h, [ref]$p); [void][U]::SetCursorPos($p.X, $p.Y); [U]::mouse_event(1, 1, 0, 0, 0); Start-Sleep -Milliseconds 700
switch ($Geste) {
  'droit' { [U]::mouse_event(8, 0, 0, 0, 0); Start-Sleep -Milliseconds 100; [U]::mouse_event(16, 0, 0, 0, 0) }
  'gauche' { [U]::mouse_event(2, 0, 0, 0, 0); Start-Sleep -Milliseconds 100; [U]::mouse_event(4, 0, 0, 0, 0) }
  default { [U]::keybd_event(65, 0, 0, 0); Start-Sleep -Milliseconds 100; [U]::keybd_event(65, 0, 2, 0) }
}
