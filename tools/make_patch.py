"""work/DeferredShading.cfx -> src/shader/DeferredShading.patch.json (own lines only, vanilla pinned by SHA-256)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

if __name__ == '__main__':
    build.MOD.main_make_patch(__doc__)
