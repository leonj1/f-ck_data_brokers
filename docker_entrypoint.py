"""Initialize the Railway data mount and run the application as the fdb user."""

import os
from pathlib import Path
import pwd
import sys


def main():
    if os.geteuid() == 0:
        user = pwd.getpwnam('fdb')
        data = Path(os.environ.get('FDB_HOME', '/data'))
        data.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.chown(data, user.pw_uid, user.pw_gid)
        data.chmod(0o700)
        os.setgroups([])
        os.setgid(user.pw_gid)
        os.setuid(user.pw_uid)
    os.execv(sys.executable, [sys.executable, '/app/fuck_data_brokers.py', *sys.argv[1:]])


if __name__ == '__main__':
    main()
