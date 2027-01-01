"""Run one model from a disposable copy of its source and input snapshots."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / 'models'


def run(name, quick=False):
    if quick and name != 'resources':
        raise ValueError('--quick is only supported by resources')
    src = MODELS / name
    dst = ROOT / 'runs' / name
    # Avoid mixing earlier output files with inputs to a new run.
    dst.parent.mkdir(exist_ok=True)
    if dst.exists():
        dst = Path(tempfile.mkdtemp(prefix=name+'-', dir=dst.parent))
    shutil.copytree(src, dst, dirs_exist_ok=True)
    print('Run directory:', dst, flush=True)
    cmd = ['sh', 'batch.sh', '20', '0'] if quick else ['sh', 'run.sh']
    with tempfile.TemporaryDirectory(dir=dst) as tmp:
        env = dict(os.environ, TMPDIR=tmp, PYTHONDONTWRITEBYTECODE='1')
        subprocess.run(cmd, cwd=dst, env=env, check=True)
    print('Output:', dst / ('years.csv' if quick else 'index.html') if name != 'paths' else dst / 'windows.csv')
    return dst


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', choices=sorted(p.name for p in MODELS.iterdir() if (p/'run.sh').is_file()))
    parser.add_argument('--quick', action='store_true', help='20 paired resource paths, no report')
    args = parser.parse_args()
    run(args.model, args.quick)
