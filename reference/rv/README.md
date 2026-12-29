# rv

Code review tối giản theo concept của Pax: **lõi giữ bất biến, plugin giữ hành vi**.

```sh
uv tool install .            # hoặc: pip install .
export ANTHROPIC_API_KEY=...

rv                           # thay đổi chưa commit
rv --base main               # cả nhánh, như một PR
rv --commit HEAD~2           # một commit
rv findings                  # sổ lỗi của nhánh
rv dismiss 3fa1b2c4          # bỏ qua một lỗi
rv config                    # giá trị config và nguồn của nó
```

Exit code: `0` ổn, `1` có lỗi từ mức `--fail-on` trở lên, `2` không có kết luận.

## Đọc code theo thứ tự

1. `rv/core.py`: dữ liệu, state machine, `execute()`.
2. `rv/plugins.py`: tool, reviewer, verifier, sổ lỗi.
3. `rv/config.py`: các lớp config.
4. `rv/cli.py`: tham số và cách in kết quả.
5. `tests/test_rv.py`: mỗi bất biến có ít nhất một test.

## Config

Thứ tự ưu tiên tăng dần: mặc định, `~/.config/rv/config.toml`, `.rv.toml` trong repo, `RV_MODEL`, cờ CLI.

`.rv.toml` chỉ được đặt `exclude`, `fail_on`, `max_findings`, `min_confidence`, và được đọc ở commit gốc.
Nó không đặt được `model`, `agent`, `plugins`, `disable`: một repo lạ không được chạy code trên máy bạn
hay chọn nơi gửi code của bạn đi.

## Viết plugin

```python
# my_rv.py
from rv.core import Finding, Plugin

class NoPrint(Plugin):
    """Báo print() còn sót."""
    name = "no_print"

    def find(self, run, capabilities):
        return [
            Finding(path=f.path, start=n, end=n, priority=3, title="Bỏ print()", body="Còn sót khi debug.")
            for f in run.snapshot.files
            for n, line in enumerate((run.snapshot.read(f.path) or "").splitlines(), 1)
            if n in f.lines and line.strip().startswith("print(")
        ]
```

```sh
rv -p my_rv:NoPrint                             # chạy cùng reviewer
rv -p my_rv:NoPrint -x reviewer -x verifier     # không gọi model
rv --agent my_agents:reviewer                   # dùng agent Pydantic AI của bạn
```
