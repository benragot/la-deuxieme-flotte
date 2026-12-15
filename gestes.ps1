param([string]$swf)
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W { [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
[DllImport("user32.dll")] public static extern void mouse_event(int f, int x, int y, int d, int e);
[DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
[DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr h, out R r);
[DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr h, ref P p);
[DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr h, int x, int y, int w, int hh, bool r);
[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
public struct R { public int L, T, Ri, B; } public struct P { public int X, Y; } }
"@
Add-Type -A System.Windows.Forms
$p = [Diagnostics.Process]::Start("$PWD\lecteur\flashplayer.exe", "`"$swf`"")
Start-Sleep 5; $p.Refresh(); $h = $p.MainWindowHandle; [W]::SetForegroundWindow($h) | Out-Null
$o = New-Object W+P; [W]::ClientToScreen($h, [ref]$o) | Out-Null
function clic($x, $y, $d, $u) { [W]::SetCursorPos($o.X + $x, $o.Y + $y); Start-Sleep -m 300; [W]::mouse_event($d, 0, 0, 0, 0); Start-Sleep -m 80; [W]::mouse_event($u, 0, 0, 0, 0); Start-Sleep 1 }
clic 300 200 2 4; clic 400 300 8 16; clic 100 25 2 4; [System.Windows.Forms.SendKeys]::SendWait("ab"); Start-Sleep 1
$r = New-Object W+R; [W]::GetWindowRect($h, [ref]$r) | Out-Null; [W]::MoveWindow($h, $r.L, $r.T, 1000, 700, $true) | Out-Null
Start-Sleep 9; if ($p.HasExited) { "QUIT ferme" } else { "QUIT vivant"; Stop-Process -Id $p.Id -Force }
