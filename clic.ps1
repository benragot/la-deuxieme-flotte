param([string]$swf, [string]$png)
Add-Type @"
using System; using System.Runtime.InteropServices;
public class W { [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
[DllImport("user32.dll")] public static extern void mouse_event(int f, int x, int y, int d, int e);
[DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
public struct R { public int L, T, Ri, B; } }
"@
Add-Type -A System.Windows.Forms,System.Drawing
$p = Start-Process -FilePath "$PWD\lecteur\flashplayer.exe" -ArgumentList "`"$swf`"" -PassThru
Start-Sleep 4; $p.Refresh(); $h = $p.MainWindowHandle; $r = New-Object W+R; [W]::GetWindowRect($h, [ref]$r) | Out-Null; [W]::SetForegroundWindow($h) | Out-Null
$x = [int](($r.L + $r.Ri) / 2); $y = [int](($r.T + $r.B) / 2); "fenetre $($r.L),$($r.T) $($r.Ri),$($r.B) clic $x,$y"
[W]::SetCursorPos($x, $y); Start-Sleep -m 300; [W]::mouse_event(8, 0, 0, 0, 0); Start-Sleep -m 100; [W]::mouse_event(16, 0, 0, 0, 0); Start-Sleep 2
$b = New-Object Drawing.Bitmap 1024,768; [Drawing.Graphics]::FromImage($b).CopyFromScreen(0,0,0,0,$b.Size); $b.Save("$PWD\$png")
Stop-Process -Id $p.Id -Force; Start-Sleep 1
