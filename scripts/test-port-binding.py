#!/usr/bin/env python3
import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('binding', Path(__file__).with_name('verify-port-binding.py'))
binding = importlib.util.module_from_spec(spec)
spec.loader.exec_module(binding)


class BindingTest(unittest.TestCase):
    def setUp(self):
        ports = {'8080/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '19084'}]}
        self.item = {'Name': '/rikkei-ss12-bai04-backend',
                     'Config': {'Labels': {'com.docker.compose.project': 'rikkei-ss12-bai04'}},
                     'State': {'Running': True}, 'HostConfig': {'PortBindings': copy.deepcopy(ports)},
                     'NetworkSettings': {'Ports': copy.deepcopy(ports), 'Networks': {'test': {}}}}

    def test_valid(self):
        self.assertTrue(binding.validate(self.item, 19084)['assertions_satisfied'])

    def test_reject_ipv4_wildcard(self):
        self.item['HostConfig']['PortBindings']['8080/tcp'][0]['HostIp'] = '0.0.0.0'
        with self.assertRaises(AssertionError): binding.validate(self.item, 19084)

    def test_reject_ipv6_wildcard(self):
        self.item['NetworkSettings']['Ports']['8080/tcp'].append({'HostIp': '::', 'HostPort': '19084'})
        with self.assertRaises(AssertionError): binding.validate(self.item, 19084)

    def test_reject_wrong_project(self):
        self.item['Config']['Labels']['com.docker.compose.project'] = 'unrelated'
        with self.assertRaises(AssertionError): binding.validate(self.item, 19084)

    def test_reject_stopped(self):
        self.item['State']['Running'] = False
        with self.assertRaises(AssertionError): binding.validate(self.item, 19084)


if __name__ == '__main__': unittest.main(verbosity=2)
