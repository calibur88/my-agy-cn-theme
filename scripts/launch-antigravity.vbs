Option Explicit
Dim sh, exe, daemon, p, running, q
Set sh = CreateObject("WScript.Shell")
q = Chr(34)
exe = sh.ExpandEnvironmentStrings("%LOCALAPPDATA%\Programs\antigravity\Antigravity.exe")
daemon = sh.ExpandEnvironmentStrings("%USERPROFILE%\.gemini\antigravity\scripts\antigravity-codex-daemon.mjs")
sh.Run q & exe & q & " --remote-debugging-port=0", 1, False
If Not CreateObject("Scripting.FileSystemObject").FileExists(daemon) Then WScript.Quit
running = False
For Each p In GetObject("winmgmts:\\.\root\cimv2").ExecQuery("SELECT CommandLine FROM Win32_Process WHERE Name='node.exe'")
  If Not IsNull(p.CommandLine) Then
    If InStr(1, p.CommandLine, daemon, 1) Or InStr(1, p.CommandLine, "\codex-theme\core\daemon.mjs", 1) Then running = True
  End If
Next
If Not running Then sh.Run q & "@NODE_EXE@" & q & " --disable-warning=ExperimentalWarning " & q & daemon & q, 0, False
