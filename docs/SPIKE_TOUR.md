# Spike tour

Keys (`tools/tour.ahk`, only while the game is in front): **F6** next, **Shift+F6** back, **F7** start values <-> step, **F8** automatic run, **End** = start values.
The step shows on screen for 2 s (needs MoodyLUT). Nothing is saved; a restart of the game resets everything.

## Part 1: values, in the running game (no restart), ~10 min
1. Panelled room of the 17:02 shot, same view. F6 through the steps, then F7 on the interesting ones.
2. F8 and stand still, hands off the mouse (~2 min: 13 steps x 8 s + switching). OBS records by itself. End of the run = start values.
3. Dark half of the hall (17:11:58): F8 again. One torch-lit or night view: F8 again, as the control.

Questions: do steps 1 and 4 change anything at all (else the value is dead)? Light through walls or around doors? Which step is still "dark, but I see the corner"?

## Part 2: new shader, after a restart, ~10 min
Game closed: `python -I tools/build_dev.py --from-work`, `moody pak enable light`. The first start can take longer.
1. Load the same save. Picture broken, black or without light: close the game, `moody pak disable light`, done.
2. `python -I tools/tour.py use shader`, then as above: F6, F7, F8 in the same rooms.
3. Step 0 has to look like part 1's start: that checks that the pak itself changes nothing. Steps 1 and 2 show how much light the corner shadow controls.
4. Walk and turn at step 5: noise, halos around people, flicker.

Results: `notes/tour/<time>/` (`numbers.txt`, `sheet.png`, recording). Afterwards: decide, `End`, pak off unless it stays on purpose.
