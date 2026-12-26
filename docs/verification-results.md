# Kết quả kiểm chứng thực tế

Thời điểm đo: **2026-12-26T21:29:16.208673+00:00** (UTC; ngày địa phương 27-12-2026).
Engine **29.9.2-ce**, mode **rootless**, Compose **5.8.0**, backend **1.0.0**.
Mọi giá trị actual bên dưới được sinh từ JSON của lần thực thi thật, không điền từ expected.

| Verification | Expected result | Actual result |
|---|---|---|
| Original coursework port mapping | Wildcard publication | Configuration analysis only: 8080:8080; NOT DEPLOYED |
| Corrected port mapping | Explicit loopback | Runtime: 127.0.0.1:19084:8080 |
| Docker host bind address | 127.0.0.1 | 127.0.0.1 |
| Direct loopback request | HTTP 200 | HTTP 200; service ss12-bai04-backend |
| Same-host Nginx proxy request | HTTP 200 | HTTP 200; same host netns=True |
| Direct non-loopback request | Cannot reach backend | Local own-IP test: curl exit 7; connection refused |
| Backend health after negative test | Operational | UP; Docker health=healthy; proxy HTTP 200 |
| Unintended IPv6 publication | Absent | Runtime ipv6_publication=False; no extra binding |
| Independent external-client test | Blocked, if executed | NOT EXECUTED: no existing independently routed authorized peer with a positive-control endpoint was used |
| Existing firewall configuration | Not modified | NONE: no host firewall mutation commands executed; no privileged firewall-dump comparison claimed |

## Chi tiết bổ sung

- Products: HTTP **200**, dữ liệu synthetic cố định.
- Forwarded header allowlist được kiểm tra thật: **True**.
- Wildcard publication: **False**; configured và runtime mappings khớp chính xác.
- Containers đang chạy trước bài vẫn chạy sau kiểm chứng: **True**.
  Không đăng danh sách container không liên quan.
- Wildcard experiment: **NOT EXECUTED: documented risk baseline only**.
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
