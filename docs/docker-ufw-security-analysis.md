# Phân tích Docker, UFW và lỗi publish port

## Vấn đề gốc là cấu hình bảo mật, không phải lỗi YAML

```yaml
ports:
  - "8080:8080"
```

Mapping hợp lệ này không có host IP. Theo mặc định thông thường, Docker publish cổng container
qua các địa chỉ host áp dụng, thường `0.0.0.0` và có thể `[::]`, thay vì chỉ loopback. Reachability
cuối cùng còn phụ thuộc firewall, routing, bridge options, daemon defaults và cấu hình IPv6.
Baseline được giữ trong [`legacy/docker-compose.yml`](legacy/docker-compose.yml), **không chạy**.

## Rootful bridge + iptables: vì sao UFW deny có thể chưa đủ?

UFW là giao diện quản lý firewall host. Docker có thể độc lập tạo NAT, port forwarding,
masquerade và filter rules. Luồng khái niệm:

```text
External client
  → Host network interface
  → Docker NAT / DNAT published-host-port → container-IP:8080
  → Routing decision / FORWARD / Docker forwarding rules
  → Backend container:8080
```

Host INPUT chỉ xử lý gói dành cho local host theo routing decision. Sau DNAT, gói đến container
có thể đi FORWARD, khác đường UFW host INPUT thông thường. Vì vậy chỉ `ufw deny 8080/tcp`
không nhất thiết chặn mọi đường vào Docker-published port. **Không** có nghĩa Docker luôn bỏ qua
mọi rule: rule forward thích hợp, upstream firewall, chính sách network và backend khác vẫn có tác dụng.

SS10 E04 đã tài liệu hóa rootful Ubuntu/iptables, UFW và chain người dùng được gọi từ DOCKER-USER,
dùng conntrack original destination để phân biệt port trước DNAT. Bài này chỉ tham khảo kiến thức,
không thay đổi triển khai đó. `iptables-nft` frontend và Docker native nftables backend không đồng nhất.

## Lab rootless không tái hiện nguyên đường packet Ubuntu rootful

Thực tế Engine 29.9.2-ce chạy rootless, RootlessKit/slirp4netns, builtin port driver. Daemon nằm trong
namespace riêng; báo `iptables` không chứng minh rule host vật lý giống VM SS10. Kết quả lab chứng minh
**bind publication và reachability**, không tuyên bố đã đo hook/netfilter UFW rootful bằng packet tracing.

## Sửa đúng yêu cầu

```diff
- "8080:8080"
+ "127.0.0.1:8080:8080"
```

Chỉ native Nginx cùng host cần backend → publish vào loopback là giải pháp nhỏ, dễ audit,
không cần thêm/chỉnh rule firewall. Loopback không phải authentication/authorization.
Local processes, container cùng bridge được phép, proxy lỗi hoặc direct-routing tới container IP
vẫn cần kiểm soát riêng. Phiên bản trước 28.0.0 có cảnh báo same-L2 localhost publication;
lab dùng bản mới hơn nhưng vẫn không hứa bảo mật tuyệt đối.

## Các cách cấu hình khác

| Cấu hình | Ý nghĩa / trường hợp phù hợp |
|---|---|
| `"8080:8080"` | Wildcard theo default áp dụng; có nguy cơ truy cập qua interface ngoài. |
| `"127.0.0.1:8080:8080"` | Đáp án chính: IPv4 host loopback, native same-host proxy. |
| Không có `ports`, chỉ `expose: ["8080"]` | Proxy/container backend chung bridge có thể dùng `http://backend:8080`; không tạo host publication. |
| Long-form `target: 8080`, `published: "8080"`, `host_ip: 127.0.0.1`, `protocol: tcp` | Tương đương short form, được Compose 5.8.0 validate. |

`expose` là mô tả cổng nội bộ, **không phải firewall rule** và không tự cấm container khác cùng
mạng truy cập các cổng mà ứng dụng đang listen. Đặt membership/network isolation riêng.

```yaml
ports:
  - target: 8080
    published: "8080"
    host_ip: 127.0.0.1
    protocol: tcp
```

IPv4 loopback không phải IPv6 loopback. Bài không publish `::`, `0.0.0.0` hoặc `[::1]`; Docker inspect
kiểm tra toàn bộ PortBindings/NetworkSettings.Ports chỉ có một mapping IPv4 mong đợi. Không chỉ dựa
vào `ss`: firewall-based publication có thể không có userspace listening socket rõ ràng.

## Firewall nâng cao chỉ là kiến trúc tùy chọn

Với rootful iptables, DOCKER-USER phù hợp để enforce ingress policy, có thể cần conntrack original
destination sau DNAT. Với native nftables không mặc nhiên có DOCKER-USER; cần table/chain/hook/priority
được thiết kế và kiểm thử riêng. Không đưa lệnh mutate copy-paste vào workflow này.
Không dùng `{"iptables": false}`: thiếu replacement policy có thể phá connectivity/masquerade và
mở các đường truy cập không mong muốn. Không flush/reload UFW, iptables, nftables hay restart daemon.

Không có lệnh thay đổi firewall host nào được thực thi. Đây là tuyên bố dựa trên phạm vi lệnh đã chạy,
**không** phải so sánh byte-for-byte toàn bộ ruleset đặc quyền; Docker tự quản lý network của project
bên trong runtime rootless khi create/remove network như bình thường.
