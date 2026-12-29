# Chặng A: Định hướng (bản nháp chờ duyệt)

Ngày tra cứu: 2026-12-29.

## 1. Phạm vi

**Sản phẩm:** một agent tối giản, mở rộng được, theo concept của Pax và pi, để làm bot cho repository.

| | |
| --- | --- |
| Người dùng | Cộng đồng |
| Thứ tự làm | review → triage → sửa bug |
| Model | Được gửi code tới model bên ngoài |
| Lý do tự xây | Tự host và GitLab; code kiểm soát quy trình; để học; muốn có một agent tối giản của riêng mình |

**Concept (đề xuất):**
- Lõi nhỏ. Mọi workflow và forge là phần mở rộng.
- Thêm workflow mới không phải sửa lõi.
- Chạy được không cần giao diện (CI), và gọi được từ code.
- Thứ tự và kiểm chứng do code ép, không nhờ prompt. Đây là điểm ta thêm vào so với một agent tối giản thông thường.

**Không làm (đề xuất):** dịch vụ SaaS, dashboard web, TUI riêng, tự merge, tự chạy model.

## 2. Có cần tự xây không?

### Công cụ sẵn có

| Công cụ | License | Forge | Làm được | Nguồn |
| --- | --- | --- | --- | --- |
| [PR-Agent](https://github.com/The-PR-Agent/pr-agent) | MIT | GitHub, GitLab, Bitbucket, Azure, Gitea; có self-hosted | Review; tìm issue tương tự | đã đọc trang gốc |
| [open-code-review](https://github.com/alibaba/open-code-review) | Apache 2.0 | GitHub Actions, GitLab CI, Gerrit... | Review; README nói code (không phải model) đảm bảo việc chọn file và độ phủ | đã đọc trang gốc |
| [Kodus](https://github.com/kodustech/kodus-ai) | AGPL-3.0 và license enterprise | 5 forge, có GitLab tự host | Review | đã đọc trang gốc |
| [OpenHands](https://github.com/OpenHands/OpenHands) | MIT | GitHub và tích hợp khác | Agent đa dụng; issue → MR trên GitLab | GitLab mới thấy qua kết quả tìm kiếm |
| [GitHub Agentic Workflows](https://github.com/github/gh-aw) | MIT | Chỉ GitHub | Khung cho review, triage; ghi qua bước kiểm tra riêng | đã đọc trang gốc |
| [Claude Code GitLab CI](https://code.claude.com/docs/en/gitlab-ci-cd) | không ghi | GitLab (beta) | Sửa bug, tạo MR | đã đọc trang gốc |
| GitLab Duo | trả phí | GitLab | Review và hơn nữa | chỉ có nguồn bên thứ ba |

### Hai agent làm mẫu

| | [pi](https://github.com/badlogic/pi-mono) | Pax |
| --- | --- | --- |
| Ngôn ngữ | TypeScript | Python, trên Pydantic AI |
| Ý chính | Lõi nhỏ, cố ý bỏ sub-agent và plan mode | Ghép từ các "capability" (tool, chỉ dẫn, hook) |
| Mở rộng | Extension đăng ký tool, lệnh, sự kiện | Plugin và capability |
| Không giao diện | print/JSON, RPC, SDK | `pax -p`, gọi `agent.run()` |

Extension của pi chạy với toàn quyền hệ thống. Bot chạy trên repo của người lạ thì không nên để vậy.

### Kết luận đề xuất: đi tiếp, nhưng chỉnh mục tiêu

- **Review riêng lẻ đã đông.** "Tự host và GitLab" không phải điểm khác biệt, vì PR-Agent và Kodus đã có.
- **Nếu chỉ cần một bot review tốt** thì nên dùng công cụ sẵn có.
- **Đáng tự xây vì** bạn muốn học và muốn một lõi nhỏ, nơi review, triage, sửa bug chỉ là phần mở rộng, có cổng kiểm chứng trước mọi tác động ra ngoài. Trong các trang đã đọc, mình chưa thấy công cụ nào nói rõ có đủ tổ hợp này. Điều đó không có nghĩa là không có.
- **Vì làm cho cộng đồng**, nên đặt mục tiêu "dễ hiểu, dễ mở rộng", không đặt mục tiêu "tìm lỗi giỏi hơn PR-Agent".

**Thành công (đề xuất):** người ngoài viết được một extension mới chỉ bằng tài liệu, không sửa lõi.

**Dừng hoặc đổi hướng nếu:** làm xong review mà thêm triage vẫn phải sửa lõi nhiều; hoặc một công cụ trong bảng đã cho cắm workflow có cổng kiểm chứng.

## Chưa biết

- Không đọc được docs.gitlab.com, docs.openhands.dev và pydantic.dev (môi trường này không truy cập được).
- Chưa cài thử công cụ nào. Bảng trên dựa vào lời tự mô tả của họ.

## Để chặng B quyết

1. Tự viết vòng lặp agent, hay dùng thư viện (ví dụ Pydantic AI) và chỉ viết lõi quy trình?
2. Python (gần Pax) hay TypeScript (gần pi)?
