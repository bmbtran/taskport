import tempfile
import stat
import unittest
from pathlib import Path
from unittest.mock import patch

from taskport.sandbox import TaskSandbox, materialize


class TaskSandboxTests(unittest.TestCase):
    def test_materialize_only_endpoint_placeholder(self):
        self.assertEqual(materialize("x='__CUA_GYM_GMAIL_URL__'\ny=2", 'http://localhost:5173'),
                         "x='http://localhost:5173'\ny=2")
        with self.assertRaises(ValueError):
            materialize('x=1', 'http://localhost:5173')

    @patch('taskport.sandbox.subprocess.run')
    def test_original_scripts_share_private_sid_and_container_is_removed(self, run):
        def execute(command, **kwargs):
            output = 'session-123' if command[-1] == '/tmp/task_web_sid' else 'REWARD: 1.0\n'
            return type('Result', (), {'stdout': output, 'stderr': '', 'returncode': 0})()
        run.side_effect = execute
        with tempfile.TemporaryDirectory() as temp:
            task = Path(temp) / 'upstream'
            task.mkdir()
            for name in ('initial_setup.py', 'reward.py'):
                (task / name).write_text("BASE='__CUA_GYM_GMAIL_URL__'\n")
            with TaskSandbox(task, 'http://127.0.0.1:5173', Path(temp) / 'evidence') as sandbox:
                self.assertEqual(stat.S_IMODE(Path(sandbox.work.name).stat().st_mode), 0o755)
                self.assertEqual(sandbox.setup(), 'session-123')
                self.assertEqual(sandbox.reward()['score'], 1.0)
            commands = [c.args[0] for c in run.call_args_list]
            mounted = commands[0][commands[0].index('--mount') + 1]
            self.assertIn('readonly', mounted)
            # The container process needs traversal permission on the mount.
            self.assertEqual([c[:2] for c in commands],
                             [['docker', 'run'], ['docker', 'exec'], ['docker', 'exec'], ['docker', 'exec'], ['docker', 'rm']])
            self.assertEqual(commands[2][-2:], ['cat', '/tmp/task_web_sid'])
            self.assertIn('--read-only', commands[0])
            self.assertIn('--cap-drop', commands[0])
            self.assertIn('--network', commands[0])
            self.assertEqual(commands[-1][-1], commands[0][commands[0].index('--name') + 1])


if __name__ == '__main__':
    unittest.main()
