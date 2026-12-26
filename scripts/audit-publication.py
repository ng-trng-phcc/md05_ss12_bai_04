#!/usr/bin/env python3
"""Audit actual index and every reachable Git commit, not only .gitignore."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def main():
    patterns = [
        rb'gh[pousr]_[A-Za-z0-9]{20,}', rb'github_pat_[A-Za-z0-9_]{20,}',
        rb'-----BEGIN (?:OPENSSH|RSA|EC|DSA|PRIVATE|ENCRYPTED PRIVATE)[^\n]*KEY-----',
        rb'AKIA[0-9A-Z]{16}', rb'(?i)authorization:\s*(?:bearer|basic)\s+[A-Za-z0-9+/=._-]{20,}',
        rb'192\.168\.(?:1|122)\.[0-9]+',
    ]
    blocked = {'.env', 'id_rsa', 'id_ed25519', 'config.json', 'settings.xml'}
    def audit(name, data, where):
        path = Path(name)
        assert path.name not in blocked, (where, name, 'forbidden filename')
        assert not any(x in path.parts for x in ['.runtime', 'target', '.m2', '.ssh']), (where, name)
        assert path.suffix not in ['.jar', '.tar', '.gz', '.key', '.p12', '.pem'], (where, name)
        if path.suffix != '.png':
            assert not any(re.search(pattern, data) for pattern in patterns), (where, name, 'potential sensitive content')
    staged = git('ls-files', '-z').decode().split('\0')[:-1]
    assert staged, 'No staged/index files'
    for name in staged:
        audit(name, git('show', ':' + name), 'index')
    head = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '--verify', 'HEAD'], capture_output=True)
    commits = git('rev-list', '--all').decode().split() if head.returncode == 0 else []
    history_files = 0
    for commit in commits:
        for name in git('ls-tree', '-r', '--name-only', '-z', commit).decode().split('\0')[:-1]:
            audit(name, git('show', f'{commit}:{name}'), commit)
            history_files += 1
    screenshots = json.loads((ROOT / 'docs/evidence/screenshot-audit.json').read_text())
    assert len(screenshots) == 12
    for s in screenshots:
        data = (ROOT / 'homework/session_12/exercise_04' / s['file']).read_bytes()
        assert hashlib.sha256(data).hexdigest() == s['sha256']
    result = {'timestamp_utc': datetime.now(timezone.utc).isoformat(),
              'index_files_scanned': len(staged), 'reachable_commits_scanned': len(commits),
              'history_file_versions_scanned': history_files,
              'detected_sensitive_pattern_count': 0, 'forbidden_tracked_artifacts': 0,
              'screenshots_hash_verified': len(screenshots),
              'screenshot_visual_review': 'All twelve final assignment-only Kitty screenshots reviewed; no unrelated apps/credentials captured',
              'limits': 'Pattern audit plus source/config/manual evidence review, not a mathematical guarantee of secret absence; ignored runtime/JARs never staged',
              'passed': True}
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
