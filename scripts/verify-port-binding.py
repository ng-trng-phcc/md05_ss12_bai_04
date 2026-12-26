#!/usr/bin/env python3
"""Fail closed on any extra/wildcard/IPv6 runtime publication."""
import argparse
import json
import subprocess


def validate(container, port):
    assert container['Name'] == '/rikkei-ss12-bai04-backend'
    assert container['Config']['Labels']['com.docker.compose.project'] == 'rikkei-ss12-bai04'
    assert container['State']['Running'] is True
    expected = {'8080/tcp': [{'HostIp': '127.0.0.1', 'HostPort': str(port)}]}
    for section, key in [('HostConfig', 'PortBindings'), ('NetworkSettings', 'Ports')]:
        assert container[section][key] == expected, f'{section}.{key}: {container[section][key]}'
    assert len(container['NetworkSettings']['Networks']) == 1
    return {'name': container['Name'], 'project': 'rikkei-ss12-bai04',
            'running': container['State']['Running'],
            'health': container['State'].get('Health', {}).get('Status'),
            'configured_bindings': container['HostConfig']['PortBindings'],
            'runtime_bindings': container['NetworkSettings']['Ports'],
            'ipv6_publication': False, 'wildcard_publication': False,
            'assertions_satisfied': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, required=True)
    args = parser.parse_args()
    raw = subprocess.check_output(['docker', 'inspect', 'rikkei-ss12-bai04-backend'], timeout=15)
    print(json.dumps(validate(json.loads(raw)[0], args.port), indent=2))
