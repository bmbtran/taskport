import tempfile
import os
import unittest
import zipfile
from pathlib import Path

from taskport.trace import retained_trace


class FakeTracing:
    def __init__(self): self.started=False;self.destination=None
    def start(self,**kwargs): self.started=True
    def stop(self,path): self.destination=path;Path(path).write_bytes(b'trace')


class TraceTests(unittest.TestCase):
    def test_trace_is_retained_after_browser_exception(self):
        with tempfile.TemporaryDirectory() as temp:
            tracing=FakeTracing();destination=Path(temp)/'failure-trace.zip'
            with self.assertRaisesRegex(ValueError,'locator'):
                with retained_trace(tracing,destination):
                    raise ValueError('locator failed')
            self.assertEqual(destination.read_bytes(),b'trace')
            self.assertTrue(tracing.started)

    @unittest.skipUnless(os.environ.get('TASKPORT_BROWSER')=='1','requires Chromium')
    def test_real_browser_failure_retains_trace_artifact(self):
        from playwright.sync_api import sync_playwright
        destination=Path('experiments/browser_ci/failure_probe/trace.zip')
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            try:
                context=browser.new_context()
                with self.assertRaisesRegex(RuntimeError,'deliberate probe failure'):
                    with retained_trace(context.tracing,destination):
                        page=context.new_page()
                        page.goto('data:text/html,<button>Trace probe</button>')
                        raise RuntimeError('deliberate probe failure')
            finally:browser.close()
        self.assertTrue(destination.is_file())
        with zipfile.ZipFile(destination) as archive:
            self.assertTrue(any(name.endswith('.trace') for name in archive.namelist()))

    def test_trace_is_retained_after_success(self):
        with tempfile.TemporaryDirectory() as temp:
            tracing=FakeTracing();destination=Path(temp)/'success-trace.zip'
            with retained_trace(tracing,destination):pass
            self.assertEqual(destination.read_bytes(),b'trace')


if __name__ == '__main__':unittest.main()
