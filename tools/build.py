"""Build MoodyLight from your own KCD2 installation (patch -> ShaderCacheGen -> engine pak).

  python -I tools/build.py --game "<KCD2 folder>" --modtools "<KCD2 Mod Tools folder>" [--from-work]

Patches one shader, DeferredShading.cfx, and in it only the SSDO pass (ambient occlusion). The game compiles the GPU code itself into its user cache.
The pipeline is tools/_moodykit/shader.py (generated from the MoodySuite toolkit).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _moodykit import shader  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = shader.ShaderMod(ROOT, 'MoodyLight', 'ML',
                       cfx='Shaders/HWScripts/CryFX/DeferredShading.cfx',
                       cfxb='Shaders/Cache/D3D12/deferredshading.cfxb',
                       patch='src/shader/DeferredShading.patch.json',
                       user_cache='deferredshading@*')

if __name__ == '__main__':
    MOD.main_build(__doc__)
