; tour.ahk - keys for tools/tour.py while the game is in front. AutoHotkey v2.
; F6 next step, Shift+F6 back, F7 start values <-> step, F8 automatic run (stand still), End = start values.
#Requires AutoHotkey v2.0
#SingleInstance Force

pid := 0

go(verb) {
    global pid
    if (pid && ProcessExist(pid))       ; one at a time
        return
    try
        Run(A_ComSpec ' /c python.exe -I "' A_ScriptDir '\tour.py" ' verb ' > "' A_Temp '\moodytour.log" 2>&1', , "Hide", &pid)
    catch
        TrayTip("python.exe not found on PATH", "tour.ahk")
}

#HotIf WinActive("ahk_exe KingdomCome.exe")
F6::go("next")
+F6::go("prev")
F7::go("ab")
F8::go("auto")
End::go("end")
#HotIf
