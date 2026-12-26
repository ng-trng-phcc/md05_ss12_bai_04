#!/usr/bin/env python3
"""Exact-PID, private-prefix native Nginx lifecycle; no sudo or namespace changes."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PREFIX = ROOT / '.runtime/nginx-prefix'
STATE = PREFIX / 'identity.json'
CONFIG = PREFIX / 'nginx.conf'


def command():
    native = shutil.which('nginx')
    if native:
        return [native]
    runtime = ROOT / '.runtime/nginx-native'
    loader = runtime / 'lib/ld-musl-x86_64.so.1'
    if not loader.exists() or not (runtime / 'openssl.cnf').exists():
        subprocess.run(['bash', str(ROOT / 'scripts/prepare-nginx-native.sh')], check=True)
    # Use this binary's compatible default OpenSSL config, not the workstation's
    # distro-specific policy syntax. HTTP-only lab; no host config is changed.
    os.environ['OPENSSL_CONF'] = str(runtime / 'openssl.cnf')
    return [str(loader), '--library-path', str(runtime / 'lib'), str(runtime / 'nginx')]


def identity(pid):
    stat = Path(f'/proc/{pid}/stat').read_text().split(') ', 1)[1].split()
    return {'pid': pid, 'start_ticks': stat[19], 'state': stat[0],
            'netns': os.readlink(f'/proc/{pid}/ns/net'),
            'cmdline': Path(f'/proc/{pid}/cmdline').read_bytes().replace(b'\0', b' ').decode()}


def owned():
    saved = json.loads(STATE.read_text())
    current = identity(saved['pid'])
    assert current['start_ticks'] == saved['start_ticks'], 'PID was reused; refusing signal'
    assert (PREFIX / 'nginx.pid').read_text().strip() == str(saved['pid']), 'PID file mismatch'
    if str(PREFIX) not in current['cmdline']:
        # musl-invoked Nginx rewrites argv and may retain only the loader name.
        # Require the exact private loader AND mapped private Nginx binary.
        runtime = ROOT / '.runtime/nginx-native'
        assert os.readlink(f'/proc/{saved["pid"]}/exe') == str(runtime / 'lib/ld-musl-x86_64.so.1')
        assert str(runtime / 'nginx') in Path(f'/proc/{saved["pid"]}/maps').read_text(), 'Not our mapped Nginx binary'
        assert os.readlink(f'/proc/{saved["pid"]}/cwd') == str(ROOT), 'Unexpected process directory'
    assert current['netns'] == os.readlink('/proc/self/ns/net'), 'Different network namespace'
    return current


def main():
    action = sys.argv[1]
    PREFIX.mkdir(parents=True, exist_ok=True)
    for directory in ['logs', 'temp/client', 'temp/proxy', 'temp/fastcgi', 'temp/uwsgi', 'temp/scgi']:
        (PREFIX / directory).mkdir(parents=True, exist_ok=True)
    cmd = command()
    args = ['-p', str(PREFIX) + '/', '-c', str(CONFIG),
            '-e', str(PREFIX / 'logs/bootstrap.log')]
    if action in ['start', 'test']:
        if action == 'start' and STATE.exists():
            try:
                owned()
            except FileNotFoundError:
                STATE.unlink()
            else:
                raise RuntimeError('Our Nginx is already running')
        # Tracked lab file is the exact configuration for this port selection.
        shutil.copyfile(ROOT / 'nginx/lab/nginx.conf', CONFIG)
        subprocess.run(cmd + args + ['-t'], check=True)
        if action == 'test':
            return
        with (PREFIX / 'logs/launcher.log').open('ab') as output:
            proc = subprocess.Popen(cmd + args + ['-g', 'daemon off;'], stdout=output,
                                    stderr=output, start_new_session=True)
        # Wait only for this local process to write its PID; bounded to five seconds.
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise RuntimeError('Nginx exited: ' + (PREFIX / 'logs/launcher.log').read_text())
            pidfile = PREFIX / 'nginx.pid'
            if pidfile.exists() and pidfile.read_text().strip() == str(proc.pid):
                current = identity(proc.pid)
                assert current['netns'] == os.readlink('/proc/self/ns/net')
                STATE.write_text(json.dumps(current, indent=2) + '\n')
                print(json.dumps({'pid': proc.pid, 'same_host_netns': True,
                                  'listener': '127.0.0.1:18094', 'upstream': '127.0.0.1:19084'}))
                return
            time.sleep(.05)
        raise RuntimeError('Nginx PID timeout')
    elif action == 'stop':
        if not STATE.exists():
            print('No assignment Nginx identity file; no signal sent')
            return
        try:
            current = owned()
        except FileNotFoundError:
            STATE.unlink()
            return
        subprocess.run(cmd + args + ['-s', 'quit'], check=True)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            try:
                if identity(current['pid'])['state'] == 'Z':
                    break
            except FileNotFoundError:
                break
            time.sleep(.1)
        else:
            raise RuntimeError('Nginx did not gracefully exit')
        STATE.unlink()
        print(f"Stopped only assignment Nginx PID {current['pid']} gracefully")
    elif action == 'status':
        print(json.dumps(owned(), indent=2))
    elif action == 'version':
        subprocess.run(cmd + ['-v'], check=True)
    else:
        raise ValueError(action)


if __name__ == '__main__':
    main()
