# Chặng B: Giải pháp (bản nháp chờ duyệt)

Ngày: 2026-12-29. Đã chốt từ chặng A: lõi quy trình mở rộng được, dùng Pax, theo triết lý của Pax và pi.

## 1. Thử nhỏ trên Pax 1.1.0

Model giả, HOME riêng, không tốn tiền.

| Phép thử | Kết quả | Hệ quả |
| --- | --- | --- |
| Plugin thêm tool, chạy bằng `pax -p` với `--agent` của mình | Chạy được | Pax làm host cho extension được |
| `pax -p "/lệnh"` | Lệnh **không chạy**; model nhận nguyên văn chuỗi | CI không dựa vào slash command |
| Repo lạ khai plugin trong `.pax/settings.json` | Code của plugin **không chạy** | Cơ chế trust chặn được |
| Agent mặc định của Pax, `-p`, trong thư mục chưa tin cậy | **Vẫn ghi được file** | Bot không bao giờ dùng agent mặc định |
| `.pax/settings.json` sai định dạng | Pax thoát mã 2 | Một PR có thể làm hỏng CI nếu bot chạy Pax trong repo đó |

## 2. Ba phương án

| | Mô tả | Đánh giá |
| --- | --- | --- |
| 1. Tất cả nằm trong Pax | Workflow là lệnh; CI gọi `pax -p` | **Loại.** Lệnh không chạy, thứ tự chỉ còn dựa vào prompt |
| 2. Lõi riêng, Pax là một host | Lõi chạy quy trình bằng code; CI gọi lõi; người dùng tương tác qua Pax | **Chọn** |
| 3. Tự viết cả host | Không dùng Pax | **Loại.** Trái quyết định của bạn, và phải viết lại phần Pax đã có |

## 3. Kiến trúc chọn

```
   CI / webhook                 Người dùng
        |                           |
   runner của mình               Pax TUI
        \                          /
         v                        v
   +-------------- Extension (dạng Pax plugin) -------------+
   |  workflow: review | triage | fix | của cộng đồng       |
   +--------------------------|-----------------------------+
                              v
                Lõi: step -> gate -> effect
                journal, khóa, ngân sách
                  |          |          |
                Model     Sandbox     Forge (GitHub | GitLab | memory)
```

**Lõi** chỉ biết sáu khái niệm:

| Khái niệm | Nghĩa |
| --- | --- |
| Workflow | Danh sách step, khai báo bằng code |
| Step | Một hàm hoặc một lượt agent, khai rõ quyền cần có |
| Gate | `pass`, `fail`, `unknown`; `unknown` không bao giờ là `pass` |
| Effect | Tác động ra ngoài, có key; chỉ chạy được khi gate đã `pass` |
| Journal | Ghi lại những gì đã làm để chạy lại an toàn |
| Budget | Giới hạn số lần, tiền, thời gian |

**Triết lý giữ lại**

| Từ | Điều lấy |
| --- | --- |
| Pax | Extension là plugin; ghép từ capability; dùng lại đồ có sẵn trước khi tự viết |
| pi | Lõi nhỏ; cố ý không làm; extension dễ viết |
| Khác cả hai | Thứ tự do code ép; extension do người vận hành cài, không bao giờ nạp từ repo đang xét |

**Ranh giới tin cậy:** vùng đọc và suy nghĩ không có token forge. Chỉ bước effect có token. Code lạ chỉ chạy trong sandbox. Nội dung repo, issue, PR là dữ liệu, không phải chỉ dẫn.

**Người duyệt:** đăng comment không cần duyệt. Sửa bug chỉ mở PR nháp, người merge.

## 4. Thử kiến trúc trên giấy

| Workflow | Step | Gate | Effect | Lõi cần thêm |
| --- | --- | --- | --- | --- |
| review | tìm → kiểm chứng ở ngữ cảnh mới | lỗi nằm trong diff và được xác nhận | comment | không |
| triage | đọc issue → tìm trùng → tìm code | code và issue được dẫn có thật | comment | không |
| fix | tái hiện → vá → test → review | test fail trước, pass sau | PR nháp | sandbox ghi được, chờ và tiếp tục, job con |

Hai forge chỉ khác ở phần Forge. Phần này **chưa kiểm** với tài liệu API.

## 5. Giả định phải kiểm đầu tiên khi build

1. Runner của mình đọc được workflow từ class Pax plugin mà không cần dựng cả Pax.
2. `triage` thêm vào không phải sửa lõi.
3. Khi mỗi job CI là một máy mới, key trong comment cộng cơ chế concurrency của CI đủ để không đăng trùng.
4. Phần lưu bền và ngân sách có sẵn trong Harness thay được Journal, Budget tự viết.

## Cái giá và khi nào xem lại

- Pax ghim cứng `pydantic-ai-slim==2.85.0` và kéo theo hơn 100 gói, khoảng 300 MB.
- Xem lại nếu giả định 1 sai, hoặc người dùng cộng đồng thấy bản cài quá nặng. Khi đó lõi phụ thuộc Pydantic AI, còn Pax thành gói tùy chọn.
