import unittest
from pathlib import Path


ROOT=Path(__file__).resolve().parents[1]


class ReproducibilityTests(unittest.TestCase):
    def test_browser_image_and_python_client_are_pinned(self):
        docker=(ROOT/'docker/task/Dockerfile').read_text()
        workflow=(ROOT/'.github/workflows/ci.yml').read_text()
        self.assertIn('v1.62.0-noble@sha256:',docker)
        self.assertIn('playwright==1.62.0',docker)
        self.assertIn('playwright==1.62.0',workflow)
        self.assertIn('experiments/browser_ci',workflow)
        self.assertIn('experiments/docker_ci',workflow)


if __name__=='__main__':unittest.main()
