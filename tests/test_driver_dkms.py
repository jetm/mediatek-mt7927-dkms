import os
from pathlib import Path
import subprocess
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'test-driver.sh'
KERNEL = '7.0.0-38-generic'


def check_status(status):
    env = dict(os.environ, DKMS_TEST_STATUS=status, DKMS_TEST_KERNEL=KERNEL)
    script = '''
source "$1"
dkms() { printf '%s\\n' "$DKMS_TEST_STATUS"; }
uname() { printf '%s\\n' "$DKMS_TEST_KERNEL"; }
check_dkms
'''
    result = subprocess.run(['bash', '-c', script, 'test', str(SCRIPT)],
                            env=env, capture_output=True, text=True, check=True)
    return result.stdout.strip()


class DkmsVersionReport(unittest.TestCase):
    def test_sourcing_does_not_run_hardware_checks(self):
        result = subprocess.run(['bash', '-c', 'source "$1"', 'test', str(SCRIPT)],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout, '')
        self.assertEqual(result.stderr, '')

    def test_version_comes_from_current_kernel_installed_row(self):
        old = 'mediatek-mt7927/2.11, 6.17.0-29-generic, x86_64: installed'
        built = f'mediatek-mt7927/2.18, {KERNEL}, x86_64: built'
        installed = f'mediatek-mt7927/2.16, {KERNEL}, x86_64: installed (Original modules exist)'
        for rows in [(old, built, installed), (built, installed, old), (installed, old, built)]:
            with self.subTest(rows=rows):
                self.assertEqual(check_status('\n'.join(rows)), 'OK (v2.16, installed)')

    def test_legacy_comma_separated_format(self):
        rows = ['mediatek-mt7927, 2.11, 6.17.0-29-generic, x86_64: installed',
                f'mediatek-mt7927, 2.16, {KERNEL}, x86_64: installed']
        self.assertEqual(check_status('\n'.join(rows)), 'OK (v2.16, installed)')

    def test_similar_kernel_name_does_not_match(self):
        for other in ['17.0.0-38-generic', '7x0x0-38-generic', '7.0.0-38-generic-extra']:
            with self.subTest(other=other):
                status = f'mediatek-mt7927/2.16, {other}, x86_64: installed'
                self.assertEqual(check_status(status), f'FAIL (installed for different kernel (not {KERNEL}))')

    def test_built_current_kernel_is_not_installed(self):
        rows = ['mediatek-mt7927/2.11, 6.17.0-29-generic, x86_64: installed',
                f'mediatek-mt7927/2.16, {KERNEL}, x86_64: built']
        self.assertEqual(check_status('\n'.join(rows)), f'FAIL (installed for different kernel (not {KERNEL}))')

    def test_empty_tree_still_fails(self):
        self.assertEqual(check_status(''), 'FAIL (not in DKMS tree)')

    def test_single_installed_version(self):
        status = f'mediatek-mt7927/2.16, {KERNEL}, x86_64: installed'
        self.assertEqual(check_status(status), 'OK (v2.16, installed)')


if __name__ == '__main__':
    unittest.main()
