# SPDX-License-Identifier: AGPL-3.0-only
r"""自更新脚本（VBS）：模板、纯 ASCII 校验、落盘。

两条**硬约束**（同一个坑踩过两次，别动）：

* **纯 ASCII**：Windows Script Host 按 ANSI 读 .vbs。模板里连注释都不能有非 ASCII
  （2026-10-01 我往注释里写了中文 —— write_text(encoding="ascii") 抛
  UnicodeEncodeError —— 被宽泛 except 吞成「生成更新脚本失败」—— 下载成功却替换失败）；
* **无 BOM**：带 UTF-8 BOM 会在第 1 行第 1 个字符报「无效字符 800A0408」（2026-09-27 实测）。

模板里的**三个路径走命令行参数**，不内联：exe 可能装在中文路径下，内联就会让
encoding="ascii" 直接抛异常（自更新在那种机器上完全不可用）。
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

VBS_TEMPLATE = r'''Option Explicit
' EndfieldModController self-update script (generated; deletes itself when done).
' Runs fully hidden: waits for the main process via WMI, never calls tasklist, no console window.
'
' NOTE: keep this file ASCII-only. Windows Script Host reads .vbs as ANSI and does NOT
' accept a UTF-8 BOM -- a BOM makes it fail with "Invalid character" (0x800A0408) on
' line 1, char 1, which is exactly what happened before (2026-09-27).
Dim fso, sh, wmi, procs, target, newFile, backup, i, failed, ts, procname, rolled_ok
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
' Paths come from the COMMAND LINE, never inlined: this script has to stay pure
' ASCII (WSH reads .vbs as ANSI), while the exe may well live under a non-ASCII
' path (C:\Users\<CJK>\...). Inlining them made write_text(encoding="ascii")
' raise UnicodeEncodeError -> self-update was completely unusable on such paths.
If WScript.Arguments.Count < 3 Then WScript.Quit 2
target   = WScript.Arguments(0)
newFile  = WScript.Arguments(1)
procname = WScript.Arguments(2)
backup   = target & ".old"
failed  = False

' 1) wait until the running program exits (up to 60 seconds)
Set wmi = GetObject("winmgmts:\\.\root\cimv2")
For i = 1 To 120
  Set procs = wmi.ExecQuery("SELECT ProcessId FROM Win32_Process WHERE Name='" & procname & "'")
  If procs.Count = 0 Then Exit For
  WScript.Sleep 500
Next
' Give the OS a short moment to release the file lock before touching the exe.
' (Kept short on purpose: the longer this window, the more likely the user starts
'  the old exe while it is being swapped -- see the note in step 2.)
WScript.Sleep 1000

' 2) swap in the new file
'    Write the new build to "<target>.new" FIRST, then rename it into place.
'    Reason: a plain CopyFile over the running exe leaves a half-written file for a
'    moment, and anyone starting the exe in that window reads a broken file
'    (seen as "Failed to load Python DLL" / "Error -3 while decompressing data",
'    2026-09-27). With a rename, the target is either the complete old file or the
'    complete new file -- never a partial one.
On Error Resume Next
If fso.FileExists(backup) Then fso.DeleteFile backup, True
If fso.FileExists(target & ".new") Then fso.DeleteFile target & ".new", True
Err.Clear
fso.CopyFile newFile, target & ".new", True
If Err.Number <> 0 Then failed = True
Err.Clear
If Not failed Then
  fso.MoveFile target, backup
  If Err.Number <> 0 Then
    Err.Clear
    fso.CopyFile target, backup, True
  End If
  Err.Clear
  If fso.FileExists(target) Then fso.DeleteFile target, True
  fso.MoveFile target & ".new", target
  If Err.Number <> 0 Then failed = True
End If

' 3) on failure, roll back to the previous version
If failed Then
  Err.Clear
  If fso.FileExists(target & ".new") Then fso.DeleteFile target & ".new", True
  ' NOTE (2026-10-04): the rollback must NOT "delete target first, then MoveFile backup".
  ' It used to be exactly that, under `On Error Resume Next`: if the MoveFile failed
  ' (antivirus lock / permissions) the target was ALREADY deleted while the backup sat
  ' on disk unnoticed, and the script still wrote "Rolled back to the previous version."
  ' => the user saw "update failed" but the program file was simply gone.
  ' Now: CopyFile back over the target (the backup is left untouched), then verify the
  ' target really exists; if verification fails we write the backup path into the notice
  ' file so the user can copy it back manually, and we do NOT try to launch anything.
  rolled_ok = False
  If fso.FileExists(backup) Then
    fso.CopyFile backup, target, True
    If Err.Number = 0 Then rolled_ok = fso.FileExists(target)
    Err.Clear
  End If
  On Error Resume Next
  Set ts = fso.CreateTextFile(fso.GetParentFolderName(target) & "\update-failed.txt", True)
  If Err.Number = 0 Then
    If rolled_ok Then
      ts.WriteLine "Update failed (" & Now & "). Rolled back to the previous version."
    Else
      ts.WriteLine "Update failed (" & Now & ") and the automatic rollback did NOT succeed."
      ts.WriteLine "The previous version is still at: " & backup
      ts.WriteLine "Copy it over EndfieldModController.exe manually."
    End If
    ts.Close
  End If
  If Not rolled_ok Then
    ' Nothing to launch: exit quietly instead of silently failing to start a missing exe.
    fso.DeleteFile WScript.ScriptFullName, True
    WScript.Quit 1
  End If
  WScript.Sleep 1500
  sh.Run """" & target & """", 1, False
  ' Same wait as in step 4: the rollback branch used to delete this script and exit
  ' right away, which makes the new instance report
  ' "invalid originating onefile parent process (PID not found)".
  For i = 1 To 40
    Set procs = wmi.ExecQuery("SELECT ProcessId FROM Win32_Process WHERE Name='" & procname & "'")
    If procs.Count > 0 Then Exit For
    WScript.Sleep 1000
  Next
  WScript.Sleep 15000
  fso.DeleteFile WScript.ScriptFullName, True
  WScript.Quit 1
End If

' 4) start the new version and clean up
' The exe was renamed into place (not half-written), so a short settle is enough.
WScript.Sleep 1000
sh.Run """" & target & """", 1, False

' PyInstaller 6.x (onefile) validates the PARENT process of the child it spawns --
' see pyinstaller issue #9513 / PR #9520: having another program in between breaks
' the check. The chain here is: old exe -> this script (wscript.exe) -> new exe.
' If this script exits while the new instance's bootloader is still unpacking, the
' new instance shows "Security validation failure: invalid originating onefile
' parent process (PID not found)!". The 2026-10-01 occurrence was NOT fixed by
' waiting longer -- the real cause was inherited _MEIPASS2/_PYI_* env vars in the
' launching process (see apply_update()). Still, keep this script alive until the
' new build is really up: a finished onefile start shows TWO processes (parent
' bootloader + the child it spawns after unpacking), so wait for count >= 2.
' (This template must stay pure ASCII: WSH reads .vbs as ANSI. Comments included!)
For i = 1 To 120
  Set procs = wmi.ExecQuery("SELECT ProcessId FROM Win32_Process WHERE Name='" & procname & "'")
  If procs.Count >= 2 Then Exit For
  WScript.Sleep 1000
Next
WScript.Sleep 5000
On Error Resume Next
fso.DeleteFile backup, True
fso.DeleteFile newFile, True
fso.DeleteFile target & ".new", True
' Also delete the ORIGINAL download (newFile is "<payload>.new"): leaving it in
' runtime\_update\ makes pending_payload() report a pending update forever,
' so the UI keeps saying "restart to finish updating" after a successful swap
' (2026-10-06, user: "clicked restart but it still says update finished").
If InStr(newFile, ".new") > 0 Then
  fso.DeleteFile Left(newFile, Len(newFile) - 4), True
End If
fso.DeleteFile WScript.ScriptFullName, True
'''


def template() -> str:
    r"""VBS 模板本体（**内容与行尾是硬约束**，回归测试 test_selfupdate_template 钉住）。"""
    return VBS_TEMPLATE


def ensure_ascii(text: str) -> str:
    """纯 ASCII 校验：不通过就让 UnicodeEncodeError 冒出去（由用例层折成人话）。"""
    text.encode("ascii")
    return text


def write_script(text: str, dest: Any) -> None:
    """落盘成 .vbs：ASCII + CRLF，**绝不带 BOM**。"""
    Path(dest).write_text(text, encoding="ascii", newline="\r\n")
