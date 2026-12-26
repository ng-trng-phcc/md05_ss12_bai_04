#!/usr/bin/env python3
"""Capture genuine visible Kitty buffers, never synthesize terminal images."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import select
import shlex
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
SOCKET = 'unix:/tmp/opencode/ss12-bai04-proof.sock'
OUT = ROOT / 'homework/session_12/exercise_04'
LOG = OUT / 'linux_commands.txt'
SHOTS = [
    ('01_original_docker_port_mapping.png', '8080:8080'),
    ('02_corrected_loopback_port_mapping.png', '127.0.0.1:8080:8080'),
    ('03_docker_compose_configuration_valid.png', '127.0.0.1'),
    ('04_backend_container_running.png', 'healthy'),
    ('05_docker_loopback_binding_verified.png', '127.0.0.1:19084'),
    ('06_backend_localhost_access_success.png', 'ss12-bai04-backend'),
    ('07_nginx_same_host_proxy_configuration.png', '127.0.0.1:19084'),
    ('08_nginx_configuration_validation_success.png', 'successful'),
    ('09_nginx_backend_proxy_http_200.png', '200'),
    ('10_non_loopback_backend_access_blocked.png', 'curl exit=7'),
    ('11_backend_remains_healthy_after_negative_test.png', 'healthy'),
    ('12_docker_port_security_verification_passed.png', 'SATISFIED'),
]


def run(cmd):
    with LOG.open('a') as f:
        f.write(f'\n# {datetime.now(timezone.utc).isoformat()} ACTUALLY EXECUTED\n{shlex.join(cmd)}\n')
    return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT, timeout=25).strip()


def main():
    audit = []
    ocr_dir = ROOT / 'docs/evidence/screenshot-ocr'
    ocr_dir.mkdir(exist_ok=True)
    fifo = ROOT / '.runtime/capture-notify.fifo'
    if fifo.exists():
        raise RuntimeError('Stale screenshot FIFO; inspect manually before removing')
    os.mkfifo(fifo, 0o600)
    fd = os.open(fifo, os.O_RDWR | os.O_NONBLOCK)
    try:
        for index, (filename, required) in enumerate(SHOTS, 1):
            section = f'{index:02d}'
            window = run(['kitten', '@', '--to', SOCKET, 'launch', '--type=overlay', '--hold',
                          '--cwd', str(ROOT), '--env', f'EVIDENCE_NOTIFY_FIFO={fifo}',
                          '--title', 'SS12 E04 Assignment Evidence Only',
                          'bash', str(ROOT / 'scripts/evidence-screen.sh'), section])
            # Event-based command completion, bounded; not polling a background job.
            ready, _, _ = select.select([fd], [], [], 25)
            if not ready or os.read(fd, 100).decode().strip() != section:
                raise RuntimeError(f'Evidence command did not complete: {section}')
            # Let the compositor render already-completed terminal writes.
            time.sleep(.6)
            text = run(['kitten', '@', '--to', SOCKET, 'get-text', '--match', f'id:{window}'])
            (ocr_dir / f'{section}-terminal-buffer.txt').write_text(text + '\n')
            assert required.lower() in text.lower(), (section, text)
            run(['kitten', '@', '--to', SOCKET, 'screenshot', '--match', f'id:{window}', str(OUT / filename)])
            ocr = run(['tesseract', str(OUT / filename), 'stdout'])
            (ocr_dir / f'{section}-ocr.txt').write_text(ocr + '\n')
            # OCR allows whitespace variation but never substitutes expected output.
            assert required.lower().replace(' ', '') in ocr.lower().replace(' ', '').replace('\n', ''), (section, ocr)
            audit.append({'file': filename, 'bytes': (OUT / filename).stat().st_size,
                          'sha256': hashlib.sha256((OUT / filename).read_bytes()).hexdigest(),
                          'required_text_found_in_real_buffer_and_ocr': True})
            run(['kitten', '@', '--to', SOCKET, 'close-window', '--match', f'id:{window}'])
    finally:
        os.close(fd)
        fifo.unlink()
    (ROOT / 'docs/evidence/screenshot-audit.json').write_text(json.dumps(audit, indent=2) + '\n')
    (OUT / 'screenshots.sha256').write_text(''.join(f'{x["sha256"]}  {x["file"]}\n' for x in audit))
    print(json.dumps(audit, indent=2))


if __name__ == '__main__':
    main()
