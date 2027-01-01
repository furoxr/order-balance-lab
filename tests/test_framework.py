import ast
import csv
import math
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / 'models'


class Framework(unittest.TestCase):
    def test_entrypoints(self):
        for model in MODELS.iterdir():
            if not model.is_dir():
                continue
            self.assertTrue((model / 'run.sh').is_file())
            for p in model.iterdir():
                if p.suffix == '.py':
                    ast.parse(p.read_text(), filename=str(p))
                elif p.suffix in ('.sh', '.cjs'):
                    cmd = ['sh', '-n'] if p.suffix == '.sh' else ['node', '--check']
                    subprocess.run([*cmd, str(p)], check=True)
                elif p.suffix == '.cpp':
                    subprocess.run(['c++', '-std=c++17', '-fsyntax-only', str(p)], check=True)

    def test_resource_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / 'sim'
            src = MODELS / 'resources'
            subprocess.run(['c++', '-std=c++17', '-O2', 'sim.cpp', '-o', str(binary)], cwd=src, check=True)
            with (src / 'groups.csv').open() as f:
                groups = list(csv.DictReader(f))
            self.assertEqual(len(groups), 40)
            self.assertAlmostEqual(sum(float(x['weight']) for x in groups), 1)
            for mode in range(6):
                def execute():
                    return subprocess.run([str(binary), '0', str(mode), '20'], cwd=src,
                                          check=True, capture_output=True)
                run = execute()
                self.assertEqual(run.stdout, execute().stdout)
                paths = list(csv.reader(run.stdout.decode().splitlines()))
                years = list(csv.reader(run.stderr.decode().splitlines()))
                self.assertEqual(len(paths), 20)
                self.assertEqual(len(years), 100)
                ore = 47.0
                for row in years:
                    vals = list(map(float, row))
                    self.assertTrue(all(math.isfinite(v) for v in vals))
                    self.assertTrue(all(0 <= v <= 1 for v in vals[3:11]))
                    self.assertLessEqual(vals[11], ore)
                    self.assertGreaterEqual(vals[11], 0)
                    ore = vals[11]
                    self.assertAlmostEqual(vals[8], 0.0)


if __name__ == '__main__':
    unittest.main()
