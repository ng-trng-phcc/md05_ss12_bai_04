# Ghi chú nghiên cứu và nguồn kế thừa

Ngày tra cứu: **27-12-2026** (ngày địa phương UTC+07). Tài liệu web là bản hiện hành tại lúc đọc;
không suy diễn rằng mọi Engine cũ có cùng hành vi. Bằng chứng phiên bản nằm tại
[`evidence/docker-runtime-versions.txt`](evidence/docker-runtime-versions.txt).

## Nguồn ổn định đã kiểm tra

| Nguồn | Commit đã đọc | Tái sử dụng / quyết định |
|---|---|---|
| [SS10 E04](https://github.com/ng-trng-phcc/md05_ss10_bai_04) | `48a18d4a22ab1994d51fafe08de07abf7ea20a5c` | Chỉ đọc README và hướng dẫn firewall: UFW, DNAT, FORWARD, DOCKER-USER, conntrack original destination. Không triển khai/copy script firewall, không kết nối hoặc sửa VM. |
| [SS12 E02](https://github.com/ng-trng-phcc/md05_ss12_bai_02) | `d67df2d2365dd86b30977b228adae826ff154b68` | `git archive` đúng commit: Maven POM, Dockerfile, .dockerignore, application.properties, lớp khởi động Spring Boot. App cũ 1.0.0, Spring Boot 3.5.16, Java 21; độc lập DB nhưng endpoint export có delay và bind loopback nội bộ. |
| [SS12 E03](https://github.com/ng-trng-phcc/md05_ss12_bai_03) | `f9207a0a4e0f98495df87e41786c1d628e306f78` | Đọc snapshot clean: proxy headers, kiểm tra `nginx -t`, headers phòng vệ và quy trình ảnh Kitty. Không sao chép chứng cứ cũ. Topology container cũ không được dùng thay cho native same-host. |

Working tree E02/E03 đều clean trước và sau snapshot. Không copy `target`, `.runtime`,
certificates, credentials hoặc Git history. SS11/SS18 không cần dùng vì E02 đã có nền Spring Boot
phù hợp. Không chờ agent khác. App bài này **1.0.0**, artifact `loopback-security-lab`,
service `ss12-bai04-backend`. Giữ tên package/lớp khởi động kế thừa, bỏ workload export chờ lâu,
thêm health/products/request-info và ba test. Đổi `server.address` thành **0.0.0.0 bên trong container**;
giới hạn publication ở host chứ không nhầm hai namespace loopback.

Dockerfile được điều chỉnh để Maven build/test trên host Java 21 trước, sau đó chỉ COPY JAR
vào runtime image. JAR không được commit. Điều này tránh thêm Maven builder container và
cho phép ghi lại kết quả test thật. Image nền `eclipse-temurin:21.0.8_9-jre-alpine`, digest đã pull:
`sha256:990397e0495ac088ab6ee3d949a2e97b715a134d8b96c561c5d130b3786a489d`.
Đây là phiên bản Java kế thừa cho lab, **không phải khuyến nghị dùng bản JRE cũ cho production**.

## Môi trường và quyết định fallback

- openSUSE Tumbleweed 20261120; Docker client/server **29.9.2-ce**, Compose **5.8.0**.
- Context tên `default` không đổi; default system socket không tồn tại. Dùng biến `DOCKER_HOST`
  chỉ trong tiến trình bài để truy cập Unix socket rootless có sẵn của user. Không tạo/restart daemon.
- RootlessKit **3.3.0**, network driver **slirp4netns**, version **1.3.4**, port driver **builtin**.
  Docker báo firewall backend iptables **trong môi trường rootless**; không coi đó là bằng chứng
  packet qua iptables INPUT/FORWARD của host vật lý.
- Cổng 8080 đã có dịch vụ không thuộc bài → không dừng dịch vụ; backend lab dùng **19084**,
  Nginx lab **18094**, cả hai listener chỉ IPv4 loopback. Exact answer 8080 vẫn giữ nguyên trong reference.
- Không có native Nginx trong PATH hay package cài sẵn. Extract Nginx **1.30.9** và musl/libraries
  từ image `nginx:1.30.9-alpine` có sẵn bằng container **chỉ create, không start**, rồi xóa đúng container
  extract. Chạy loader/binary như tiến trình user bình thường; **không chroot, không unshare,
  không `network_mode: host`**. Kiểm tra inode `/proc/PID/ns/net` bằng namespace của verifier host.
  Binary/libraries chỉ ở `.runtime/`, không phát hành lại. Script tái tạo được cung cấp.
  Nginx image digest: `sha256:83cc137be6094da4a311e2882a048eb15d463ff06250f4c05dd611d27468bdce`.
  Config OpenSSL cũng lấy từ cùng image để tránh syntax policy distro không tương thích; early
  log được đặt bằng CLI `-e` vào private prefix. Xem lịch sử compatibility fix ở báo cáo Nginx.
- Docker báo không hỗ trợ memory/cpu cgroup limits dù driver systemd/v2. Không sửa delegation,
  không thêm Compose limits không dùng được. JVM `-Xmx192m`, metaspace 128m, processor count 2;
  Tomcat thread/connection bounds và dữ liệu nhỏ là **application bounds**, không phải hard limit
  cho RSS/CPU của container do kernel cưỡng chế. Maven cũng là workload build ngắn, không stress test.
- Preflight còn hơn 7 GiB bộ nhớ available và hơn 300 GiB đĩa trống; không cần dọn shared images.

## Nguồn chính thức và kết luận áp dụng

1. [Docker port publishing](https://docs.docker.com/engine/network/port-publishing/)
   - Container port và published host port khác nhau. `-p 8080:80` thường publish trên mọi địa chỉ
     host phù hợp; có thể gồm IPv6 khi không chỉ định IP, tùy bridge/proxy/cấu hình.
   - `127.0.0.1:8080:8080` chọn IPv4 loopback rõ ràng. Không tự động yêu cầu thêm `[::]`.
   - Engine **trước 28.0.0** có cảnh báo cùng L2 có thể truy cập localhost-published ports.
     Engine thực tế **29.9.2-ce > 28.0.0**; không dùng cảnh báo đó để bảo đảm mọi cấu hình đều an toàn.
   - Direct-routing, gateway modes `routed`/`nat-unprotected` và trusted interfaces có thể mở
     đường truy cập container IP khác publication. Lab không bật các tùy chọn đó.
2. [Packet filtering/firewalls](https://docs.docker.com/engine/network/packet-filtering-firewalls/)
   - Docker bridge có rule NAT/PAT/masquerade và filtering. DNAT/forward có thể đi khác host INPUT,
     khiến UFW deny host-port chưa đủ trong tình huống rootful truyền thống.
   - Không kết luận “Docker luôn vượt mọi firewall”. Không tắt quản lý firewall (`iptables: false`).
3. [Compose services / ports URL đề bài](https://docs.docker.com/reference/compose-file/services/#ports)
   và [workload specification / ports](https://docs.docker.com/reference/compose-file/workload-spec/#ports)
   - Tài liệu hiện hành chuyển phần ports sang workload spec. Short form `[IP:]HOST:CONTAINER[/PROTO]`;
     protocol mặc định TCP. Luôn quote chuỗi để tránh YAML diễn giải không mong muốn.
   - Long form `target`, `published` (string), `host_ip`, `protocol` tương đương; được kiểm tra thật bằng
     Compose 5.8.0 `config -q` với [`reference/docker-compose-long.yml`](reference/docker-compose-long.yml).
   - Top-level `version` obsolete trong Compose hiện đại; giữ ở nguyên mẫu bài, bỏ ở file executable.
4. [Docker networking](https://docs.docker.com/engine/network/)
   - User-defined bridge hỗ trợ DNS service name và kết nối giữa container cùng mạng.
     `expose`/Dockerfile EXPOSE không phải ACL, không thay firewall.
5. [Rootless overview](https://docs.docker.com/engine/security/rootless/),
   [tips/config/resource limits](https://docs.docker.com/engine/security/rootless/tips/),
   [rootless networking troubleshooting](https://docs.docker.com/engine/security/rootless/troubleshoot/)
   - Daemon/container ở user namespace; RootlessKit/slirp networking khác rootful host bridge.
     Container host mode không mặc nhiên là network namespace vật lý của workstation.
  - Giới hạn cgroup cần delegation thực sự; không dựa chỉ vào tên driver để khẳng định hard limit.
  - Tài liệu hiện hành ghi host networking bị namespaced trong RootlessKit **đến trước Engine 29.5**;
    từ 29.5 có thay đổi hỗ trợ host namespace. Không lặp lại hạn chế lịch sử như kết luận cho mọi bản.
    Lab **không dùng/thử host-mode container**, mà chứng minh trực tiếp namespace của tiến trình native.
  - RootlessKit >=3.0 có source-IP propagation khi tắt userland-proxy theo tài liệu; runtime này báo
    userland-proxy=true. Không sửa nó, không suy luận remote client IP thật từ địa chỉ peer container.
6. [Nginx proxy module](https://nginx.org/en/docs/http/ngx_http_proxy_module.html)
   - `proxy_pass http://127.0.0.1:19084` không có URI suffix giữ request URI.
     `proxy_set_header` truyền Host, X-Real-IP, X-Forwarded-For, X-Forwarded-Proto.
   - Đặt `proxy_http_version 1.1` tường minh, không phụ thuộc default khác nhau theo phiên bản.
7. [Ubuntu firewall](https://documentation.ubuntu.com/server/how-to/security/firewalls/)
   - UFW là giao diện quản lý firewall IPv4/IPv6 trên host, không phải lớp cô lập riêng của Docker.
     Chỉ đọc; không cài UFW trên openSUSE để giả lập Ubuntu.
8. [Docker iptables](https://docs.docker.com/engine/network/firewall-iptables/),
   [Docker nftables](https://docs.docker.com/engine/network/firewall-nftables/)
   - DOCKER-USER phù hợp rootful iptables; DNAT đã xảy ra, conntrack original dst có thể cần thiết.
   - Native nftables backend được giới thiệu experimental từ Docker 29.0.0; không có DOCKER-USER
     tương đương tự động. Quy tắc riêng dùng table/base chain/hooks/priorities phù hợp, không sửa
     table do Docker sở hữu. Không chuyển backend hoặc áp dụng rule trong bài này.

## Phạm vi chứng minh

Kết quả runtime nằm ở [`verification-results.md`](verification-results.md), không lấy expected
values làm actual. Không chạy wildcard baseline trên workstation. Không có independent external
client với positive control được dùng; test own non-loopback IP **không phải** Internet/LAN peer test.
Không thu thập/publish full host route, firewall dumps hay inventory hạ tầng khác. IP duy nhất đã
test được thay bằng `HOST_NON_LOOPBACK_IPV4`, giữ nguyên cổng, curl exit và HTTP outcomes.
