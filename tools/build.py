"""Build MoodyLight from your own KCD2 installation: the engine pak (patches -> ShaderCacheGen), the Lua mod and the release zip.

  python -I tools/build.py --game "<KCD2 folder>" --modtools "<KCD2 Mod Tools folder>" [--from-work] [--set ML_X=v ...] [--install]
  python -I tools/build.py --zip-only      the zip again from the pak that is there (changed texts or Lua, no compile)

Output: dist/package/Engine/MoodyLight.pak, dist/moodylight/ (the Lua mod) and dist/MoodyLight-<version>.zip with both, extracted into the game
folder: Engine/MoodyLight.pak and Mods/moodylight/ (manifest, pak, README.txt, CHANGELOG.md). '-unreleased' while CHANGELOG.md starts with
"## Unreleased"; a build with --set or --from-work writes no zip.

Two shaders in one pak:
  Total_Illumination.cfx  light that leaks through thin walls into rooms. The change is in its include CommonSVO.cfi, which is written into the
                          shader in place of the #include, so no other shader sees it. Off until the Lua mod turns it on (cvar dial "leak").
  HDRPostProcess.cfx      the metering: a picture full of sky is turned down less. Always on, the pass can be given no switch.
The game compiles the GPU code itself into its user cache. Pipeline: tools/_moodykit/shader.py (generated from the MoodySuite toolkit).
--set changes a tuning value for this build only, --install copies the pak into the game (closed) and drops the old binaries from the user cache;
the line in pak.cfg: moody pak enable light.
"""
import argparse
import os
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _moodykit import luamod, shader  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX, BIN = 'Shaders/HWScripts/CryFX/', 'Shaders/Cache/D3D12/'


def part(cfx, name):
    return shader.ShaderMod(ROOT, 'MoodyLight', 'ML', cfx=FX + cfx, cfxb=BIN + name.lower() + '.cfxb', patch='src/shader/%s.patch.json' % name,
                            shader_list='src/shader/%s.list.txt' % name, user_cache=name.lower() + '@*')


GRID, INCLUDE, METER = part('Total_Illumination.cfx', 'Total_Illumination'), part('CommonSVO.cfi', 'CommonSVO'), part('HDRPostProcess.cfx', 'HDRPostProcess')


def with_include(cfx, include):
    line = b'#include "CommonSVO.cfi"'
    if cfx.count(line) != 1:
        sys.exit('Total_Illumination.cfx of your game does not include CommonSVO.cfi once (game patch?)')
    return cfx.replace(line, include)


def sources(game, from_work=False, sets=()):
    """-> [(shader, vanilla bytes, our bytes)]"""
    inc, met = INCLUDE.modded_cfx(game, from_work), METER.modded_cfx(game, from_work)
    values, unknown = dict(s.split('=', 1) for s in sets), None
    for i, raw in enumerate((inc, met)):
        text, missing = GRID.set_values(raw.decode('utf-8').replace('\r\n', '\n'), values)
        unknown = set(missing) if unknown is None else unknown & set(missing)
        raw = text.replace('\n', '\r\n').encode('utf-8')
        inc, met = (raw, met) if i == 0 else (inc, raw)
    if unknown:
        sys.exit('unknown tuning values: %s' % ', '.join(sorted(unknown)))
    van = GRID.vanilla_cfx(game)
    return [(GRID, van, with_include(van, inc)), (METER, METER.vanilla_cfx(game), met)]


def build(game, modtools, from_work=False, sets=()):
    print('MoodyLight %s, shaders from %s' % (GRID.version, 'work/' if from_work else 'the patches'))
    files = []
    for mod, vanilla, ours in sources(game, from_work, sets):
        print('- compiling %s' % mod.cfx.split('/')[-1])
        files += [(mod.cfx, ours), (mod.cfxb, mod.compile_cfxb(modtools, ours, vanilla))]
    shutil.rmtree(GRID.pkg, ignore_errors=True)
    os.makedirs(os.path.join(GRID.pkg, 'Engine'))
    pak = os.path.join(GRID.pkg, 'Engine', GRID.pak_name)
    with zipfile.ZipFile(pak, 'w', zipfile.ZIP_STORED) as z:
        for name, data in files:
            z.writestr(name, data)
    print('- wrote %s' % pak)
    return pak


def release_zip():
    """Both halves in one zip. The docs go into the mod folder, so nothing lands in the game root."""
    src, dist, pak = (os.path.join(ROOT, *p) for p in (('src', 'lua'), ('dist', 'moodylight'), ('dist', 'package', 'Engine', GRID.pak_name)))
    version = luamod.read_version(ROOT)
    luamod.check_release(ROOT, src, version)
    luamod.build(src, 'moodylight', dist)
    path = luamod.release_zip(ROOT, 'MoodyLight', 'moodylight', dist, version)
    with zipfile.ZipFile(path, 'a', zipfile.ZIP_DEFLATED) as z:
        z.write(pak, 'Engine/' + GRID.pak_name)
    print('- wrote %s' % path)
    return path


def install(pak, game):
    if shader.game_running():
        sys.exit('close the game first')
    shutil.copyfile(pak, os.path.join(game, 'Engine', GRID.pak_name))
    print('- installed Engine/%s, %d old binaries dropped from the user cache' % (GRID.pak_name, GRID.clear_user_cache() + METER.clear_user_cache()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    GRID._folders(ap)
    ap.add_argument('--from-work', action='store_true', help='build work/CommonSVO.cfi and work/HDRPostProcess.cfx instead of the patches')
    ap.add_argument('--set', action='append', default=[], metavar='NAME=VALUE')
    ap.add_argument('--install', action='store_true')
    ap.add_argument('--zip-only', action='store_true')
    a = ap.parse_args()
    if a.zip_only:
        return release_zip()
    pak = build(*GRID.paths(a), a.from_work, a.set)
    if not a.from_work and not a.set:
        release_zip()
    if a.install:
        install(pak, a.game)


if __name__ == '__main__':
    main()
