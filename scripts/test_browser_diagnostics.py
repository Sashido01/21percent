import contextlib
import io
import json
import subprocess
import sys
import unittest
from browser_diagnostics import browser_process


class BrowserDiagnosticsTest(unittest.TestCase):
    def test_bounded_summary(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            with browser_process([sys.executable, '-c',
                                  "import sys; sys.stderr.write('ERROR GPU private-token\\n'*20000)"], 'test') as proc:
                self.assertEqual(proc.wait(timeout=10), 0)
        data = json.loads(output.getvalue())
        self.assertEqual(data['stderr_chunks'], 20000)
        self.assertEqual(data['stderr_categories']['gpu'], 20000)
        self.assertEqual(data['stderr_categories']['error'], 20000)
        self.assertTrue(data['stderr_complete'])
        self.assertNotIn('private-token', output.getvalue())
        self.assertLess(len(output.getvalue()), 1000)

    def test_failure_cleanup(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            with self.assertRaisesRegex(RuntimeError, 'test failure'):
                with browser_process([sys.executable, '-c', 'import time; time.sleep(60)'], 'test') as proc:
                    raise RuntimeError('test failure')
        self.assertIsNotNone(proc.poll())
        data = json.loads(output.getvalue())
        self.assertEqual(data['failure_type'], 'RuntimeError')
        self.assertTrue(data['stderr_complete'])

    def test_launch_failure(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            with self.assertRaises(FileNotFoundError):
                with browser_process(['./nonexistent-browser-21percent'], 'test'):
                    self.fail('unexpected launch')
        data = json.loads(output.getvalue())
        self.assertEqual(data['failure_type'], 'FileNotFoundError')
        self.assertIsNone(data['returncode'])
        self.assertFalse(data['stderr_complete'])


if __name__ == '__main__':
    unittest.main()
