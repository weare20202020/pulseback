import runtime_path
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

scripts = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(scripts))
import wake


class TestCreator(unittest.TestCase):
    def test_creator_is_fixed_at_start(self):
        owner = str(uuid4())
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, CODEX_THREAD_ID=owner, CODEX_HOME=tmp):
            path = Path(tmp)/"sessions/2026/12/17"/f"rollout-test-{owner}.jsonl"
            path.parent.mkdir(parents=True)
            path.touch()
            bound = wake.creator()
            session = wake.session_file(bound)
            os.environ["CODEX_THREAD_ID"] = str(uuid4())
            rule = dict(id="test", event="process", task="test", thread_id=str(uuid4()))
            with patch.object(wake, "home", Path(tmp), create=True), patch.object(subprocess, "Popen") as popen:
                wake.launch(rule, bound, session)
                argv = popen.call_args.args[0]
                self.assertEqual(argv[-3:], ["resume", owner, "-"])
                self.assertNotIn("--ephemeral", argv)
                path.unlink()
                with self.assertRaises(RuntimeError):
                    wake.launch(rule, bound, session)
                popen.assert_called_once()

    def test_no_implicit_target(self):
        with patch.dict(os.environ, CODEX_THREAD_ID=""):
            with self.assertRaises(RuntimeError):
                wake.creator()

    def test_stop_is_scoped_to_creator(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = str(uuid4()), str(uuid4())
            for owner, cmd in [(a, "status"), (b, "stop")]:
                subprocess.run([sys.executable, str(scripts/"wake.py"), cmd],
                               env=dict(os.environ, LOCALAPPDATA=tmp, CODEX_THREAD_ID=owner, PYTHONPATH=str(wake.root/"lib")),
                               check=True)
            threads = Path(tmp)/"DesktopWake/threads"
            self.assertTrue((threads/a).is_dir())
            self.assertFalse((threads/a/"stop").exists())
            self.assertTrue((threads/b/"stop").exists())


if __name__ == "__main__":
    unittest.main()



