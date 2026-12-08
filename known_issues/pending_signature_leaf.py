"""A regular new seal order may await its own late signature leaf."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def cabinet(home, *arguments):
    env = {**os.environ, 'SEALCAB_HOME': str(home)}
    result = subprocess.run(
        [sys.executable, 'seal_cabinet.py', *map(str, arguments), '--json'],
        env=env, capture_output=True, text=True, check=False,
    )
    return result.returncode, json.loads(result.stdout)


def checked(home, *arguments):
    code, record = cabinet(home, *arguments)
    assert code == 0, (arguments, code, record)
    return record


with TemporaryDirectory(prefix='cabinet-pending-leaf-') as directory:
    home = Path(directory) / 'desk'
    checked(home, 'init')
    checked(home, 'source', 'write', 'A', 'catalog for generation eight')
    checked(home, 'source', 'write', 'B', 'signature leaf for generation eight')
    witnessed = checked(home, 'source', 'commit', 8)
    assert witnessed['generation'] == 8
    order = checked(home, 'order', 'submit', '--all', '--generation', 8)['order_id']
    checked(home, 'copy', 'receive', order, 'A', '--from-source')
    before = cabinet(home, 'seal', order)
    checked(home, 'copy', 'receive', order, 'B', '--from-source')
    complete = checked(home, 'seal', order)
    verified = checked(home, 'verify', complete['seal_id'])
    assert verified['status'] == 'complete' and set(verified['verified_blocks']) == set('ABCD')
    print('Control: the ordinary seal order completes when its own leaf arrives.', flush=True)
    assert before[0] == 2 and before[1]['status'] == 'incomplete', (
        'PENDING_LEAF_NOT_CONFLICT: an unreceived new leaf is pending rather than contradictory'
    )
