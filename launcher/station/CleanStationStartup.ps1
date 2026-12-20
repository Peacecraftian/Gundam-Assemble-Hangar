# Windows PowerShell 5.1. No registration, elevation, process termination or save changes.
[CmdletBinding()]
param([switch]$Preview)

$ErrorActionPreference = 'Stop'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$sid = $identity.User.Value
$stationName = "Gundam Station - $sid"
$stationDescription = "Start Gundam Station for $sid at interactive sign-in."
$targets = @('Hangar.Launcher.exe', 'Gundam Assemble Hangar.exe')
$script:incomplete = $false

function Get-HangarTarget([string]$Text, [switch]$CommandLine) {
    # Never match on a shortcut/task name alone, or on an argument to another program.
    $path = [Environment]::ExpandEnvironmentVariables($Text).Trim()
    if ($CommandLine) {
        if ($path -match '^"([^"]+)"(?:\s|$)') { $path = $Matches[1] }
        elseif ($path -match '^([^"]+?\.(?:exe|cmd|bat|com))(?:\s|$)') { $path = $Matches[1] }
        else { return }
    }
    $path = $path.Trim('"')
    if ($path -match '["<>|]' -or ($path -notin $targets -and $path -notmatch '^(?:[a-z]:[\\/]|\.{1,2}[\\/]|\\\\)')) { return }
    if (($path -split '[\\/]')[-1] -in $targets) { return $path }
}

function Write-ScanWarning([string]$Message) {
    $script:incomplete = $true
    Write-Warning $Message
}

function Get-ShortcutEntries($Folder, $Scope, $Shell) {
    if (-not $Folder -or -not (Test-Path -LiteralPath $Folder)) { return }
    foreach ($file in Get-ChildItem -LiteralPath $Folder -File -Force -Filter '*.lnk') {
        try {
            $link = $Shell.CreateShortcut($file.FullName)
            $target = Get-HangarTarget $link.TargetPath
            if ($target) {
                [pscustomobject]@{Kind='Shortcut'; Scope=$Scope; Name=$file.FullName; Target=$target
                    Hash=(Get-FileHash -LiteralPath $file.FullName).Hash}
            } elseif ($link.Arguments -match 'Hangar\.Launcher\.exe|Gundam Assemble Hangar\.exe') {
                Write-ScanWarning "Indirect shortcut left for manual review: $($file.FullName)"
            }
        } catch { Write-ScanWarning "Cannot inspect shortcut $($file.FullName): $_" }
    }
}

function Get-RunEntries($Hive, $Key, $Scope) {
    $reg = $Hive.OpenSubKey($Key)
    if (-not $reg) { return }
    try {
        foreach ($name in $reg.GetValueNames()) {
            if ($reg.GetValueKind($name) -notin 'String','ExpandString') { continue }
            $value = $reg.GetValue($name, $null, 'DoNotExpandEnvironmentNames')
            $target = Get-HangarTarget $value -CommandLine
            if ($target) {
                [pscustomobject]@{Kind='Run'; Scope=$Scope; Name=$name; Key=$Key; Hive=$Hive
                    Value=$value; Type=$reg.GetValueKind($name).ToString(); Target=$target}
            } elseif ($value -match 'Hangar\.Launcher\.exe|Gundam Assemble Hangar\.exe') {
                Write-ScanWarning "Indirect Run command left for manual review: $Scope $Key\$name"
            }
        }
    } finally { $reg.Close() }
}

