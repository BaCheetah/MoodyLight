"""Spike tour: switches light values in the running game, step by step, and measures them (dev tool, never released).

  python -I tools/tour.py read                 log the live values, change nothing
  python -I tools/tour.py use values|source|places|shader  which tour (shader needs the MoodyLight dev pak in the game)
  python -I tools/tour.py next | prev | ab | go N | end
  python -I tools/tour.py auto [--hold 8]      every step, one OBS recording, numbers + sheet in notes/tour/<time>/
  tools/tour.ahk: F6 next, Shift+F6 back, F7 start values <-> step, F8 auto run (stand still), End = start values

Goes through MoodyLab's MoodyShot mod, which runs <game>/moodyshot_in.lua once a second. The values the game had at the
first call are kept and come back with 'end'. Nothing is saved: a restart of the game also resets everything.
Needs MoodyLab next to this repo, OBS as for F10 (Rec.2100 PQ), numpy, ffmpeg.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAB = os.path.join(os.path.dirname(ROOT), 'MoodyLab', 'tools')
sys.path.insert(0, LAB)
STATE = os.path.join(ROOT, 'notes', 'tour_state.json')

AO, SKY, SUN, GI = 'r_ssdoAmountAmbient', 'e_svoTI_IndoorSkyMultiplier', 'e_svoTI_IndoorSunMultiplier', 'e_svoTI_DiffuseAmplifier'
SKYC, POINT, REFL = 'e_svoTI_SkyColorMultiplier', 'e_svoTI_PointLightsMultiplier', 'e_svoTI_MinReflectance'
MODE, PART = 'r_ssdoFadeoutBegin', 'r_ssdoFadeoutEnd'
SH, ST, CO = 'r_HDRTonemappingShadowWH', 'r_HDRTonemappingLinearStartWH', 'r_HDRTonemappingContrastWH'
CVARS = [AO, SKY, SUN, GI, MODE, PART, SH, ST, CO, SKYC, POINT, REFL]


def mode(m, part=100):
    return {MODE: 2001 + m, PART: 4000 + part}


# (text on screen, values on top of the start values)
TOURS = {
    'values': [
        ('0 start', {}),
        ('1 no corner shadow (check)', {AO: 0}),
        ('2 corner shadow 1.6', {AO: 1.6}),
        ('3 corner shadow 1.2', {AO: 1.2}),
        ('4 indoor sky and sun 1.0 (check)', {SKY: 1, SUN: 1}),
        ('5 indoor sky 0.4 sun 0.45', {SKY: .4, SUN: .45}),
        ('6 bounce light x 1.5', {GI: 1.5}),
        ('7 1.6 + sky 0.4 sun 0.45', {AO: 1.6, SKY: .4, SUN: .45}),
        ('8 1.2 + sky 0.6 sun 0.6', {AO: 1.2, SKY: .6, SUN: .6}),
        ('9 only MoodyLUT 1.45', {SH: 1.52}),
        ('10 only MoodyLUT 1.35', {SH: 1.38}),
        ('11 step 7 + MoodyLUT 1.45', {AO: 1.6, SKY: .4, SUN: .45, SH: 1.52}),
        ('12 start again', {}),
    ],
    # which light reaches the corners at all: strong values on purpose (2026-12-20, after 'values' showed the indoor values dead)
    'source': [
        ('0 start', {}),
        ('1 bounce light off', {GI: 0}),
        ('2 bounce light x 3', {GI: 3}),
        ('3 indoor sky and sun 10', {SKY: 10, SUN: 10}),
        ('4 sky light x 3', {SKYC: -2.4}),
        ('5 lamps in the bounce light x 4', {POINT: 4}),
        ('6 dark surfaces bounce 0.6', {REFL: .6}),
        ('7 start again', {}),
    ],
    # night 14 L1: how much bounce light per place
    'places': [
        ('0 game shadow', mode(0)),
        ('1 new shadow', mode(4)),
        ('2 new + bounce light x 1.5', {**mode(4), GI: 1.5}),
        ('3 new + bounce light x 2', {**mode(4), GI: 2}),
        ('4 new + bounce light x 2.5', {**mode(4), GI: 2.5}),
        ('5 game shadow again', mode(0)),
    ],
    # night 14 L5: the user saw bright areas lifted a little by the play build (new shadow + bounce x 2): how far can
    # the bounce light come down while the dark parts still gain? Criterion: bright x within 1.02-1.05.
    'bright': [
        ('0 game shadow', mode(0)),
        ('1 new shadow, bounce as the game', mode(4)),
        ('2 new + bounce light x 1.25', {**mode(4), GI: 1.25}),
        ('3 new + bounce light x 1.5', {**mode(4), GI: 1.5}),
        ('4 new + bounce light x 1.75', {**mode(4), GI: 1.75}),
        ('5 new + bounce light x 2 (play build)', {**mode(4), GI: 2}),
        ('6 game shadow again', mode(0)),
    ],
    # night 14 L5c: the winner candidate (pak b50p10) at three bounce steps between 1 and 1.25
    'win': [
        ('0 game shadow', mode(0)),
        ('1 new shadow, bounce x 1.0', mode(4)),
        ('2 new + bounce light x 1.1', {**mode(4), GI: 1.1}),
        ('3 new + bounce light x 1.15', {**mode(4), GI: 1.15}),
        ('4 new + bounce light x 1.25', {**mode(4), GI: 1.25}),
        ('5 game shadow again', mode(0)),
    ],
    # night 14 F5 (after the handback): MoodyLUT's new lighter steps (1.40 = SH 1.49, 1.30 = SH 1.37, the play depth
    # 1.55 = SH 1.67) as a second way to readable corners, against and with the winner (pak b50p10, bounce x 1.15)
    'lut': [
        ('0 game shadow', mode(0)),
        ('1 winner', {**mode(4), GI: 1.15}),
        ('2 game shadow + MoodyLUT 1.40', {**mode(0), SH: 1.49}),
        ('3 game shadow + MoodyLUT 1.30', {**mode(0), SH: 1.37}),
        ('4 winner + MoodyLUT 1.40', {**mode(4), GI: 1.15, SH: 1.49}),
        ('5 game shadow again', mode(0)),
    ],
    # night 14 F2 / F4: game shadow against the winner's shape in the installed pak (faces; sample patterns per pak)
    'pair': [
        ('0 game shadow', mode(0)),
        ('1 new shadow + bounce x 1.15', {**mode(4), GI: 1.15}),
        ('2 game shadow again', mode(0)),
        ('3 new shadow + bounce x 1.15 again', {**mode(4), GI: 1.15}),
    ],
    'shader': [
        ('0 game shadow', mode(0)),
        ('1 no corner shadow (check)', mode(1)),
        ('2 no ambient light (check)', mode(2)),
        ('3 softer curve', mode(3)),
        ('4 new shadow 50', mode(4, 50)),
        ('5 new shadow 100', mode(4)),
        ('6 new + bounce light x 2', {**mode(4), GI: 2}),
        ('7 new + MoodyLUT 1.45', {**mode(4), SH: 1.52}),
        ('8 new + bounce x 2 + MoodyLUT 1.45', {**mode(4), GI: 2, SH: 1.52}),
        ('9 game shadow again', mode(0)),
    ],
}


def load():
    try:
        with open(STATE, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {'tour': 'values', 'step': 0, 'last': 1, 'base': None, 'session': None}


def save(s):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, 'w', encoding='utf-8') as f:
        json.dump(s, f, indent=1)


def chunk(rid, values, text=None):
    """Lua for the inbox: runs once per id, then logs what the game really holds. Returns no request."""
    sets = ''.join('  pcall(System.SetCVar, "%s", %s)\n' % (k, repr(float(v))) for k, v in values.items())
    say = '  if MoodyLUT and MoodyLUT.say then pcall(MoodyLUT.say, "%s", 2) end\n' % text if text else ''
    names = ', '.join('"%s"' % c for c in CVARS)
    return ('if MoodyTourId ~= "%s" then\n  MoodyTourId = "%s"\n%s%s  local t = {}\n  for _, n in ipairs({ %s }) do\n'
            '    local _, v = pcall(System.GetCVar, n)\n    t[#t + 1] = n .. "=" .. tostring(v)\n  end\n'
            '  System.LogAlways("[MoodyTour] %s " .. table.concat(t, " "))\nend\nreturn {}\n'
            % (rid, rid, sets, say, names, rid))


def send(game, values, text=None, wait=8.0):
    """-> live values after the change, or exits when the game does not answer."""
    import snap
    rid, log = 't%d' % int(time.time() * 1000), os.path.join(game, 'kcd.log')
    start = snap.log_size(log)
    snap.write_request(game, chunk(rid, values, text))
    end = time.time() + wait
    try:
        while time.time() < end:
            with open(log, 'rb') as f:
                f.seek(start if snap.log_size(log) >= start else 0)
                m = re.search(r'\[MoodyTour\] %s ([^\r\n]*)' % rid, f.read().decode('utf-8', 'replace'))
            if m:
                return {k: float(v) for k, v in re.findall(r'(\w+)=(-?[\d.]+(?:e-?\d+)?)', m.group(1))}
            time.sleep(0.1)
    finally:
        snap.write_request(game, 'return {}\n')      # never runs again after a restart
    sys.exit('no answer from the game (paused, in a menu, or MoodyShot is missing)')


def session(game):
    """Changes with every start of the game: kcd.log is written anew then."""
    with open(os.path.join(game, 'kcd.log'), encoding='utf-8', errors='replace') as f:
        return f.read(600)


def ready(game, s):
    """Start values of this game session."""
    now = session(game)
    if s.get('base') is None or s.get('session') != now:
        s.update(base=send(game, {}), session=now, step=0, last=1)
        save(s)
    return s


def apply(game, s, i, text=True):
    name, extra = TOURS[s['tour']][i]
    want = {**s['base'], **extra}
    got = send(game, want, name if text else None)
    missed = ['%s wanted %g, is %s' % (k, v, got.get(k)) for k, v in want.items()
              if k not in got or abs(got[k] - v) > 1e-3 * max(1, abs(v))]
    s['step'] = i
    if i:
        s['last'] = i
    save(s)
    print('%-36s %s' % (name, 'NOT TAKEN: ' + '; '.join(missed) if missed else 'ok'), flush=True)
    return missed


def auto(game, s, hold):
    import obs_ws
    steps = TOURS[s['tour']]
    obs = obs_ws.OBS(password=os.environ.get('OBS_WS_PASSWORD') or obs_ws.config_password())
    if obs.req('GetRecordStatus').get('outputActive'):
        sys.exit('OBS is already recording: stop it first')
    out = os.path.join(ROOT, 'notes', 'tour', time.strftime('%Y-%m-%d_%H%M%S') + '_' + s['tour'])
    os.makedirs(out)
    obs.req('StartRecord')
    marks, rec = [], None
    try:
        for i, (name, _) in enumerate(steps):
            missed = apply(game, s, i)
            time.sleep(hold)
            marks.append({'name': name, 'at': time.time() - 0.3, 'missed': missed})
    finally:
        stopped = time.time()
        rec = obs.req('StopRecord').get('outputPath')
        apply(game, s, 0, text=False)
        for m in marks:
            m['before_end'] = stopped - m.pop('at')
        with open(os.path.join(out, 'marks.json'), 'w', encoding='utf-8') as f:
            json.dump({'tour': s['tour'], 'base': s['base'], 'recording': rec, 'marks': marks}, f, indent=1)
    if not obs_ws.wait_closed(rec):
        sys.exit('recording still busy, kept: ' + rec)
    evaluate(out)


def evaluate(out, width=640, columns=4):
    """Numbers and a brightened sheet from marks.json + recording. The recording stays."""
    import numpy as np
    import hdr_view
    import snap
    with open(os.path.join(out, 'marks.json'), encoding='utf-8') as f:
        data = json.load(f)
    length = snap.video_seconds(data['recording'])
    rows, tiles, ref = [], [], None
    for m in data['marks']:
        rgb, _, _ = hdr_view.read_video_frame(data['recording'], max(0.0, length - m['before_end']))
        lin = np.maximum(hdr_view.pq_to_nits(rgb) @ hdr_view.BT2020_TO_709.T, 0)
        y = hdr_view.luminance(lin)
        ref = y if ref is None else ref
        dark = ref < 0.05
        lit = ref > np.percentile(ref, 90)
        white = max(1.0, 1.5 * float(np.median(ref)))      # one exposure for the whole sheet
        rows.append('%-36s %6.1f %6.1f %8.3f %8.3f %7.2f %7.2f%s' % (
            m['name'], (y < .02).mean() * 100, (y < .05).mean() * 100, np.percentile(y, 25), np.median(y),
            np.median(y[dark]) / max(float(np.median(ref[dark])), 1e-4) if dark.any() else 0,
            np.median(y[lit]) / float(np.median(ref[lit])), '  NOT TAKEN' if m['missed'] else ''))
        step = max(1, lin.shape[1] // width)
        small = lin[:lin.shape[0] // step * step, :lin.shape[1] // step * step]
        small = small.reshape(small.shape[0] // step, step, small.shape[1] // step, step, 3).mean((1, 3))
        x = small / white
        tiles.append(hdr_view.srgb_encode(np.clip(x / (1 + .3 * x) * 1.3, 0, 1)))
    head = '%-36s %6s %6s %8s %8s %7s %7s' % ('step (nits)', '<0.02%', '<0.05%', 'p25', 'median', 'dark x', 'bright x')
    text = '\n'.join([head] + rows + ['dark x / bright x: median change of the pixels below 0.05 nits / of the brightest 10 % at step 0'])
    with open(os.path.join(out, 'numbers.txt'), 'w', encoding='utf-8') as f:
        f.write(text + '\n')
    print(text)
    while len(tiles) % columns:
        tiles.append(np.zeros_like(tiles[0]))
    sheet = np.concatenate([np.concatenate(tiles[i:i + columns], 1) for i in range(0, len(tiles), columns)], 0)
    sheet = (np.clip(sheet, 0, 1) * 255 + .5).astype(np.uint8)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s',
                    '%dx%d' % (sheet.shape[1], sheet.shape[0]), '-i', '-', os.path.join(out, 'sheet.png')],
                   input=sheet.tobytes(), check=True)
    print('wrote ' + out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('verb', choices=['read', 'use', 'next', 'prev', 'ab', 'go', 'end', 'auto', 'eval'])
    ap.add_argument('arg', nargs='?')
    ap.add_argument('--hold', type=float, default=8.0)
    ap.add_argument('--game', default=os.environ.get('KCD2_GAME'))
    a = ap.parse_args()
    if a.verb == 'eval':
        return evaluate(a.arg)
    if not a.game:
        sys.exit('--game or KCD2_GAME required')
    if a.verb == 'read':
        return print(json.dumps(send(a.game, {}), indent=1))
    s = load()
    if a.verb == 'use':
        if a.arg not in TOURS:
            sys.exit('tours: ' + ', '.join(TOURS))
        s.update(tour=a.arg, step=0, last=1)
        save(s)
        return print('tour: ' + a.arg)
    s = ready(a.game, s)
    n = len(TOURS[s['tour']])
    if a.verb == 'auto':
        return auto(a.game, s, a.hold)
    i = {'next': (s['step'] + 1) % n, 'prev': (s['step'] - 1) % n, 'ab': 0 if s['step'] else s['last'], 'end': 0}.get(a.verb)
    apply(a.game, s, int(a.arg) % n if a.verb == 'go' else i)


if __name__ == '__main__':
    main()
