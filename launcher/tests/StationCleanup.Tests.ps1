# Run from Windows PowerShell. No live scheduled tasks or registry values are modified.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '..\station\CleanStationStartup.ps1')
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$work = Join-Path $repo ('.build\station-cleanup-' + [guid]::NewGuid().ToString('N'))
$links = Join-Path $work 'Startup'
$null = New-Item -ItemType Directory -Path $links
function Assert-Check($Condition, $Reason) { if (-not $Condition) { throw $Reason } }

$launcher = 'C:\Old Setup\Launcher\Hangar.Launcher.exe'
$game = 'C:\Old Setup\Hangar\Gundam Assemble Hangar.exe'
foreach ($command in @("""$launcher"" --config old.json", "$game --fullscreen", 'Hangar.Launcher.exe', '"%LOCALAPPDATA%\Hangar.Launcher.exe"')) {
    Assert-Check (Get-HangarTarget $command -CommandLine) "Missed $command"
}
foreach ($command in @('notepad.exe "C:\Hangar.Launcher.exe"', '"C:\Test Hangar.Launcher.exe"', 'C:\Other.exe /Hangar.Launcher.exe', 'C:\Hangar.Launcher.exe.bak', 'cmd /c start C:\Hangar.Launcher.exe', 'C:\Games\Launcher.exe')) {
    Assert-Check (-not (Get-HangarTarget $command -CommandLine)) "Matched unrelated $command"
}

$shell = New-Object -ComObject WScript.Shell
foreach ($name in 'old','game','Hangar.Launcher') {
    $shortcut = $shell.CreateShortcut((Join-Path $links "$name.lnk"))
    $shortcut.TargetPath = @{old=$launcher;game=$game;'Hangar.Launcher'="$env:SystemRoot\notepad.exe"}[$name]
    $shortcut.Save()
}
$items = @(Get-ShortcutEntries $links User $shell)
Assert-Check ($items.Count -eq 2) 'Shortcut target filtering failed'
foreach ($item in $items) {
    $base = Join-Path $work (Split-Path $item.Name -Leaf)
    Disable-StationEntry $item $base
    Assert-Check ((Get-FileHash -LiteralPath "$base.lnk").Hash -eq $item.Hash) 'Shortcut backup mismatch'
}
Assert-Check ((Test-Path -LiteralPath "$links\Hangar.Launcher.lnk") -and -not (Get-ShortcutEntries $links User $shell)) 'Shortcut repeat scan failed'

$fake = [pscustomobject]@{Values=@{Old="""$game"" --fullscreen";Other='unrelated.exe'}}
$fake | Add-Member ScriptMethod OpenSubKey { $this }
$fake | Add-Member ScriptMethod GetValueNames { $this.Values.Keys }
$fake | Add-Member ScriptMethod GetValue { param($key) $this.Values[$key] }
$fake | Add-Member ScriptMethod GetValueKind { 'String' }
$fake | Add-Member ScriptMethod DeleteValue { param($key) $this.Values.Remove($key) }
$fake | Add-Member ScriptMethod Close {}
$entries = @(Get-RunEntries $fake 'test' User)
Assert-Check ($entries.Count -eq 1 -and $entries[0].Name -eq 'Old') 'Incorrect registry preview'
$fake.Values.Old = 'replaced.exe'
try { Disable-StationEntry $entries[0] "$work\stale"; throw 'Stale entry accepted' }
catch { if ($_ -notmatch 'changed since scan') { throw } }
$fake.Values.Old = $entries[0].Value
Disable-StationEntry $entries[0] "$work\run"
$backup = Get-Content "$work\run.json" -Raw | ConvertFrom-Json
Assert-Check ($fake.Values.Count -eq 1 -and $fake.Values.Other -and $backup.Value -eq $entries[0].Value) 'Run backup failed'

# Real scheduler COM definitions, never registered. Only the fake folder can be modified.
$service = New-Object -ComObject Schedule.Service
$service.Connect()
$def = $service.NewTask(0)
$def.Principal.UserId = $sid
$def.RegistrationInfo.Description = $stationDescription
$trigger = $def.Triggers.Create(9)
$trigger.UserId = $sid
$action = $def.Actions.Create(0)
$action.Path = $launcher
$task = [pscustomobject]@{Path="\$stationName";Name=$stationName;Enabled=$true;Xml=$def.XmlText;Definition=$def}
$folder = [pscustomobject]@{Task=$task;Deleted=$null}
$folder | Add-Member ScriptMethod GetTask { $this.Task }
$folder | Add-Member ScriptMethod DeleteTask { param($name) $this.Deleted=$name }
$entry = Get-TaskEntry $task $folder
Assert-Check ($entry.Kind -eq 'Remove task') 'Official setup task missed'
Disable-StationEntry $entry "$work\owned"
Assert-Check ($folder.Deleted -eq $stationName -and (Test-Path "$work\owned.xml")) 'Setup task removal failed'
$task.Path = '\Old\Previous task'
$task.Name = 'Previous task'
$entry = Get-TaskEntry $task $folder
Assert-Check ($entry.Kind -eq 'Disable task') 'Legacy task missed'
Disable-StationEntry $entry "$work\legacy"
Assert-Check (-not $task.Enabled -and -not (Get-TaskEntry $task $folder)) 'Legacy task still active'
$task.Enabled = $true
$def.Principal.UserId = 'S-1-5-21-100-200-300-400'
Assert-Check (-not (Get-TaskEntry $task $folder)) 'Another account was targeted'
$def.Principal.UserId = 'S-1-5-18'
Assert-Check ((Get-TaskEntry $task $folder).Scope -eq 'Shared') 'Shared scope not recognized'
$extra = $def.Actions.Create(0)
$extra.Path = 'notepad.exe'
Assert-Check (-not (Get-TaskEntry $task $folder)) 'Mixed task was targeted'
Write-Host 'PASS command matching, shortcuts, backups, stale entries, registry filtering, tasks and account isolation.'
