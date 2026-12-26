#!/usr/bin/env python3
"""Bounded real execution; publish only assignment-specific observations."""
import argparse
from datetime import datetime, timezone
import ipaddress
import json
import os
from pathlib import Path
import shlex
import signal
import socket
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
E = ROOT / 'docs/evidence'
E.mkdir(parents=True, exist_ok=True)
LOG = ROOT / 'homework/session_12/exercise_04/linux_commands.txt'
COMPOSE = ['docker', 'compose', '-p', 'rikkei-ss12-bai04']
NONLOOP = ''


def clean(text):
    return text.replace(NONLOOP, 'HOST_NON_LOOPBACK_IPV4') if NONLOOP else text


def run(cmd, timeout=30, check=True):
    with LOG.open('a') as log:
        log.write(f"\n# {datetime.now(timezone.utc).isoformat()} ACTUALLY EXECUTED\n{clean(shlex.join(map(str, cmd)))}\n")
    result = subprocess.run(list(map(str, cmd)), capture_output=True, text=True, timeout=timeout)
    if check and result.returncode:
        raise RuntimeError(f'{clean(shlex.join(map(str, cmd)))} exit={result.returncode}\n{clean(result.stdout + result.stderr)}')
    return result


def write(name, value):
    text = json.dumps(value, indent=2, ensure_ascii=False) + '\n' if not isinstance(value, str) else value
    (E / name).write_text(clean(text))


def curl(port, path='/api/health', host='127.0.0.1', proxy=False):
    cmd = ['curl', '--noproxy', '*', '-sS', '-i', '--connect-timeout', '3', '--max-time', '5']
    if proxy:
        cmd += ['-H', 'Host: api.example.test']
    cmd += [f'http://{host}:{port}{path}']
    result = run(cmd, timeout=8, check=False)
    content = result.stdout.replace('\r\n', '\n')
    head, _, body = content.partition('\n\n')
    response = {'curl_exit': result.returncode, 'headers': head, 'body': body, 'stderr': result.stderr}
    if result.returncode == 0:
        response['status'] = int(head.splitlines()[0].split()[1])
        response['json'] = json.loads(body)
    return response


def healthy(result):
    assert result['curl_exit'] == 0 and result['status'] == 200, result
    assert result['json']['status'] == 'UP' and result['json']['service'] == 'ss12-bai04-backend', result


def ports_free(ports):
    for port in ports:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', port))


def cleanup():
    run(['bash', 'scripts/stop-nginx-lab.sh'])
    run(COMPOSE + ['down', '--timeout', '10'], timeout=60)
    ports_free([19084, 18094])
    remaining = run(['docker', 'ps', '-aq', '--filter', 'label=com.docker.compose.project=rikkei-ss12-bai04']).stdout.strip()
    networks = run(['docker', 'network', 'ls', '-q', '--filter', 'label=com.docker.compose.project=rikkei-ss12-bai04']).stdout.strip()
    assert not remaining and not networks
    return {'assignment_nginx_stopped': True, 'assignment_containers_absent': not remaining,
            'assignment_networks_absent': not networks, 'ports_released': [19084, 18094],
            'reusable_image_preserved': bool(run(['docker', 'image', 'inspect', 'rikkei-ss12-bai04-backend:1.0.0', '--format', '{{.Id}}']).stdout.strip())}


