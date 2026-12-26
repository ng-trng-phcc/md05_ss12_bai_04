#!/usr/bin/env python3
"""Append actual commands only, without collecting shell history or environment."""
from datetime import datetime, timezone
import os
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
log = ROOT / os.environ.get('ASSIGNMENT_COMMAND_LOG', 'homework/session_12/exercise_04/linux_commands.txt')
with log.open('a') as output:
    output.write(f'\n# {datetime.now(timezone.utc).isoformat()} ACTUALLY EXECUTED\n{shlex.join(sys.argv[1:])}\n')
result = subprocess.run(sys.argv[1:])
with log.open('a') as output:
    output.write(f'# Actual exit code: {result.returncode}\n')
sys.exit(result.returncode)
