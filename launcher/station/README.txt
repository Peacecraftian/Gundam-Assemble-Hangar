GUNDAM STATION
Portable edition for Windows 11 x64

LATEST FULL STATION DOWNLOAD
https://github.com/Peacecraftian/Gundam-Assemble-Hangar/releases/latest
Choose the Windows-x64.zip asset for the complete station. The Standalone
ZIP contains the game only.

FIRST RUN
1. In File Explorer, right-click the ZIP and choose Extract All. Choose a
   writable local folder, for example Documents\Game Station. Allow about
   300 MB for the extracted files in addition to the ZIP.
2. Open Gundam-Station\Launcher and double-click Hangar.Launcher.exe.
   The terminal opens fullscreen. Its diagnostics should show the Hangar
   executable ready and all three local references available.
3. Select ENTER HANGAR to open Mission Sortie fullscreen. To return to the
   terminal, close Hangar with Alt+F4. Esc switches Hangar to windowed mode.
   To leave the terminal, select MAINTENANCE, then RETURN TO DESKTOP.

Keep Launcher, Hangar and Setup together. Copy the entire Gundam-Station
folder to move the station. Both Windows runtimes are included. The game
runs offline. Opening a rules PDF uses the PC's default PDF reader.

SAVES AND BACKUP
Starting Hangar through the terminal creates Data\match.sqlite3 inside
Gundam-Station on first use. This is a new station save. With both programs
closed, back up the whole Data folder, including any SQLite sidecar files.
Extract upgrades to a fresh folder. Copy the backed-up Data folder into
the new Gundam-Station folder. Open the new Launcher\Hangar.Launcher.exe
and update shortcuts that still point to the old folder.
Opening Hangar\Gundam Assemble Hangar.exe directly without arguments uses
the game's regular per-user save. Use the terminal for station play.

CLEAN UP DUPLICATE STARTS
1. Close the game and terminal. Back up Data as described above. Sign in
   as the account used for play. Extract the ZIP before using Setup.
2. Double-click Setup\CleanStationStartup.cmd. Keep the .ps1 file beside
   it. Review the target paths, including old locations. Press Enter to
   cancel or type CLEAN to clear matching entries for this account.
   From a command prompt, CleanStationStartup.cmd /preview only scans.
3. If shared entries are reported, review them before using Run as
   administrator. Type ALL only if the shared entries should be cleared
   for everyone. If elevation uses another account, CLEAN refers to that
   account. Never enable startup from the administrator account for play.
4. Sign out and back in. Check that no copy opens automatically. Test the
   new launcher manually, then enable just one sign-in task below.
   Do not also put a shortcut in the Startup folder.

The check covers direct launches of Hangar.Launcher.exe and Gundam
Assemble Hangar.exe from Startup shortcuts, Run and RunOnce values
(including policy Run), and scheduled logon or boot tasks. It removes
the setup task so it can be recreated and disables other matching tasks.
It leaves other users' tasks, mixed-purpose tasks, indirect scripts,
Windows sign-in settings, installed programs and game saves alone.
Check custom scripts or Windows restart-app settings manually if needed.

Each cleanup backs up affected entries under
%LOCALAPPDATA%\Gundam Assemble Hangar\Startup Backups. To undo, move
a .lnk back to the path in its .txt file, re-enable disabled tasks in
Task Scheduler or import a removed task's XML. Run entries are saved in
JSON with their names, types and data for manual restoration under
HKEY_CURRENT_USER (User) or HKEY_LOCAL_MACHINE (Shared).

OPTIONAL START AT SIGN-IN
First test the station manually. From your normal account, double-click
Setup\StationStartup.cmd and press E to enable. At your next Windows sign-in,
Task Scheduler opens this copy of the terminal on your desktop. To remove
the task, run the same utility and press R. Press Q to leave without changes.

Remove the task before moving the folder, then run the setup script again
from the new location. Setup uses an account-specific task name and refuses
to overwrite an existing task. If Windows blocks the downloaded script,
review it and use its file Properties > Unblock if available and permitted
by your device policy. Manual launch works independently of this utility.

TROUBLESHOOTING
If ENTER HANGAR is unavailable, check that you extracted the full ZIP and
that Hangar\Gundam Assemble Hangar.exe and its _internal folder are present.
If the terminal reports Exit 2, check Launcher\launcher.json and the game
version. Older game builds reject --fullscreen. Extract the matched pair
from this ZIP into a fresh folder. Do not mix files across releases.
Maintenance can open the launcher log. The log is in the Windows user's
local app data under Gundam Assemble Hangar\Launcher\Logs.

License and asset notices accompany the programs in Launcher\Licenses,
Hangar\_internal\NOTICE.md and Hangar\_internal\Licenses.
