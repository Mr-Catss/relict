' Launch start_bot.bat minimized and inactive: no console flash, no focus steal.
' Keep this file ASCII: wscript reads .vbs using the system ANSI codepage.
Option Explicit

Dim shell, fso, folder, bat
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

folder = fso.GetParentFolderName(WScript.ScriptFullName)
bat = fso.BuildPath(folder, "start_bot.bat")

If Not fso.FileExists(bat) Then
    MsgBox "start_bot.bat not found next to start_bot_hidden.vbs.", 16, "RELICT Bot"
    WScript.Quit 1
End If

shell.CurrentDirectory = folder
' 6 = minimized and inactive (7 still activates the minimized window).
shell.Run """" & bat & """", 6, False
