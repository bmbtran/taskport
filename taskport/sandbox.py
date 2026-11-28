"""Disposable execution of unmodified upstream task logic with a materialized URL."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path

IMAGE = 'taskport-task:playwright-1.62.0'


def materialize(source, base_url):
    placeholder = '__CUA_GYM_GMAIL_URL__'
    if placeholder not in source:
        raise ValueError('unsupported upstream task URL placeholder')
    return source.replace(placeholder, base_url)


class TaskSandbox:
    def __init__(self, task_dir, base_url, evidence_dir):
        self.task_dir = Path(task_dir)
        self.base_url = base_url
        self.evidence_dir = Path(evidence_dir)
        self.name = 'taskport-' + uuid.uuid4().hex
        self.work = None

    def __enter__(self):
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        self.work = tempfile.TemporaryDirectory(prefix='taskport-task-')
        try:
            folder = Path(self.work.name)
            folder.chmod(0o755)
            for name in ('initial_setup.py', 'reward.py'):
                (folder / name).write_text(materialize((self.task_dir / name).read_text(), self.base_url))
            self._run(['docker', 'run', '-d', '--name', self.name,
                       '--network', 'host', '--read-only', '--tmpfs', '/tmp:rw,noexec,nosuid,size=64m',
                       '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges',
                       '--pids-limit', '128', '--memory', '1g', '--cpus', '1',
                       '--mount', f'type=bind,src={folder},dst=/work,readonly',
                       IMAGE, 'sleep', 'infinity'], 'container_start', 90)
        except BaseException:
            self.work.cleanup()
            raise
        return self

    def _run(self, args, phase, timeout=45):
        result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        (self.evidence_dir / f'{phase}.json').write_text(json.dumps({
            'command': args[:2], 'exit_code': result.returncode,
            'stdout': result.stdout, 'stderr': result.stderr}, indent=2))
        if result.returncode:
            raise RuntimeError(f'{phase} failed: {result.stderr[-500:]}')
        return result

    def setup(self):
        self._run(['docker', 'exec', self.name, 'python', '/work/initial_setup.py'], 'setup', 60)
        sid_path = self.evidence_dir / 'sid'
        self._run(['docker', 'cp', f'{self.name}:/tmp/task_web_sid', str(sid_path)], 'session_copy')
        sid = sid_path.read_text().strip()
        if not re.fullmatch(r'[a-zA-Z0-9-]{8,128}', sid):
            raise ValueError('upstream setup produced invalid session ID')
        return sid

    def reward(self):
        result = self._run(['docker', 'exec', self.name, 'python', '/work/reward.py'], 'reward')
        scores = re.findall(r'REWARD:\s*([0-9]+(?:\.[0-9]+)?)', result.stdout)
        if not scores:
            raise RuntimeError('original reward did not emit REWARD')
        return {'score': float(scores[-1]), 'stdout': result.stdout, 'exit_code': result.returncode}

    def __exit__(self, exc_type, exc, tb):
        try:
            self._run(['docker', 'rm', '-f', self.name], 'container_remove')
        finally:
            self.work.cleanup()