function Get-TaskEntry($Task, $Folder) {
    $owned = $Task.Path -eq "\$stationName"
    if (-not $Task.Enabled -and -not $owned) { return }
    $def = $Task.Definition
    $startup = @($def.Triggers | Where-Object { $_.Type -in 8,9 }) # Boot or logon
    if (-not $startup -and -not $owned) { return }
    $launch = @($def.Actions | Where-Object { $_.Type -eq 0 -and (Get-HangarTarget $_.Path) })
    if (-not $launch) {
        if ($owned -or ($def.Actions.Arguments -match 'Hangar\.Launcher\.exe|Gundam Assemble Hangar\.exe')) {
            Write-ScanWarning "Unrecognized task left for manual review: $($Task.Path)"
        }
        return
    }
    if ($def.Actions.Count -ne 1 -or $startup.Count -ne $def.Triggers.Count -or -not $startup) {
        Write-ScanWarning "Mixed-purpose task left for manual review: $($Task.Path)"
        return
    }
    $principal = $def.Principal.UserId
    # Task Scheduler can return a bare account name even when registered by SID.
    if ($principal -and $principal -notmatch '^S-1-' -and $principal -ne $identity.Name) {
        try {
            $principal = [Security.Principal.NTAccount]::new($principal).Translate([Security.Principal.SecurityIdentifier]).Value
        } catch {
            Write-ScanWarning "Cannot verify account for task $($Task.Path). Left in place."
            return
        }
    }
    $scope = 'User'
    if ($principal -notin $sid, $identity.Name) {
        if ($principal -in 'SYSTEM','NT AUTHORITY\SYSTEM','S-1-5-18' -or $def.Principal.GroupId) {
            $scope = 'Shared'
        } else { return } # Another user's task
    }
    if ($owned -and ($scope -ne 'User' -or $def.RegistrationInfo.Description -ne $stationDescription -or
                     $def.Triggers.Count -ne 1 -or $startup[0].Type -ne 9)) {
        Write-ScanWarning "Station task name belongs to an unrecognized task: $($Task.Path)"
        return
    }
    $kind = if ($owned) { 'Remove task' } else { 'Disable task' }
    [pscustomobject]@{Kind=$kind; Scope=$scope; Name=$Task.Path; Target=$launch[0].Path
        Folder=$Folder; TaskName=$Task.Name; Xml=$Task.Xml}
}

function Get-TaskEntries($Folder) {
    try {
        foreach ($task in $Folder.GetTasks(1)) {
            try { Get-TaskEntry $task $Folder }
            catch { Write-ScanWarning "Cannot check task $($task.Path): $_" }
        }
        foreach ($child in $Folder.GetFolders(0)) { Get-TaskEntries $child }
    } catch { Write-ScanWarning "Cannot fully check task folder $($Folder.Path): $_" }
}

