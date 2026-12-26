# MD05 · SS12 · Bài 04 — Docker Port Binding, UFW và Nginx

## Đáp án trực tiếp của bài tập

```yaml
version: '3'

services:
  backend:
    image: my-spring-boot-app:latest

    ports:
      - "127.0.0.1:8080:8080"
```

Thay đổi thiết yếu:

```diff
- "8080:8080"
+ "127.0.0.1:8080:8080"
```

Khi chỉ định **127.0.0.1** trong port mapping, Docker publish cổng backend qua địa chỉ loopback
của host thay vì các interface ngoài thông thường. Nginx chạy **cùng network namespace host**
có thể kết nối backend qua `http://127.0.0.1:8080`, trong khi truy cập trực tiếp qua interface
ngoài của host được hạn chế, tùy phiên bản Docker và cấu hình mạng thực tế.
Loopback binding không thay authentication/authorization, không ngăn mọi local process hoặc đường
container-network/direct-routing được phép khác.

Mapping gốc hợp lệ YAML nhưng có vấn đề bảo mật/deployment. `version: '3'` giữ trong
[nguyên bản](docs/legacy/docker-compose.yml) và [đáp án chính xác](docs/reference/docker-compose.yml)
để bám đề; Compose hiện đại xem field version obsolete nên [file executable](docker-compose.yml) bỏ nó.

## Kết quả thực thi trên openSUSE

- Docker Engine **29.9.2-ce**, Compose **5.8.0**, **rootless** RootlessKit/slirp4netns.
- Spring Boot **3.5.16**, Java **21**, app **1.0.0**, không database/external application dependency.
- Host 8080 có dịch vụ không thuộc bài → lab dùng **127.0.0.1:19084 → container:8080**;
  không dừng dịch vụ cũ. Reference coursework vẫn dùng 8080 chính xác.
- Actual Docker configured/runtime binding: **127.0.0.1:19084**, không wildcard/IPv6 publication khác.
- Direct loopback health/products: **HTTP 200**, đúng service **ss12-bai04-backend**.
- Nginx native user process cùng host namespace: **HTTP 200** qua **127.0.0.1:18094**;
  upstream thật **127.0.0.1:19084**, health JSON bằng direct response, forwarded headers đúng.
- Test host → own non-loopback IPv4:19084: **curl exit 7 / connection refused**.
  Health trước/sau **HTTP 200**, container **healthy**, Nginx sau test **HTTP 200**.
- Independent external-client test: **NOT EXECUTED**; không claim LAN peer/Internet testing.
- Không thay UFW/iptables/nftables, SS10 firewall, daemon config, system Nginx hoặc shared containers.

Xem [ma trận actual/expected và giới hạn](docs/verification-results.md),
[JSON gốc](docs/evidence/access-control-verification.json) và
[summary generated](docs/evidence/verification-summary.txt). Ngày địa phương 27-12-2026;
timestamps evidence dùng UTC có thể vẫn là 26-12-2026.

## Vì sao liên quan đến UFW?

UFW là frontend quản lý host firewall. Trên rootful Docker bridge với iptables truyền thống,
Docker có thể DNAT traffic đến container trước routing, đưa gói qua FORWARD/Docker rules thay vì
host INPUT thông thường. Vì vậy UFW deny host-port một mình có thể chưa đủ.
**Không nói Docker luôn vượt mọi firewall**: phụ thuộc Engine, backend iptables/nftables,
rootless/rootful, rules, IPv4/IPv6 và routing. Rootless lab này không tái hiện nguyên đường
UFW/iptables của VM Ubuntu SS10.

```text
Rootful conceptual risk:
External client → Host interface → Docker NAT/DNAT → Forwarding rules → Container:8080

Actual safe lab:
Host curl → native Nginx 127.0.0.1:18094 → host 127.0.0.1:19084
                                                  ↓ Docker rootless mapping
                                          Spring Boot 0.0.0.0:8080
Host curl → own non-loopback IPv4:19084 → Connection refused
```

Engine <28.0.0 có cảnh báo localhost publication reachable từ same-L2 trong một số điều kiện;
bản thực tế mới hơn nhưng không phải bảo đảm cho mọi network option. `expose` không phải firewall;
container cùng bridge có thể giao tiếp qua cổng app, dù không publish host port.

## Tái tạo

Yêu cầu: authorized Docker rootless đang chạy, Compose, Java 21/Maven, Python 3, curl, ip/ss;
host ports **19084** và **18094** trống. Không cần sudo. Không chạy wildcard baseline.

```bash
cp .env.example .env
# Lab được kiểm thử dùng backend 19084 vì 8080 bận:
sed -i 's/BACKEND_HOST_PORT=8080/BACKEND_HOST_PORT=19084/' .env
export DOCKER_HOST="unix:///run/user/$(id -u)/docker.sock"

# Optional validator unit tests (synthetic fixtures, not runtime evidence):
python3 scripts/test-port-binding.py

# Full actual workflow: Maven build/tests, Compose config/build/up, inspect, HTTP,
# native Nginx validate/start, local negative test, health checks, cleanup by default:
bash scripts/verify-docker-loopback-security.sh
```

