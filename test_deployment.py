"""Check the Railway entry point's permission boundary without changing process IDs."""

import os
from pathlib import Path
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock


@unittest.skipUnless(os.name == 'posix', 'Railway uses Linux process permissions')
class RailwayEntryPointTests(unittest.TestCase):
    def setUp(self):
        import docker_entrypoint
        self.entrypoint = docker_entrypoint
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.data = Path(self.folder.name, 'data')
        env = mock.patch.dict(os.environ, {'FDB_HOME': str(self.data)})
        env.start()
        self.addCleanup(env.stop)

    def test_root_mount_is_private_and_privileges_drop_before_exec(self):
        calls = mock.Mock()
        with mock.patch.object(os, 'geteuid', return_value=0), \
                mock.patch.object(self.entrypoint.pwd, 'getpwnam', return_value=SimpleNamespace(pw_uid=10001, pw_gid=10001)), \
                mock.patch.object(os, 'chown', calls.chown), \
                mock.patch.object(os, 'setgroups', calls.setgroups), \
                mock.patch.object(os, 'setgid', calls.setgid), \
                mock.patch.object(os, 'setuid', calls.setuid), \
                mock.patch.object(os, 'execv', calls.execv), \
                mock.patch.object(sys, 'argv', ['docker_entrypoint.py', 'mcp-http']):
            self.entrypoint.main()
        self.assertEqual(stat.S_IMODE(self.data.stat().st_mode), 0o700)
        self.assertEqual(calls.mock_calls, [
            mock.call.chown(self.data, 10001, 10001),
            mock.call.setgroups([]), mock.call.setgid(10001), mock.call.setuid(10001),
            mock.call.execv(sys.executable, [sys.executable, '/app/fuck_data_brokers.py', 'mcp-http']),
        ])

    def test_unprivileged_start_does_not_attempt_to_change_ownership(self):
        with mock.patch.object(os, 'geteuid', return_value=10001), \
                mock.patch.object(self.entrypoint.pwd, 'getpwnam') as lookup, \
                mock.patch.object(os, 'execv') as execute, \
                mock.patch.object(sys, 'argv', ['docker_entrypoint.py', 'status']):
            self.entrypoint.main()
        lookup.assert_not_called()
        self.assertFalse(self.data.exists())
        execute.assert_called_once_with(sys.executable, [sys.executable, '/app/fuck_data_brokers.py', 'status'])

    def test_permission_failure_stops_startup(self):
        with mock.patch.object(os, 'geteuid', return_value=0), \
                mock.patch.object(self.entrypoint.pwd, 'getpwnam', return_value=SimpleNamespace(pw_uid=10001, pw_gid=10001)), \
                mock.patch.object(os, 'chown', side_effect=PermissionError('read-only mount')), \
                mock.patch.object(os, 'execv') as execute:
            with self.assertRaises(PermissionError):
                self.entrypoint.main()
        execute.assert_not_called()


if __name__ == '__main__':
    unittest.main()
