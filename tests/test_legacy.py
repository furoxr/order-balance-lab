"""Default checks lock reference files. FULL_REGRESSION=1 executes every snapshot."""
import hashlib
import os
import tempfile
import unittest
from pathlib import Path

from regress import GOLD, EXTRA, ROOT, compare, regression


class Legacy(unittest.TestCase):
    def test_manifest(self):
        names = {p.parent.name for p in (ROOT/'models').glob('*/run.sh')}
        self.assertEqual(names, set(GOLD))
        self.assertEqual(len(names), 12)

    def test_numeric_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'results.csv'
            p.write_text('a,b\n1,2\n')
            q = Path(tmp)/'changed.csv'
            for changed in ('a,b\n1,3\n', 'a,b\n', 'a,b\n1,2,3\n', 'x,b\n1,2\n'):
                q.write_text(changed)
                with self.assertRaises(ValueError):
                    compare(p, q)


def case(name):
    def test(self):
        checks = (ROOT/'tests/golden/SHA256SUMS').read_text().splitlines()
        count = 0
        for p in (GOLD[name], *EXTRA.get(name, [])):
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            self.assertIn(f'{digest}  {p.relative_to(ROOT).as_posix()}', checks)
            count += compare(p, p)
        self.assertGreater(count, 0)
        if os.environ.get('FULL_REGRESSION') == '1':
            self.assertEqual(regression(name), count)
    return test


for model in GOLD:
    setattr(Legacy, 'test_reference_'+model, case(model))
