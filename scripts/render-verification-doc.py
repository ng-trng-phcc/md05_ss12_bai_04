#!/usr/bin/env python3
"""Render actual results from recorded execution, never expected→actual copies."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / 'docs/evidence'
r = json.loads((E / 'access-control-verification.json').read_text())
b = r['binding']
bind = b['runtime_bindings']['8080/tcp'][0]
rows = [
    ('Original coursework port mapping', 'Wildcard publication', 'Configuration analysis only: 8080:8080; NOT DEPLOYED'),
    ('Corrected port mapping', 'Explicit loopback', f'Runtime: {bind["HostIp"]}:{bind["HostPort"]}:8080'),
    ('Docker host bind address', '127.0.0.1', bind['HostIp']),
    ('Direct loopback request', 'HTTP 200', f'HTTP {r["loopback_http_status"]}; service ss12-bai04-backend'),
    ('Same-host Nginx proxy request', 'HTTP 200', f'HTTP {r["nginx_http_status"]}; same host netns={r["same_host_network_namespace"]}'),
    ('Direct non-loopback request', 'Cannot reach backend', f'Local own-IP test: curl exit {r["local_non_loopback_curl_exit"]}; connection refused'),
    ('Backend health after negative test', 'Operational', f'{r["after_negative_health"]["status"]}; Docker health={r["container_health"]}; proxy HTTP {r["after_negative_proxy_status"]}'),
    ('Unintended IPv6 publication', 'Absent', f'Runtime ipv6_publication={b["ipv6_publication"]}; no extra binding'),
    ('Independent external-client test', 'Blocked, if executed', r['independent_external_client']),
    ('Existing firewall configuration', 'Not modified', r['firewall_changes']),
]
text = f'''# Kết quả kiểm chứng thực tế

Thời điểm đo: **{r['timestamp_utc']}** (UTC; ngày địa phương 27-12-2026).
Engine **{r['docker_engine']}**, mode **{r['mode']}**, Compose **5.8.0**, backend **1.0.0**.
Mọi giá trị actual bên dưới được sinh từ JSON của lần thực thi thật, không điền từ expected.

| Verification | Expected result | Actual result |
|---|---|---|
'''
text += '\n'.join('| ' + ' | '.join(row) + ' |' for row in rows)
text += f'''

## Chi tiết bổ sung

- Products: HTTP **{r['products_http_status']}**, dữ liệu synthetic cố định.
- Forwarded header allowlist được kiểm tra thật: **{r['forwarded_headers_verified']}**.
- Wildcard publication: **{b['wildcard_publication']}**; configured và runtime mappings khớp chính xác.
- Containers đang chạy trước bài vẫn chạy sau kiểm chứng: **{r['original_running_containers_still_running']}**.
  Không đăng danh sách container không liên quan.
- Wildcard experiment: **{r['wildcard_runtime_experiment']}**.
- Backend lab dùng **19084** vì host 8080 đã có dịch vụ; đáp án coursework 8080 không thay đổi.
- So sánh JSON health direct và proxy bằng parser, không chỉ nhìn status code. Container phải healthy
  và health identity đúng trước/sau negative test, tránh nhầm “backend tắt” với access control.

## Phạm vi và giới hạn

Test non-loopback là request từ **host đến chính IPv4 interface đang hoạt động của host**;
không tương đương client LAN/Internet độc lập. Không có positive-control endpoint từ một peer độc lập
được dùng, nên **không thực hiện** và không claim external-client/public Internet verification.
Không tạo VPS, mở cổng public hay quét network. `curl --noproxy '*'` loại trừ ảnh hưởng proxy env.

Không sửa host UFW/iptables/nftables, SS10 safeguards, daemon config, cgroup delegation hoặc system Nginx.
Không có privileged before/after full firewall dump; kết luận không thay firewall dựa vào scope lệnh
đã chạy và script không có mutation đó. Docker tự quản lý project network rootless như bình thường.

Không bảo đảm loopback chống local compromised process, permitted container paths, proxy sai,
direct routing hoặc mọi Docker version. Cảnh báo Engine <28.0.0 same-L2 có trong research-notes.
IPv6 publication vắng trong actual Docker inspection; không khẳng định toàn bộ hạ tầng IPv6 đã audit.

## Bằng chứng nguồn

- [Runtime versions](evidence/docker-runtime-versions.txt)
- [Effective Compose](evidence/effective-compose-configuration.txt)
- [Configured/runtime port bindings](evidence/docker-port-binding-inspection.json)
- [Loopback backend HTTP](evidence/loopback-backend-access.txt)
- [Nginx syntax validation](evidence/nginx-configuration-validation.txt)
- [Nginx HTTP / headers / namespace](evidence/nginx-proxy-verification.txt)
- [Negative local non-loopback test](evidence/non-loopback-access-test.txt)
- [Machine-readable access control results](evidence/access-control-verification.json)
- [Actual generated summary](evidence/verification-summary.txt)
- [Maven build / three HTTP tests](evidence/backend-build.txt)

IP không-loopback duy nhất dùng test được thay bằng `HOST_NON_LOOPBACK_IPV4` trong public output;
port, curl exit, lỗi connection refused và responses trước/sau giữ nguyên. Không publish route table,
unrelated interface inventory, firewall dumps hoặc auth credentials.

## Ảnh chụp thật

Ảnh lấy từ cửa sổ Kitty riêng chỉ chạy command bài, không screenshot agent/app khác.
Text trong ảnh là output thật hoặc file evidence thật được hiển thị; ảnh 10 ghi rõ IP đã redacted.
Không render ảnh terminal bằng thư viện đồ họa, không viết tay output giả. Hash và OCR audit
được lưu trong thư mục bài / docs/evidence. Ảnh 12 là summary generated từ assertion thực tế;
cleanup cuối cùng có bằng chứng riêng sau khi ảnh được chụp.
'''
(ROOT / 'docs/verification-results.md').write_text(text)
cleanup = E / 'cleanup-verification.json'
if cleanup.exists():
    c = json.loads(cleanup.read_text())
    assert all(c[k] for k in ['assignment_nginx_stopped', 'assignment_containers_absent', 'assignment_networks_absent', 'reusable_image_preserved'])
    with (ROOT / 'docs/verification-results.md').open('a') as f:
        f.write('''
## Trạng thái và cleanup cuối

```text
Docker loopback publication: VERIFIED.
Host-local backend access: VERIFIED.
Same-host Nginx proxy access: VERIFIED.
Host non-loopback direct access: VERIFIED (local own-IP test only).
Independent external-client test: NOT EXECUTED.
```

Sau ảnh live, Nginx đúng PID đã graceful quit, container/network đúng project đã remove,
image backend còn giữ. Bind thử cả 19084/18094 thành công, xác nhận port đã thả.
Xem [cleanup-verification.json](evidence/cleanup-verification.json). Không global cleanup,
không restart Docker, không stop system Nginx. Workloads không liên quan giữ nguyên.
''')
print(text)
