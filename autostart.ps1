# Adds the status script to Windows startup and starts it. Remove: autostart.ps1 -Remove
param([switch]$Remove)
$link = Join-Path ([Environment]::GetFolderPath('Startup')) 'Vibecoding RPC.lnk'
if ($Remove) { Remove-Item -LiteralPath $link; "Removed $link"; return }
$py = (& python -c "import sys; print(sys.executable)").Trim()
& $py -m pip install -q --disable-pip-version-check -r (Join-Path $PSScriptRoot 'requirements.txt')
if ($LASTEXITCODE) { throw 'pip install failed' }
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($link)
$s.TargetPath = Join-Path (Split-Path $py) 'pythonw.exe'
$s.Arguments = '"' + (Join-Path $PSScriptRoot 'main.py') + '"'
$s.WorkingDirectory = $PSScriptRoot
$s.Save()
Start-Process -FilePath $link
"OK: $link -> $($s.TargetPath) $($s.Arguments)"
