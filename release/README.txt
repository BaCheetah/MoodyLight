MoodyLight
==========
Daylight belongs at the window, not in the corner.


INSTALL
-------
  1. Extract the zip into your game folder, the one that contains Bin, Data, Engine and
     Mods. It brings Engine\MoodyLight.pak and the folder Mods\moodylight.
  2. Open Data\pak.cfg in Notepad. Directly below the line engine\shadersbin.pak add this
     line and save.

         engine\MoodyLight.pak

  3. Open Mods\mod_order.txt in Notepad (create it if it does not exist), add this line and
     save:

         moodylight

  4. Start the game and load a save.
  Not sure it runs? Open the console with ~ and type mi_status. Unknown command: the line in
  mod_order.txt is missing. Corners still glow: the line in pak.cfg is missing or sits above
  engine\shadersbin.pak.

GOOD TO KNOW
------------
  - Manual install, about three minutes. The mod has two halves: an engine file, which
    Vortex and the in-game mod list cannot load, and a small script mod. You copy both at
    once and add one line to two files.
  - One mod per engine file. Does not work together with mods that replace the shaders
    Total_Illumination.cfx or HDRPostProcess.cfx.
  - Other light mods: if a mod such as Enhanced Global Illumination already sets one of the
    same light values, MoodyLight leaves that value to it. You then get a mix that nobody
    has tested.
  - The sky part has no switch. mi_off gives you the game's own light back while you play,
    but the calmer sky stays until you take the engine file out.
  - Tuned on an HDR OLED together with MoodyLUT. It works without MoodyLUT. It has not been
    tested on SDR.
  - A yard gets darker after two steps? The game does that with and without this mod: in a
    few places it takes the open air for a room.
  - Works with MoodyRain, MoodyClouds, MoodyWeather and MoodyLUT, and with regular Mods
    folder mods.

UNINSTALL
---------
  Delete the folder Mods\moodylight and the file Engine\MoodyLight.pak, and remove the two
  lines: moodylight from Mods\mod_order.txt, engine\MoodyLight.pak from Data\pak.cfg.
  Nothing is written into your saves or settings, so you can add or remove it at any time.

UPDATE
------
  - Updating: extract the new zip over the old one, both lines stay.
  - Still the old look after an update? Clear the shader cache: close the game and delete
    the folder Saved Games\kingdomcome2\shaders\cache in your Windows user folder; the game
    builds it again (the first minutes can stutter). On AMD also reset the driver's cache:
    AMD Software, Settings, Graphics, Advanced, Reset Shader Cache.
  - After a game update: Steam may restore pak.cfg, just add the line again. If a patch
    changes one of the two shaders, wait for an update of MoodyLight.

CONSOLE (optional, open it with ~)
----------------------------------
  mi_status              what is on, and whether the mod takes your place for a room
  mi_off / mi_on         the game's own light / MoodyLight again, handy for comparing (give
                         it a few seconds)
  mi_set room <1-2>      how far bounced light carries: 1 is the game, 1.2 is MoodyLight
  mi_set window <0.5-3>  daylight at windows and doors: 1 is the game, 2 is MoodyLight
  mi_set face <0-0.1>    light on people in the dark: 0.0015 is the game, 0.01 is MoodyLight
  mi_set shadow <0.3-1>  strength of contact shadows inside rooms: 1 is the game, 0.8 is
                         MoodyLight
  mi_set leak <0|1>      daylight through walls: 0 as in the game, 1 stopped
  These switches last until you quit the game. The mod logs to kcd.log with the tag
  [MoodyLight].

LINKS
-----
  Source        https://github.com/BaCheetah/MoodyLight
  MoodyRain     https://www.nexusmods.com/kingdomcomedeliverance2/mods/4064
  MoodyClouds   https://www.nexusmods.com/kingdomcomedeliverance2/mods/4106
  MoodyWeather  https://www.nexusmods.com/kingdomcomedeliverance2/mods/4108
  MoodyLUT      https://www.nexusmods.com/kingdomcomedeliverance2/mods/4188
