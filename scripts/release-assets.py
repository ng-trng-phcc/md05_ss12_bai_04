#!/usr/bin/env python3
"""Prepare exactly the 31 required assets and a reproducible integrity manifest."""
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / '.runtime/release-assets'
DEST.mkdir(parents=True, exist_ok=True)
sources = {p.name: p for p in sorted((ROOT / 'homework/session_12/exercise_04').glob('*.png'))}
assert len(sources) == 12
sources.update({
    'linux_commands.txt': ROOT / 'homework/session_12/exercise_04/linux_commands.txt',
    'docker-compose.yml': ROOT / 'docker-compose.yml',
    'docker-compose-reference.yml': ROOT / 'docs/reference/docker-compose.yml',
    'nginx.conf': ROOT / 'nginx/lab/nginx.conf',
    'app.conf': ROOT / 'nginx/reference/app.conf',
})
for name in ['docker-runtime-versions.txt', 'effective-compose-configuration.txt',
             'docker-port-binding-inspection.json', 'loopback-backend-access.txt',
             'nginx-configuration-validation.txt', 'nginx-proxy-verification.txt',
             'non-loopback-access-test.txt', 'access-control-verification.json', 'verification-summary.txt']:
    sources[name] = ROOT / 'docs/evidence' / name
for name in ['research-notes.md', 'docker-ufw-security-analysis.md',
             'loopback-port-binding-architecture.md', 'nginx-integration-report.md', 'verification-results.md']:
    sources[name] = ROOT / 'docs' / name
assert len(sources) == 31
manifest = []
for name, source in sources.items():
    assert source.is_file() and source.stat().st_size > 0, source
    shutil.copyfile(source, DEST / name)
    manifest.append({'name': name, 'source': str(source.relative_to(ROOT)),
                     'size': source.stat().st_size, 'sha256': hashlib.sha256(source.read_bytes()).hexdigest()})
(ROOT / '.runtime/release-assets-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(manifest, indent=2))
