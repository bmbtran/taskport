import tempfile
import unittest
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

    def test_trace_is_retained_after_success(self):
        with tempfile.TemporaryDirectory() as temp:
            tracing=FakeTracing();destination=Path(temp)/'success-trace.zip'
            with retained_trace(tracing,destination):pass
            self.assertEqual(destination.read_bytes(),b'trace')


if __name__ == '__main__':unittest.main()
