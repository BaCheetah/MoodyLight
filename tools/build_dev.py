"""Dev build: tuning values in MoodyLightTuning.cfi, modes switchable in game (ML_LIVE 1). Never released.

  python -I tools/build_dev.py [--from-work] [--reset] [--set ML_X=v ...] [--no-install]
  python -I tools/build_dev.py --adopt <MoodyLightTuning.cfi>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402

if __name__ == '__main__':
    build.MOD.main_dev(__doc__)
