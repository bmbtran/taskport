"""End-to-end upstream setup, visible browser actions, upstream reward in Docker."""
import os
import subprocess
import tempfile
import time
import unittest
from dataclasses import replace
from pathlib import Path
from urllib.request import urlopen

from taskport.benchmark import extract_initial_state, read_state
from taskport.browser import browser_trial
from taskport.experiment import make_manifest, TASK_LABELS
from taskport.sandbox import TaskSandbox

ROOT = Path(__file__).resolve().parents[1] / '.cache'
PROJECT = '2c49ae92-7006-5de3-a938-b3c2af582948'


@unittest.skipUnless(os.environ.get('TASKPORT_DOCKER') == '1', 'requires Docker and Playwright CI')
class OriginalTaskContainerTests(unittest.TestCase):
    def test_original_setup_browser_and_original_reward(self):
        app = ROOT / 'upstream-hub/websites/gmail_mock'
        server = subprocess.Popen(['node', 'node_modules/vite/bin/vite.js', '--host', '0.0.0.0',
                                   '--port', '5181', '--strictPort'], cwd=app,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            base = 'http://127.0.0.1:5181'
            for _ in range(80):
                try:
                    urlopen(base, timeout=.3).close()
                    break
                except Exception:
                    time.sleep(.1)
            else:
                self.fail('Gmail runtime did not start')
            evidence_root = Path('experiments/docker_ci')
            evidence_root.mkdir(parents=True, exist_ok=True)
            for task_id in TASK_LABELS:
                with self.subTest(task_id=task_id), tempfile.TemporaryDirectory() as temp:
                    task = ROOT / 'external/tasks' / task_id
                    initial = extract_initial_state((task / 'initial_setup.py').read_text())
                    with TaskSandbox(task, base, evidence_root / task_id) as sandbox:
                        sid = sandbox.setup()
                        self.assertEqual(read_state(base, sid)['initial_state'], initial)
                        manifest = replace(make_manifest(task_id, initial), permitted_interface='browser')
                        outcome = browser_trial(manifest, base, sid, task / 'reward.py',
                                                Path(temp) / 'browser', verifier=sandbox.reward)
                        self.assertEqual(outcome['reward'], .1 if task_id == PROJECT else 1.0)
        finally:
            server.terminate()
            server.wait(timeout=5)
