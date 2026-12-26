"""work/CommonSVO.cfi and work/HDRPostProcess.cfx -> src/shader/*.patch.json (own lines only, vanilla pinned by SHA-256). Needs --game or KCD2_GAME."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

if __name__ == '__main__':
    for part in (build.INCLUDE, build.METER):
        part.main_make_patch(__doc__)