function Get-StationEntries {
    $shell = New-Object -ComObject WScript.Shell
    foreach ($scope in 'User','Shared') {
        if ($scope -eq 'User') {
            $hive = [Microsoft.Win32.Registry]::CurrentUser
            $folder = 'Startup'
        } else {
            $hive = [Microsoft.Win32.Registry]::LocalMachine
            $folder = 'CommonStartup'
        }
        try { Get-ShortcutEntries ([Environment]::GetFolderPath($folder)) $scope $shell }
        catch { Write-ScanWarning "Cannot check $scope Startup: $_" }
        foreach ($base in 'Software','Software\WOW6432Node') {
            foreach ($leaf in 'Run','RunOnce','Policies\Explorer\Run') {
                $key = "$base\Microsoft\Windows\CurrentVersion\$leaf"
                try { Get-RunEntries $hive $key $scope }
                catch { Write-ScanWarning "Cannot check $scope registry $key : $_" }
            }
        }
    }
    try {
        $service = New-Object -ComObject Schedule.Service
        $service.Connect()
        Get-TaskEntries ($service.GetFolder('\'))
    } catch { Write-ScanWarning "Cannot connect to Task Scheduler: $_" }
}

function Disable-StationEntry($Entry, $BackupPath) {
    # Recheck the previewed item and back it up before changing it.
    switch ($Entry.Kind) {
        'Shortcut' {
            if ((Get-FileHash -LiteralPath $Entry.Name).Hash -ne $Entry.Hash) { throw 'Shortcut changed since scan.' }
            $Entry.Name | Set-Content -LiteralPath "$BackupPath.txt" -Encoding UTF8
            Move-Item -LiteralPath $Entry.Name -Destination "$BackupPath.lnk"
        }
        'Run' {
            $reg = $Entry.Hive.OpenSubKey($Entry.Key, $true)
            try {
                if ($reg.GetValue($Entry.Name, $null, 'DoNotExpandEnvironmentNames') -cne $Entry.Value -or
                    $reg.GetValueKind($Entry.Name).ToString() -ne $Entry.Type) { throw 'Run entry changed since scan.' }
                $Entry | Select-Object Scope,Key,Name,Type,Value | ConvertTo-Json |
                    Set-Content -LiteralPath "$BackupPath.json" -Encoding UTF8
                $reg.DeleteValue($Entry.Name)
            } finally { if ($reg) { $reg.Close() } }
        }
        { $_ -in 'Remove task','Disable task' } {
            $task = $Entry.Folder.GetTask($Entry.TaskName)
            if ($task.Xml -cne $Entry.Xml) { throw 'Task changed since scan.' }
            $Entry.Xml | Set-Content -LiteralPath "$BackupPath.xml" -Encoding Unicode
            if ($Entry.Kind -eq 'Remove task') { $Entry.Folder.DeleteTask($Entry.TaskName, 0) }
            else { $task.Enabled = $false }
        }
        default { throw 'Unsupported startup entry.' }
    }
}

function Invoke-StationCleanup {
    Write-Host "Gundam Station startup check for $($identity.Name)"
    Write-Host 'Checking sign-in tasks, Startup shortcuts and Run entries...'
    $entries = @(Get-StationEntries)
    foreach ($entry in $entries) {
        $label = if ($entry.Kind -eq 'Run') { "$($entry.Key)\$($entry.Name)" } else { $entry.Name }
        Write-Host "[$($entry.Scope)] $($entry.Kind)  $label"
        Write-Host "  -> $($entry.Target)"
    }
    if (-not $entries) {
        Write-Host 'No matching automatic starts found in the locations checked.'
        return
    }
    $shared = @($entries | Where-Object Scope -eq 'Shared')
    $admin = [Security.Principal.WindowsPrincipal]::new($identity).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if ($shared -and -not $admin) {
        Write-Warning 'Shared entries need Run as administrator. They will be left in place.'
    }
    if ($Preview) { Write-Host 'Preview only. No changes made.'; return }
    Write-Host 'Moves shortcuts to backup, removes Run values and the Station setup task,'
    Write-Host 'and disables other matching tasks. Your games and running apps stay intact.'
    $prompt = 'Type CLEAN for your account'
    if ($shared -and $admin) { $prompt += ', or ALL to include shared entries for all users' }
    $answer = Read-Host "$prompt. Press Enter to cancel"
    if ($answer -eq 'CLEAN') { $entries = @($entries | Where-Object Scope -eq 'User') }
    elseif ($answer -ne 'ALL' -or -not $admin -or -not $shared) {
        Write-Host 'Cancelled. No changes made.'
        return
    }
    if (-not $entries) { Write-Host 'No current-user changes to make.'; return }
    $base = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Gundam Assemble Hangar\Startup Backups'
    $backup = Join-Path $base (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
    $null = New-Item -ItemType Directory -Path $backup
    Write-Host "Backup folder: $backup"
    $i = 0
    foreach ($entry in $entries) {
        $i++
        try {
            Disable-StationEntry $entry (Join-Path $backup "$i")
            Write-Host "Cleared $($entry.Kind) $($entry.Name)"
        } catch { Write-ScanWarning "Could not clear $($entry.Name): $_" }
    }
    $remaining = @(Get-StationEntries)
    if ($remaining) { Write-ScanWarning "$($remaining.Count) matching entries remain. Run the check again before enabling startup." }
    elseif (-not $script:incomplete) {
        Write-Host 'No matching entries remain. Sign out and back in to check.'
        Write-Host 'To enable one automatic start, run StationStartup.cmd once from the new Setup folder and press E.'
    }
}

if ($MyInvocation.InvocationName -ne '.') {
    Invoke-StationCleanup
    if ($script:incomplete) { Write-Warning 'Some items need review. See warnings above.'; exit 1 }
}
