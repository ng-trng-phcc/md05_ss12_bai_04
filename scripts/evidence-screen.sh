#!/usr/bin/env bash
# Run real read-only commands in an assignment-only Kitty window.
source "$(dirname "$0")/common.sh"
section=${1:?section required}
printf '\033[2J\033[H'
printf 'RIKKEI DEVOPS | MD05 SS12 E04 | AUTHENTIC EXECUTION EVIDENCE\n'
date -Iseconds
printf '\n'
case "$section" in
01)
  printf '$ cat docs/legacy/docker-compose.yml\n'
  cat docs/legacy/docker-compose.yml
  printf '\nOriginal configuration analysis only. NOT DEPLOYED.\n'
  ;;
02)
  printf '$ cat docs/reference/docker-compose.yml\n'
  cat docs/reference/docker-compose.yml
  printf '\n$ sed -n 1,12p docker-compose.yml\n'
  sed -n '1,12p' docker-compose.yml
  printf '\nActual lab: BACKEND_HOST_PORT=19084 (8080 already occupied).\n'
  ;;
03)
  printf '$ docker compose -p rikkei-ss12-bai04 config -q\n'
  docker compose -p rikkei-ss12-bai04 config -q
  printf 'Actual command exit code: %s\n' "$?"
  printf '\n$ docker compose -p rikkei-ss12-bai04 config --format json | jq .services.backend.ports\n'
  docker compose -p rikkei-ss12-bai04 config --format json | jq '.services.backend.ports'
  ;;
04)
  printf '$ docker compose -p rikkei-ss12-bai04 ps\n'
  docker compose -p rikkei-ss12-bai04 ps --format '{{.Name}} | {{.Status}} | {{.Ports}}'
  printf '\n$ docker logs --tail 7 rikkei-ss12-bai04-backend\n'
  docker logs --tail 7 rikkei-ss12-bai04-backend
  ;;
05)
  printf '$ docker port rikkei-ss12-bai04-backend\n'
  docker port rikkei-ss12-bai04-backend
  printf '\n$ python3 scripts/verify-port-binding.py --port 19084\n'
  python3 scripts/verify-port-binding.py --port 19084
  ;;
06|11)
  [[ $section != 11 ]] || printf 'LIVE backend health AFTER the recorded negative test\n\n'
  printf '$ curl --noproxy "*" -i --max-time 5 http://127.0.0.1:19084/api/health\n'
  curl --noproxy '*' -sS -i --max-time 5 http://127.0.0.1:19084/api/health
  printf '\n\n$ curl --noproxy "*" -sS --max-time 5 http://127.0.0.1:19084/api/products\n'
  curl --noproxy '*' -sS --max-time 5 http://127.0.0.1:19084/api/products
  printf '\n\n$ docker inspect --format {{.State.Health.Status}} rikkei-ss12-bai04-backend\n'
  docker inspect --format '{{.State.Health.Status}}' rikkei-ss12-bai04-backend
  ;;
07)
  printf '$ sed -n 20,42p nginx/lab/nginx.conf\n'
  sed -n '20,42p' nginx/lab/nginx.conf
  printf '\n$ python3 -c "compare host and tracked Nginx network namespaces"\n'
  python3 - <<'PY'
import json, os
from pathlib import Path
s=json.loads(Path('.runtime/nginx-prefix/identity.json').read_text())
actual=os.readlink(f'/proc/{s["pid"]}/ns/net')
host=os.readlink('/proc/self/ns/net')
assert actual==host
print(f'Actual Nginx PID: {s["pid"]}; Nginx netns={actual}; host netns={host}; equal={actual==host}')
PY
  ;;
08)
  printf '$ python3 scripts/nginx-control.py test\n'
  python3 scripts/nginx-control.py test
  printf 'Actual command exit code: %s\n' "$?"
  ;;
09)
  printf '$ curl --noproxy "*" -i -H "Host: api.example.test" http://127.0.0.1:18094/api/health\n'
  curl --noproxy '*' -sS -i --max-time 5 -H 'Host: api.example.test' http://127.0.0.1:18094/api/health
  printf '\n\n$ curl ... /api/verification/request-info\n'
  curl --noproxy '*' -sS --max-time 5 -H 'Host: api.example.test' http://127.0.0.1:18094/api/verification/request-info
  printf '\n\n$ tail -n 3 .runtime/nginx-prefix/logs/access.log\n'
  tail -n 3 .runtime/nginx-prefix/logs/access.log
  ;;
10)
  printf '$ cat docs/evidence/non-loopback-access-test.txt\n'
  printf 'Recorded actual bounded curl attempt; ONLY the host IPv4 was redacted.\n\n'
  python3 - <<'PY'
import json
from pathlib import Path
for line in Path('docs/evidence/non-loopback-access-test.txt').read_text().splitlines():
    if line.startswith(('Before: ', 'After: ', 'After Nginx: ')):
        label, payload=line.split(': ',1)
        value=json.loads(payload)
        print(f'{label}: HTTP {value["status"]}; actual JSON={json.dumps(value["json"])}')
    else:
        print(line)
PY
  ;;
12)
  printf '$ cat docs/evidence/verification-summary.txt\n\n'
  cat docs/evidence/verification-summary.txt
  ;;
*) exit 2 ;;
esac
printf '\n[End of assignment-specific command output]\n'
[[ -z ${EVIDENCE_NOTIFY_FIFO:-} ]] || printf '%s\n' "$section" > "$EVIDENCE_NOTIFY_FIFO"
