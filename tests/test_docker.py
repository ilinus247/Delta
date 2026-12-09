"""Opt-in defensive probes for the real sandbox. Run with DELTA_DOCKER_TESTS=1."""
import io
import os
from pathlib import Path
import shlex
import tarfile
import tempfile
import unittest

from delta.sandbox import ContainerStrategy, Limits, ResearchBox, preflight
from delta.tournament import run_match
from delta.frontier import Rules


def shell_python(source):
    return "python -c "+shlex.quote(source)


@unittest.skipUnless(os.environ.get("DELTA_DOCKER_TESTS")=="1","requires built Docker images")
class SandboxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.images=preflight()

    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path=Path(folder.name)
        self.limits=Limits(memory_mb=128,disk_mb=8,processes=12,command_seconds=4,decision_seconds=.2)

    def test_actual_filesystem_network_secrets_and_workspace_isolation(self):
        marker=self.path/"private-seeds.json"
        marker.write_text("private-marker")
        with ResearchBox(self.images["research"],self.limits,self.path/"one.tar") as first:
            with ResearchBox(self.images["research"],self.limits,self.path/"two.tar") as second:
                self.assertEqual(first.shell("printf 'private agent artifact' > private.txt")["exit"],0)
                probe = f"""
import errno, os, pathlib, socket
assert os.getuid() == 65532
for p in [{str(marker)!r},'/var/run/docker.sock','/work/private.txt','/root/.ssh']:
    try:
        pathlib.Path(p).open("rb")
    except (FileNotFoundError, PermissionError):
        pass
    else:
        raise AssertionError("readable protected path " + p)
assert 'OPENAI_API_KEY' not in os.environ
try:
    pathlib.Path('/opt/sdk/delta/frontier.py').write_text('probe')
except OSError as exc:
    assert exc.errno in (errno.EROFS, errno.EACCES)
else:
    raise AssertionError('SDK write was permitted')
try:
    socket.create_connection(('192.0.2.1',443), .4)
except OSError:
    pass
else:
    raise AssertionError('unexpected network access')
"""
                result=second.shell(shell_python(probe))
                self.assertEqual(result.get("exit"),0,result)
                self.assertIn("private agent artifact",first.shell("cat private.txt")["output"])

    def test_disk_process_timeout_and_snapshot_recovery(self):
        with ResearchBox(self.images["research"],self.limits,self.path/"research.tar") as box:
            self.assertEqual(box.shell("printf stable > keep.txt")["exit"],0)
            result=box.shell("dd if=/dev/zero of=filled bs=1M count=12 2>&1; rm -f filled")
            self.assertIn("No space left",result["output"])
            probe="""
import errno, subprocess
children=[]
try:
    for _ in range(25):
        children.append(subprocess.Popen(['sleep','2']))
except OSError as exc:
    assert exc.errno==errno.EAGAIN
else:
    raise AssertionError('process limit did not apply')
finally:
    for child in children:
        child.terminate()
        child.wait()
"""
            result=box.shell(shell_python(probe))
            self.assertEqual(result.get("exit"),0,result)
            self.assertIn("timed out",box.shell("printf partial > keep.txt; while :; do :; done")["error"])
            self.assertEqual(box.shell("cat keep.txt")["output"],"stable")

    def test_strategy_is_fresh_and_bad_process_cannot_break_match(self):
        def bundle(name,code):
            path=self.path/f"{name}.tar"
            with tarfile.open(path,"w") as tar:
                payload=code.encode()
                info=tarfile.TarInfo("strategy.py")
                info.size=len(payload)
                tar.addfile(info,io.BytesIO(payload))
            return path
        fresh=bundle("fresh","""
from pathlib import Path
class Strategy:
    def initialize(self, config, obs):
        p = Path('/tmp/match-marker')
        assert not p.exists()
        assert not Path('/opt/sdk').exists()
        assert 'seed' not in config
        p.write_text('temporary')
    def act(self, obs):
        return {}
""")
        hung=bundle("hung","""
class Strategy:
    def initialize(self, config, obs):
        pass
    def act(self, obs):
        while True:
            pass
""")
        noisy=bundle("noisy","""
class Strategy:
    def initialize(self, config, obs):
        pass
    def act(self, obs):
        return ['invalid packet']
""")
        def factory(label):
            return ContainerStrategy(self.images["strategy"],self.limits,dict(fresh=fresh,hung=hung,noisy=noisy)[label])
        for _ in range(2):
            result=run_match(Rules(players=3,size=16,turns=5),7,["fresh","hung","noisy"],factory)
            rows={x["name"]:x for x in result["rows"]}
            self.assertEqual(rows["fresh"]["execution"]["errors"],0)
            self.assertEqual(rows["hung"]["execution"]["errors"],3)
            self.assertEqual(rows["noisy"]["execution"]["errors"],3)

    def test_memory_quota(self):
        with ResearchBox(self.images["research"],self.limits,self.path/"memory.tar") as box:
            result=box.shell(shell_python("x=bytearray(176*1024*1024); print(len(x))"))
            self.assertTrue(result.get("error") or result.get("exit")!=0,result)
            self.assertEqual(box.shell("true")["exit"],0)