Scripts cố ý khóa vào port đã audit **19084/18094**, project **rikkei-ss12-bai04**, đúng container;
không tự chọn cổng hoặc tác động project khác. Nếu đổi port, phải cập nhật `.env`, Nginx lab,
assertions và docs đồng bộ rồi test lại. Default canonical Compose độc lập vẫn là backend 8080.

Build/start thủ công đúng bài:

```bash
mvn -B -f backend/pom.xml clean verify
docker compose -p rikkei-ss12-bai04 config -q
docker compose -p rikkei-ss12-bai04 up -d --build --no-deps backend
docker port rikkei-ss12-bai04-backend
curl --noproxy '*' -fsS --max-time 5 http://127.0.0.1:19084/api/health
bash scripts/start-nginx-lab.sh
curl --noproxy '*' -i --max-time 5 -H 'Host: api.example.test' http://127.0.0.1:18094/api/health

# Chỉ cleanup đúng bài, không global prune / không restart daemon:
bash scripts/verify-docker-loopback-security.sh --cleanup-only
```

Không có Nginx native trong PATH thì helper extract binary/libraries từ image Nginx
**1.30.9-alpine** vào `.runtime`, chạy như **native unprivileged host process**, không container host-mode.
Xác nhận `/proc/PID/ns/net` bằng host netns. `--keep-running` chỉ dùng khi cần ảnh live;
phải chạy cleanup sau đó. Verifier trả nonzero nếu assertion bắt buộc thất bại và cố cleanup đúng scope.

Application listen `0.0.0.0:8080` trong container; host publication mới là `127.0.0.1`.
Hai địa chỉ loopback ở hai namespace khác nhau. Không giới hạn cgroup giả: runtime báo unsupported;
JVM heap/thread bounds chỉ là giới hạn ứng dụng, không phải kernel RSS/CPU enforcement.

Thay port mapping thường cần recreate affected container, không chỉ restart:

```bash
docker compose -p rikkei-ss12-bai04 up -d --no-deps backend
# Nếu cần:
docker compose -p rikkei-ss12-bai04 up -d --no-deps --force-recreate backend
```

Có thể gián đoạn ngắn của single backend; không hứa zero downtime. Nginx production reference
ở [app.conf](nginx/reference/app.conf), không cài vào `/etc/nginx`; production cần HTTPS,
authentication, authorization và chính sách gateway. Không tắt Docker firewall management.

## Tài liệu kỹ thuật

- [Research, phiên bản, source SHAs, fallback](docs/research-notes.md)
- [Docker/UFW, iptables/nftables, alternatives](docs/docker-ufw-security-analysis.md)
- [Architecture, namespace, recreate và giới hạn](docs/loopback-port-binding-architecture.md)
- [Nginx integration và production reference](docs/nginx-integration-report.md)
- [Kết quả và ma trận kiểm chứng](docs/verification-results.md)
- [Lệnh đã chạy](homework/session_12/exercise_04/linux_commands.txt)
- [Cleanup verified](docs/evidence/cleanup-verification.json)
- [SHA-256 ảnh](homework/session_12/exercise_04/screenshots.sha256)

GitHub Release `ss12-bai-04` đính kèm 31 tài sản bắt buộc và báo cáo audit publication bổ sung.
`linux_commands.txt` trong Release bổ sung transcript sau commit (push/release/download verification);
bản trong Git dừng trước commit để không tạo vòng lặp “commit chứa chính hash/log upload của nó”.
Mọi khác biệt là append-only command history, không sửa kết quả kỹ thuật. Post-publication audit
được lưu ở Release cùng tag của final submitted commit.

## Ảnh bằng chứng thật

### Original và corrected mapping
![Original configuration, not deployed](homework/session_12/exercise_04/01_original_docker_port_mapping.png)
![Corrected loopback mapping and actual lab port](homework/session_12/exercise_04/02_corrected_loopback_port_mapping.png)

### Compose và container thật
![Compose validation](homework/session_12/exercise_04/03_docker_compose_configuration_valid.png)
![Backend running](homework/session_12/exercise_04/04_backend_container_running.png)

### Primary: Docker loopback binding và direct access
![Actual Docker loopback binding](homework/session_12/exercise_04/05_docker_loopback_binding_verified.png)
![Actual localhost HTTP success](homework/session_12/exercise_04/06_backend_localhost_access_success.png)

### Same-host Nginx
![Actual Nginx config and namespace](homework/session_12/exercise_04/07_nginx_same_host_proxy_configuration.png)
![Actual Nginx syntax test](homework/session_12/exercise_04/08_nginx_configuration_validation_success.png)
![Actual Nginx proxy HTTP 200](homework/session_12/exercise_04/09_nginx_backend_proxy_http_200.png)

### Negative access test và final summary
![Actual recorded local non-loopback failure, host IP redacted](homework/session_12/exercise_04/10_non_loopback_backend_access_blocked.png)
![Backend still healthy](homework/session_12/exercise_04/11_backend_remains_healthy_after_negative_test.png)
![Actual generated runtime verification summary](homework/session_12/exercise_04/12_docker_port_security_verification_passed.png)
