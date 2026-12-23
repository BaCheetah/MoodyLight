; light.ahk - F7 in the game: MoodyLight on / off (play build of tools/play.py). AutoHotkey v2.
; A small marker in the top right corner of the game shows for a few seconds what the switch thinks whenever that
; changes: inside / under a roof / outside, off, forced. It reads the switch lines from kcd.log, is click-through,
; shows only while the game is in front and never reaches OBS (game capture). Shift+F7 shows the state again.
; The game folder comes from the environment variable KCD2_GAME or the first argument.
#Requires AutoHotkey v2.0
#SingleInstance Force

game := A_Args.Length ? A_Args[1] : EnvGet("KCD2_GAME")
if !FileExist(game "\Data\pak.cfg") {
    MsgBox("Game folder not found: set KCD2_GAME or pass it as the first argument.", "light.ahk")
    ExitApp()
}

put(text) {
    path := game "\moodylight_in.lua"
    try FileDelete(path ".tmp")
    FileAppend(text, path ".tmp", "UTF-8-RAW")
    loop 25 {       ; the game may have the file open for a moment
        try {
            FileMove(path ".tmp", path, 1)
            return
        }
        Sleep(20)
    }
}

#HotIf WinActive("ahk_exe KingdomCome.exe")
F7::put('return "l' A_Now A_MSec '"`n')
#HotIf

; --- inside / outside marker -----------------------------------------------------------------------------------
; Shows for SHOW_MS when the switch's state changes, then fades out. Shift+F7 shows the current state again.
mk := Gui("+AlwaysOnTop -Caption +ToolWindow +E0x20")       ; E0x20 = click-through
mk.BackColor := "010101"
mk.MarginX := 0, mk.MarginY := 0
mk.SetFont("s10 q5", "Segoe UI")
mkText := mk.AddText("c8c8c8c w190 Right", "")
SHOW_MS := 4000, FADE_STEPS := 8, MK_ALPHA := 210
logPos := 0, mkState := "", mkForce := "auto", mkOn := true, mkShown := "", mkUntil := 0, mkAlpha := 0
SetTimer(MarkerTick, 250)

MarkerText() {
    text := !mkOn ? "MoodyLight aus"
        : mkState = "in" ? "● drinnen"
        : mkState = "under" ? "◐ unter Dach"
        : mkState = "out" ? "○ draußen" : ""
    if (text != "" && mkOn && mkForce != "auto")
        text .= " (erzwungen)"
    return text
}

MarkerRead() {
    global logPos, mkState, mkForce, mkOn
    try {
        f := FileOpen(game "\kcd.log", "r")
        size := f.Length
        if (size < logPos)          ; a new game start writes a new log
            logPos := 0, mkState := ""
        if (size > logPos) {
            f.Pos := logPos
            chunk := f.Read()
            logPos := size
            Loop Parse, chunk, "`n", "`r" {
                line := A_LoopField
                if RegExMatch(line, "\[MoodyLight\] (inside|outside|under) at ", &m)
                    mkState := m[1] = "inside" ? "in" : m[1] = "outside" ? "out" : "under"
                else if RegExMatch(line, "\[MoodyLight\] status: (on|off), force (\w+)", &m)
                    mkOn := (m[1] = "on"), mkForce := m[2]
                else if RegExMatch(line, "\[MoodyLight\] force: (\w+)", &m)
                    mkForce := m[1]
                else if InStr(line, "[MoodyLight] loaded")
                    mkState := "", mkOn := true, mkForce := "auto"
            }
        }
        f.Close()
    }
}

MarkerTick() {
    global mkShown, mkUntil, mkAlpha
    MarkerRead()
    text := MarkerText()
    if (text != mkShown) {          ; a change: show it (also while the game is in the back, for when it comes forward)
        mkShown := text
        mkUntil := text = "" ? 0 : A_TickCount + SHOW_MS
    }
    front := WinActive("ahk_exe KingdomCome.exe")
    if (!front || mkUntil = 0) {
        if mkAlpha
            mk.Hide(), mkAlpha := 0
        return
    }
    left := mkUntil - A_TickCount
    alpha := left > 0 ? MK_ALPHA : Round(MK_ALPHA * (1 + left / (FADE_STEPS * 250)))
    if (alpha <= 0) {
        mk.Hide(), mkAlpha := 0, mkUntil := 0
        return
    }
    WinGetPos(&gx, &gy, &gw, &gh, "ahk_exe KingdomCome.exe")
    mkText.Value := text
    if !mkAlpha
        mk.Show("NoActivate x" (gx + gw - 210) " y" (gy + 10) " AutoSize")
    if (alpha != mkAlpha)
        WinSetTransColor("010101 " alpha, mk)
    mkAlpha := alpha
}

#HotIf WinActive("ahk_exe KingdomCome.exe")
+F7:: {
    global mkUntil
    if (MarkerText() != "")
        mkUntil := A_TickCount + SHOW_MS
}
#HotIf
