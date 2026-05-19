Set WshShell = CreateObject("WScript.Shell")
' The 0 at the end means "Hide the window"
WshShell.Run chr(34) & "run.bat" & Chr(34), 0
Set WshShell = Nothing
