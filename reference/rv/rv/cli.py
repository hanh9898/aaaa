"""Giao diện dòng lệnh. Exit code: 0 ổn, 1 có lỗi từ mức fail_on trở lên, 2 không có kết luận."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .config import load
from .core import (
    BaseBranch,
    Commit,
    ReviewError,
    Run,
    State,
    Target,
    Uncommitted,
    endpoints,
    execute,
    git,
    take_snapshot,
)

COMMANDS = {
    "review": "review thay đổi (mặc định)",
    "findings": "xem sổ lỗi của nhánh",
    "dismiss": "bỏ qua một lỗi theo ID",
    "plugins": "liệt kê plugin đang bật",
    "config": "xem config và nguồn từng giá trị",
}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="rv", formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__,
        epilog="lệnh:\n" + "\n".join(f"  {k:<10}{v}" for k, v in COMMANDS.items()),
    )
    p.add_argument("command", nargs="?", choices=COMMANDS, default="review", metavar="lệnh")
    p.add_argument("id", nargs="?", help="ID lỗi, dùng với dismiss")
    target = p.add_mutually_exclusive_group()  # một lượt chỉ có một target
    target.add_argument("--base", metavar="NHÁNH", help="review HEAD so với nhánh này, như một PR")
    target.add_argument("--commit", metavar="SHA", help="review một commit")
    p.add_argument("-m", "--model", help="ví dụ anthropic:claude-sonnet-5-6")
    p.add_argument("--agent", metavar="MODULE:TÊN", help="dùng agent Pydantic AI của bạn để tìm lỗi")
    p.add_argument("-p", "--plugin", dest="plugins", action="append", metavar="MODULE:LỚP", help="thêm plugin")
    p.add_argument("-x", "--disable", action="append", metavar="PLUGIN", help="tắt plugin")
    p.add_argument("--fail-on", type=int, choices=range(4), metavar="0-3", help="exit 1 nếu có lỗi P này trở lên")
    p.add_argument("--json", action="store_true", help="in JSON ra stdout")
    p.add_argument("-v", "--verbose", action="store_true", help="hiện cả lỗi bị loại và lý do")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if (args.command == "dismiss") != bool(args.id):
        parser.error("cú pháp: rv dismiss ID")
    try:
        return dispatch(args)
    except ReviewError as exc:
        print(f"rv: {exc}", file=sys.stderr)
        return 2


def dispatch(args: argparse.Namespace) -> int:
    repo = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").strip())
    if args.command in ("findings", "dismiss"):
        return ledger_command(repo, args.id)
    target: Target = Uncommitted()
    if args.base:
        target = BaseBranch(args.base)
    elif args.commit:
        target = Commit(args.commit)
    ends = endpoints(repo, target)
    flags = {k: getattr(args, k) for k in ("model", "agent", "plugins", "disable", "fail_on")}
    config, source = load(repo, ends[0], flags)
    if args.command == "config":
        for key, value in config.model_dump().items():
            print(f"{key} = {json.dumps(value, ensure_ascii=False)}  # {source[key]}")
        return 0

    from .plugins import load_plugins  # import chậm, chỉ khi cần

    plugins = load_plugins(config)
    if args.command == "plugins":
        for p in plugins:
            print(f"{p.name:<12}{(type(p).__doc__ or '').strip().splitlines()[0] if type(p).__doc__ else ''}")
        return 0
    run = execute(Run(target, take_snapshot(repo, target, ends, config.exclude), config), plugins)
    print(json.dumps(as_json(run), ensure_ascii=False, indent=2) if args.json else as_text(run, args.verbose))
    if run.state is State.FAILED:
        return 2
    limit = config.fail_on
    return int(limit is not None and any(t.finding.priority <= limit for t in run.findings))


def ledger_command(repo: Path, wanted: str | None) -> int:
    from .plugins import append_ledger, read_ledger

    rows = read_ledger(repo)
    if wanted:
        if wanted not in rows:
            raise ReviewError(f"Không có lỗi {wanted} trong sổ của nhánh này.")
        append_ledger(repo, [{**rows[wanted], "status": "dismissed"}])
        print(f"Đã bỏ qua {wanted}.")
        return 0
    for row in rows.values():
        print(f"{row['id']}  {row['status']:<10}P{row['priority']}  {row['path']}:{row['start']}  {row['title']}")
    return 0


def as_json(run: Run) -> dict[str, Any]:
    done = run.state is State.DONE
    return {
        "state": run.state.value,
        "base": run.snapshot.base,
        "head": run.snapshot.head,
        # null khi chưa có kết luận, để script không nhầm với "0 lỗi".
        "findings": [{"id": t.id, "confidence": t.confidence, **t.finding.model_dump()} for t in run.findings]
        if done else None,
        "dropped": [{"finding": f, "reason": r} for f, r in run.dropped],
        "excluded": [{"path": p, "reason": r} for p, r in run.snapshot.excluded],
        "error": run.error,
    }


def as_text(run: Run, verbose: bool) -> str:
    out: list[str] = []
    if run.state is State.DONE:
        for t in run.findings:
            f = t.finding
            out.append(f"[P{f.priority}] {f.title}  ({t.id})\n  {f.path}:{f.start}\n  " + f.body.replace("\n", "\n  "))
        out.append(f"{len(run.findings)} lỗi trong {len(run.snapshot.files)} file.")
    elif run.state is State.SKIPPED:
        out.append("Không có gì để review.")
    else:
        out.append(f"KHÔNG CÓ KẾT LUẬN: {run.error}")
    if run.dropped and verbose:
        out.append("Đã loại:\n" + "\n".join(f"  {f} ({r})" for f, r in run.dropped))
    elif run.dropped:
        out.append(f"Đã loại {len(run.dropped)} lỗi, thêm -v để xem.")
    if run.snapshot.excluded:
        out.append("Chưa review:\n" + "\n".join(f"  {p} ({r})" for p, r in run.snapshot.excluded))
    return "\n\n".join(out)


if __name__ == "__main__":
    sys.exit(main())
