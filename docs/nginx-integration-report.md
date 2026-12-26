# Báo cáo tích hợp Nginx cùng host

## Runtime thực tế

Native Nginx không cài trên workstation. Dùng binary Nginx **1.30.9** và musl/shared libraries từ
image `nginx:1.30.9-alpine` có sẵn. Container extraction chỉ được create/copy/remove, không chạy
web service. Sau đó musl loader thực thi binary như tiến trình user host bình thường; không container,
chroot hoặc network namespace mới. Không yêu cầu sudo/cài package. `.runtime` không được commit.

`scripts/nginx-control.py` dùng `-p PRIVATE_PREFIX/ -c ABSOLUTE_CONFIG`, validate `-t` trước start,
`daemon off` với phiên process riêng, theo dõi PID/start ticks/cmdline/netns. Stop kiểm tra identity
trước khi gọi `-s quit` bằng đúng prefix/config; không pkill/killall, không systemctl service chung.
PID/log/temp nằm riêng. Với musl-invoked Nginx, argv master bị rewrite chỉ còn loader;
stop kiểm tra start ticks, private PID file, executable loader, mapped private Nginx binary,
cwd và netns thay vì dựa vào substring prefix trong argv bị mất. Dùng cùng UID không có nghĩa là toàn bộ host được sandbox; đây là isolation
cấu hình và lifecycle, không phải hard security sandbox cho binary Nginx.

### Vấn đề compatibility được phát hiện và sửa trong lần chạy đầu

Lần đầu `nginx -t` trả exit 0 và proxy HTTP 200 nhưng stderr có alert: early default error log
trỏ `/var/log/nginx/error.log`, và OpenSSL image đọc cấu hình crypto distro host không tương thích
(`rh-allow-sha1-signatures`). Không bỏ qua cảnh báo để nộp: helper được sửa để truyền `-e` vào
bootstrap log riêng ngay từ CLI, và dùng `OPENSSL_CONF` trỏ config mặc định từ **cùng image Nginx**.
Không sửa `/etc/ssl`, crypto policy host, daemon hay system Nginx; lab chỉ HTTP.

Cleanup lần đầu từ chối signal vì kiểm tra argv-prefix quá chặt sau Nginx rewrite argv.
Đã inspect đúng PID lưu trước, start ticks, private executable/mapped binary/netns rồi bổ sung
identity checks tương ứng (không chuyển sang broad kill). Cleanup đúng PID thành công và toàn bộ
workflow build/start/HTTP/security test được chạy lại với runtime đã sửa. Evidence và ảnh cuối
là lần chạy lại, không retouch ảnh cũ hoặc xóa alert khỏi output để giả thành công.

## Cấu hình được chạy

[`nginx/lab/nginx.conf`](../nginx/lab/nginx.conf) là main config đầy đủ: worker_processes 1,
events, http, private temp/log paths và server:

```nginx
listen 127.0.0.1:18094;
server_name api.example.test;
location / {
    proxy_pass http://127.0.0.1:19084;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

Cổng backend lab 19084 do host 8080 bận. Không proxy Docker DNS name để thay thế điều kiện
same-host published loopback. HTTP timeouts nhỏ, request body 16k, không load/stress test.
Giữ headers nosniff/DENY từ thực hành cấu hình an toàn E03; không đặt HSTS trên lab HTTP thuần.

## Chứng cứ thật

- [`nginx-configuration-validation.txt`](evidence/nginx-configuration-validation.txt): output `-t`, exit code.
- [`nginx-proxy-verification.txt`](evidence/nginx-proxy-verification.txt): HTTP response backend thật,
  equality với JSON direct, PID và so sánh network namespace.
- [`nginx-lab-logs.txt`](evidence/nginx-lab-logs.txt): upstream thật `127.0.0.1:19084`, upstream_status,
  access log tối giản không có private inventory; error log được kiểm tra.
- Endpoint `/api/verification/request-info` chỉ trả allowlist Host/X-Real-IP/X-Forwarded-*;
  không echo Authorization/Cookie hay header tùy ý. Test gửi Host api.example.test, không giả mạo XFF.
- [`verification-results.md`](verification-results.md) chứa kết quả động đã tổng hợp từ JSON,
  phân biệt config analysis và quan sát runtime.

## Production reference — không triển khai

[`nginx/reference/app.conf`](../nginx/reference/app.conf) dùng `listen 80`, api.example.com và
`proxy_pass http://127.0.0.1:8080`. Đó là snippet production-style theo đề, **không phải production
security hoàn chỉnh**. Triển khai thật thông thường cần HTTPS/certificates, authentication,
authorization, rate limits và trusted proxy/network policy.

Ví dụ native Ubuntu sau khi quản trị viên triển khai cấu hình đúng dịch vụ:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

**Chỉ minh họa, không thực thi trên workstation hoặc dịch vụ khác trong bài.** Không sửa `/etc/nginx`.
Nếu dùng topology container cùng bridge, `proxy_pass http://backend:8080` và bỏ host publication là
lựa chọn riêng; nó không tự chứng minh native same-host loopback mapping của bài này.
