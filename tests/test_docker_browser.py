"""End-to-end upstream setup, visible browser actions, upstream reward in Docker."""
import os
import subprocess
import tempfile
import time
import unittest
from dataclasses import replace
from pathlib import Path
from urllib.request import urlopen
import json
from playwright.sync_api import sync_playwright

from taskport.benchmark import extract_initial_state, read_state
from taskport.browser import browser_trial
from taskport.experiment import make_manifest, TASK_LABELS
from taskport.sandbox import TaskSandbox
from taskport.diagnosis import diagnose_archive_contract

ROOT = Path(__file__).resolve().parents[1] / '.cache'
PROJECT = '2c49ae92-7006-5de3-a938-b3c2af582948'


@unittest.skipUnless(os.environ.get('TASKPORT_DOCKER') == '1', 'requires Docker and Playwright CI')
class OriginalTaskContainerTests(unittest.TestCase):
    def test_heldout_archive_mismatch_is_diagnosed_before_repair(self):
        task_id = 'c43f35b6-facb-5bfb-842e-1a9eaebf17c2'
        task = ROOT / 'external/tasks' / task_id
        app = ROOT / 'upstream-hub/websites/gmail_mock'
        server = subprocess.Popen(['node','node_modules/vite/bin/vite.js','--host','0.0.0.0',
                                   '--port','5182','--strictPort'],cwd=app,
                                  stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        evidence = Path('experiments/docker_ci/heldout')
        evidence.mkdir(parents=True,exist_ok=True)
        base = 'http://127.0.0.1:5182'
        try:
            for _ in range(80):
                try:urlopen(base,timeout=.3).close();break
                except Exception:time.sleep(.1)
            else:self.fail('held-out runtime did not start')
            with TaskSandbox(task,base,evidence/'sandbox') as sandbox:
                sid=sandbox.setup()
                before=read_state(base,sid)['current_state']['emails']
                trace=[]
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True)
                    try:
                        page=browser.new_page(viewport={'width':1440,'height':900})
                        page.context.tracing.start(screenshots=True,snapshots=True,sources=True)
                        page.goto(f'{base}/?sid={sid}')
                        page.get_by_role('button',name='Social').click()
                        subjects=[row.locator('span.text-gray-900').first.inner_text()
                                  for row in page.locator('div.group').all()]
                        self.assertEqual(len(subjects),2)
                        for subject in subjects:
                            row=page.get_by_text(subject,exact=True).locator('xpath=ancestor::div[contains(concat(" ", normalize-space(@class), " "), " group ")][1]')
                            row.hover()
                            row.get_by_role('button',name='Archive').click()
                            trace.append({'action':'archive','subject':subject,'ok':True})
                        # The upstream UI persists to /post after a 300 ms debounce.
                        # Verify server state rather than assuming a click has been saved.
                        for _ in range(40):
                            observed=read_state(base,sid)['current_state']['emails']
                            if all(e['folder']!='inbox' for e in observed if e['subject'] in subjects):break
                            time.sleep(.1)
                        else:self.fail('visible archive actions never reached server state')
                        page.screenshot(path=str(evidence/'heldout-final.png'))
                    finally:
                        page.context.tracing.stop(path=str(evidence/'heldout-trace.zip'))
                        browser.close()
                reward=sandbox.reward()
                after=read_state(base,sid)['current_state']['emails']
                diagnosis=diagnose_archive_contract((task/'reward.py').read_text(),before,after,trace)
                result={'task_id':task_id,'trace':trace,'reward':reward['score'],
                        'reward_stdout':reward['stdout'],'diagnosis':diagnosis}
                (evidence/'diagnosis.json').write_text(json.dumps(result,indent=2))
                self.assertLess(reward['score'],1.0)
                self.assertIn('FAIL: Component 5',reward['stdout'])
                self.assertEqual(diagnosis['classification'],'app_reward_contract_mismatch')
                self.assertEqual(len(diagnosis['evidence']),2)
        finally:
            server.terminate();server.wait(timeout=5)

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
