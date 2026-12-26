# Kiến trúc loopback port binding

## Đáp án nguyên bản

```yaml
version: '3'

services:
  backend:
    image: my-spring-boot-app:latest

    ports:
      - "127.0.0.1:8080:8080"
```

`127.0.0.1` là **địa chỉ bind host**, 8080 thứ nhất là **published host port**, 8080 cuối là
**destination container port**. `version` giữ cho fidelity; modern Compose xem obsolete,
file executable bỏ field này. Bản gốc không sai cú pháp YAML.

## Topology mục tiêu và topology lab

```text
Production-style external client → HTTPS gateway/Nginx (same physical host netns)
                                      ↓
                              127.0.0.1:8080
                                      ↓ Docker publication
                              Spring Boot container:8080

External client → HOST_NON_LOOPBACK_IP:8080 → not intentionally published there
```

```text
Actual local curl → native unprivileged Nginx 127.0.0.1:18094
                                      ↓ proxy_pass
                         physical-host 127.0.0.1:19084
                                      ↓ RootlessKit publication
                         isolated project bridge → Spring Boot 0.0.0.0:8080

Actual local curl → host's own non-loopback IPv4:19084 → failed connection
Actual local curl → 127.0.0.1:19084                  → HTTP 200
```

Lab không mở Nginx ra LAN/Internet. Sơ đồ production là kiến trúc tham khảo, không phải claim đã
test external client. Port 19084 tránh dịch vụ có sẵn ở 8080. Project **rikkei-ss12-bai04**,
container **rikkei-ss12-bai04-backend**, image **rikkei-ss12-bai04-backend:1.0.0**, bridge/network
riêng do Compose tạo. Không thay config daemon/context toàn cục.

## Hai loopback khác nhau

Ứng dụng bind `0.0.0.0:8080` **bên trong container** để Docker forwarding tới interface container
có thể kết nối. Nếu app chỉ listen container `127.0.0.1`, published port có thể không tới được.
Host `127.0.0.1:19084` và container `127.0.0.1:8080` thuộc namespace khác nhau.

Nginx chạy trực tiếp dưới user host, private prefix/PID/log/temp. `/proc/PID/ns/net` được so sánh
với verifier host trước khi xác nhận same-host. Không nhầm `127.0.0.1` trong container Nginx
thông thường hoặc rootless `network_mode: host` với loopback workstation.

## Thay mapping cần recreate container

```bash
docker compose -p rikkei-ss12-bai04 up -d --no-deps backend
# Khi cần buộc recreate đúng service:
docker compose -p rikkei-ss12-bai04 up -d --no-deps --force-recreate backend
```

Docker áp dụng publication lúc tạo container. `docker restart` đơn thuần không triển khai
Compose port mapping mới. Recreate một backend có thể gián đoạn ngắn; không hứa zero downtime.
Không giống graceful Nginx reload. Lab khởi tạo thẳng mapping đã sửa, không chạy baseline wildcard.

## Giới hạn an toàn

Loopback publication giảm bề mặt tiếp cận trực tiếp qua địa chỉ ngoài của host; không chứng minh
mọi đường container-IP, local processes, compromised proxy hoặc routing đặc biệt đều bị chặn.
Engine <28.0.0 có cảnh báo cùng L2. Cần kiểm tra IPv6/publication/network options theo phiên bản.
Production cần HTTPS, authentication, authorization, trusted proxy policy, patching và logs phù hợp.
Header quan sát ở request-info không phải danh tính được xác thực; lab không parse chúng thành principal.