def main():
    global NONLOOP
    parser = argparse.ArgumentParser()
    parser.add_argument('--keep-running', action='store_true')
    parser.add_argument('--cleanup-only', action='store_true')
    args = parser.parse_args()
    if args.cleanup_only:
        result = cleanup()
        write('cleanup-verification.json', result)
        summary = E / 'verification-summary.txt'
        with summary.open('a') as f:
            f.write('\nCleanup verified: exact assignment processes/containers/network removed; ports 19084/18094 released; image preserved.\n')
        return
    info = json.loads(run(['docker', 'info', '--format', '{{json .}}']).stdout)
    assert any('rootless' in x for x in info['SecurityOptions']), 'This lab is scoped to the authorized rootless runtime'
    versions = run(['docker', 'version']).stdout + run(['docker', 'compose', 'version']).stdout
    versions += run(['docker', 'context', 'show']).stdout
    versions += json.dumps({key: info.get(key) for key in ['ServerVersion', 'CgroupDriver', 'CgroupVersion', 'MemoryLimit', 'CpuCfsQuota', 'SecurityOptions', 'Driver', 'FirewallBackend']}, indent=2)
    versions += '\nEndpoint: authorized per-user Unix socket (process scoped); default context unchanged.\n'
    versions += run(['python3', 'scripts/nginx-control.py', 'version']).stderr
    write('docker-runtime-versions.txt', versions)
    assert not run(COMPOSE + ['ps', '-q']).stdout.strip(), 'Existing assignment workload: stop explicitly before rerun'
    ports_free([19084, 18094])
    original_others = run(['docker', 'ps', '-q']).stdout.split()
    run(COMPOSE + ['config', '-q'])
    config = json.loads(run(COMPOSE + ['config', '--format', 'json']).stdout)
    assert config['services']['backend']['ports'] == [{'mode': 'ingress', 'host_ip': '127.0.0.1', 'target': 8080, 'published': '19084', 'protocol': 'tcp'}]
    effective = run(COMPOSE + ['config']).stdout
    write('effective-compose-configuration.txt', effective.replace(str(ROOT), 'REPOSITORY_ROOT'))
    # Validate long-form compatibility without deploying this reference.
    run(['docker', 'compose', '-p', 'rikkei-ss12-bai04-reference', '-f', 'docs/reference/docker-compose-long.yml', 'config', '-q'])
    build = run(['mvn', '-B', '-f', 'backend/pom.xml', 'clean', 'verify'], timeout=300)
    write('backend-build.txt', build.stdout + build.stderr)
    assert 'BUILD SUCCESS' in build.stdout
    started = False
    complete = False
    try:
        started = True
        up = run(COMPOSE + ['up', '-d', '--build', '--no-deps', 'backend'], timeout=300)
        write('backend-startup.txt', up.stdout + up.stderr)
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            state = json.loads(run(['docker', 'inspect', '--format', '{{json .State}}', 'rikkei-ss12-bai04-backend']).stdout)
            assert state['Running'], state
            if state.get('Health', {}).get('Status') == 'healthy':
                break
            time.sleep(1)
        else:
            raise RuntimeError('Container did not become healthy in 90 seconds')
        binding = run(['python3', 'scripts/verify-port-binding.py', '--port', '19084']).stdout
        write('docker-port-binding-inspection.json', binding)
        port_output = run(['docker', 'port', 'rikkei-ss12-bai04-backend']).stdout
        assert port_output.strip() == '8080/tcp -> 127.0.0.1:19084', port_output
        ps = run(COMPOSE + ['ps']).stdout
        listeners = run(['ss', '-ltnp', '( sport = :19084 or sport = :18094 )']).stdout
        write('backend-runtime-state.txt', ps + '\n' + port_output + '\n' + listeners)
        direct = curl(19084)
        healthy(direct)
        products = curl(19084, '/api/products')
        assert products['status'] == 200 and products['json'][0]['name'] == 'Synthetic Notebook'
        write('loopback-backend-access.txt', json.dumps({'health': direct, 'products': products}, indent=2))
        syntax = run(['python3', 'scripts/nginx-control.py', 'test'])
        assert '[alert]' not in syntax.stderr and '[emerg]' not in syntax.stderr, syntax.stderr
        write('nginx-configuration-validation.txt', syntax.stdout + syntax.stderr + 'exit_code=0\n')
        launch = run(['bash', 'scripts/start-nginx-lab.sh'])
        state = json.loads((ROOT / '.runtime/nginx-prefix/identity.json').read_text())
        assert state['netns'] == os.readlink('/proc/self/ns/net')
        proxy = curl(18094, proxy=True)
        healthy(proxy)
        assert proxy['json'] == direct['json']
        forwarded = curl(18094, '/api/verification/request-info', proxy=True)
        assert forwarded['json']['Host'] == 'api.example.test'
        assert forwarded['json']['X-Real-IP'] == '127.0.0.1'
        assert forwarded['json']['X-Forwarded-For'] == '127.0.0.1'
        assert forwarded['json']['X-Forwarded-Proto'] == 'http'
        write('nginx-proxy-verification.txt', json.dumps({'launch': launch.stdout, 'same_host_network_namespace': True, 'nginx_pid': state['pid'], 'health': proxy, 'forwarded_headers': forwarded}, indent=2))
        addresses = json.loads(run(['ip', '-j', '-4', 'address', 'show', 'up']).stdout)
        candidates = [a['local'] for i in addresses for a in i.get('addr_info', []) if a.get('family') == 'inet' and a.get('scope') == 'global' and not ipaddress.ip_address(a['local']).is_loopback]
        assert candidates, 'No active authorized host non-loopback IPv4 address'
        NONLOOP = candidates[0]
        before = curl(19084)
        healthy(before)
        # --noproxy * ensures this attempts the actual selected local interface.
        negative = run(['curl', '--noproxy', '*', '-v', '--connect-timeout', '3', '--max-time', '5', f'http://{NONLOOP}:19084/api/health'], timeout=8, check=False)
        assert negative.returncode in (7, 28), 'Direct non-loopback connection unexpectedly succeeded or failed for an unrelated reason'
        assert 'ss12-bai04-backend' not in negative.stdout
        after = curl(19084)
        healthy(after)
        after_proxy = curl(18094, proxy=True)
        healthy(after_proxy)
        write('non-loopback-access-test.txt', f'Local test from physical host to its own active non-loopback IPv4 (address redacted).\nTCP target=HOST_NON_LOOPBACK_IPV4:19084\nBefore: {json.dumps(before)}\nActual curl exit={negative.returncode}\n{negative.stdout}{negative.stderr}\nAfter: {json.dumps(after)}\nAfter Nginx: {json.dumps(after_proxy)}\nNot an independent external-client / Internet test.\n')
        logs = (ROOT / '.runtime/nginx-prefix/logs/access.log').read_text()
        errors = (ROOT / '.runtime/nginx-prefix/logs/error.log').read_text()
        assert 'upstream=127.0.0.1:19084 upstream_status=200' in logs
        assert not errors.strip(), errors
        write('nginx-lab-logs.txt', 'ACCESS\n' + logs + '\nERROR\n' + (errors or '(empty)\n'))
        final_state = json.loads(run(['docker', 'inspect', '--format', '{{json .State}}', 'rikkei-ss12-bai04-backend']).stdout)
        assert final_state['Health']['Status'] == 'healthy'
        current_ids = set(run(['docker', 'ps', '-q']).stdout.split())
        assert set(original_others).issubset(current_ids), 'An unrelated original running container disappeared'
        result = {'timestamp_utc': datetime.now(timezone.utc).isoformat(),
                  'docker_engine': info['ServerVersion'], 'mode': 'rootless',
                  'backend_host_port': 19084, 'nginx_host_port': 18094,
                  'binding': json.loads(binding), 'loopback_http_status': direct['status'],
                  'products_http_status': products['status'], 'nginx_http_status': proxy['status'],
                  'same_host_network_namespace': True, 'forwarded_headers_verified': True,
                  'local_non_loopback_curl_exit': negative.returncode,
                  'before_negative_health': before['json'], 'after_negative_health': after['json'],
                  'after_negative_proxy_status': after_proxy['status'], 'container_health': final_state['Health']['Status'],
                  'independent_external_client': 'NOT EXECUTED: no existing independently routed authorized peer with a positive-control endpoint was used',
                  'wildcard_runtime_experiment': 'NOT EXECUTED: documented risk baseline only',
                  'firewall_changes': 'NONE: no host firewall mutation commands executed; no privileged firewall-dump comparison claimed',
                  'original_running_containers_still_running': set(original_others).issubset(current_ids),
                  'mandatory_runtime_assertions_satisfied': True}
        write('access-control-verification.json', result)
        complete = True
        lines = [f'Executed at {result["timestamp_utc"]}',
                 f'Docker {info["ServerVersion"]} / rootless / Compose ' + run(['docker', 'compose', 'version', '--short']).stdout.strip(),
                 'Original 8080:8080: CONFIGURATION ANALYSIS ONLY; never executed.',
                 'Runtime binding: ' + port_output.strip(),
                 f'Host loopback health: HTTP {direct["status"]}; products: HTTP {products["status"]}',
                 f'Same-host native Nginx: HTTP {proxy["status"]}; matching backend identity and network namespace.',
                 f'Local non-loopback direct connection: curl exit {negative.returncode}; could not connect.',
                 f'Backend after negative test: HTTP {after["status"]}; Docker health={final_state["Health"]["Status"]}',
                 'Wildcard / IPv6 publication: absent in actual Docker configured and runtime bindings.',
                 'Independent external-client test: NOT EXECUTED.',
                 'Existing host UFW/iptables/nftables: no changes issued; SS10 environment untouched.',
                 'All mandatory runtime assertions: ' + ('SATISFIED' if complete else 'FAILED')]
        write('verification-summary.txt', '\n'.join(lines) + '\n')
        print('\n'.join(lines))
    finally:
        if started and (not args.keep_running or not complete):
            write('cleanup-verification.json', cleanup())


if __name__ == '__main__':
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    main()
