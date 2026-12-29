"""Lõi: mô hình dữ liệu, state machine và bất biến. Không biết gì về model hay giao diện."""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field, model_validator

if TYPE_CHECKING:
    from .config import Config

EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
MAX_DIFF_CHARS = 120_000


# ---------- Dữ liệu ----------
@dataclass(frozen=True)
class Uncommitted:
    """Thay đổi chưa commit trên file git đã theo dõi."""


@dataclass(frozen=True)
class BaseBranch:
    branch: str


@dataclass(frozen=True)
class Commit:
    sha: str


Target = Uncommitted | BaseBranch | Commit


@dataclass(frozen=True)
class FileDiff:
    path: str
    text: str  # diff đã gắn số dòng mới
    lines: frozenset[int]  # dòng mới được phép gắn lỗi


@dataclass(frozen=True)
class Snapshot:
    """Hai commit cố định. Diff, đọc file và tìm kiếm đều lấy từ đây, không đọc ổ đĩa."""

    repo: Path
    base: str
    head: str
    files: tuple[FileDiff, ...]
    excluded: tuple[tuple[str, str], ...]  # (đường dẫn, lý do)

    @property
    def diff(self) -> str:
        return "\n\n".join(f"### {f.path}\n{f.text}" for f in self.files)

    def read(self, path: str, rev: str | None = None) -> str | None:
        return blob(self.repo, rev or self.head, path)


class Finding(BaseModel):
    path: str
    start: int = Field(ge=1, description="Dòng đầu, ở file mới")
    end: int = Field(ge=1, description="Dòng cuối, bằng start nếu chỉ một dòng")
    priority: int = Field(ge=0, le=3, description="0 chặn release, 1 sửa sớm, 2 nên sửa, 3 có thì tốt")
    title: str = Field(description="Câu mệnh lệnh, dưới 80 ký tự")
    body: str = Field(description="Lỗi gì, khi nào xảy ra, hậu quả")

    @model_validator(mode="after")
    def _ordered(self) -> Finding:
        if self.end < self.start:
            raise ValueError("end phải >= start")
        return self


@dataclass
class Tracked:
    """Một lỗi cùng danh tính ổn định: đường dẫn + nội dung code, không phụ thuộc số dòng."""

    finding: Finding
    anchor: str
    confidence: int | None = None
    status: str = "open"

    @property
    def id(self) -> str:
        return hashlib.sha256(f"{self.finding.path}\0{self.anchor}".encode()).hexdigest()[:8]


# ---------- State machine ----------
class State(Enum):
    CREATED = "created"
    FINDING = "finding"
    CHECKING = "checking"
    PUBLISHING = "publishing"
    DONE = "done"  # có kết luận, kể cả khi 0 lỗi
    SKIPPED = "skipped"  # không có gì để review
    FAILED = "failed"  # không có kết luận


NEXT = {
    State.CREATED: {State.FINDING, State.SKIPPED, State.FAILED},
    State.FINDING: {State.CHECKING, State.FAILED},
    State.CHECKING: {State.PUBLISHING, State.FAILED},
    State.PUBLISHING: {State.DONE, State.FAILED},
}


class ReviewError(Exception):
    """Lỗi có thông báo dành cho người dùng."""


@dataclass
class Run:
    target: Target
    snapshot: Snapshot
    config: Config
    state: State = State.CREATED
    findings: list[Tracked] = field(default_factory=list)
    dropped: list[tuple[str, str]] = field(default_factory=list)  # (lỗi, lý do)
    error: str | None = None

    def to(self, state: State) -> None:
        if state not in NEXT.get(self.state, set()):
            raise RuntimeError(f"Không thể chuyển {self.state.value} → {state.value}")
        self.state = state

    def drop(self, item: Tracked | Finding, reason: str) -> None:
        f = item.finding if isinstance(item, Tracked) else item
        self.dropped.append((f"{f.path}:{f.start} {f.title}", reason))


# ---------- Plugin ----------
class Plugin:
    """Kế thừa rồi override phần cần. Mặc định không làm gì."""

    name = ""

    def capabilities(self, run: Run) -> Sequence[Any]:
        """Tool và chỉ dẫn (capability của Pydantic AI) cho mọi agent trong lượt này."""
        return ()

    def find(self, run: Run, capabilities: Sequence[Any]) -> list[Finding] | None:
        """Tìm lỗi. None nghĩa là plugin này không phải người tìm lỗi."""
        return None

    def check(self, run: Run, capabilities: Sequence[Any]) -> None:
        """Chấm hoặc loại lỗi trong run.findings."""

    def publish(self, run: Run) -> None:
        """Lưu hoặc hiển thị kết quả."""


def execute(run: Run, plugins: Sequence[Plugin]) -> Run:
    """Chạy hết vòng đời. Mọi exception thành FAILED, không bao giờ thành "0 lỗi"."""
    if not run.snapshot.files:
        run.to(State.SKIPPED)
        return run
    try:
        caps = [c for p in plugins for c in p.capabilities(run)]
        run.to(State.FINDING)
        results = [r for p in plugins if (r := p.find(run, caps)) is not None]
        if not results:
            raise ReviewError("Không có plugin nào tìm lỗi, nên không có kết luận.")
        run.findings = anchor(run, [f for r in results for f in r])
        run.to(State.CHECKING)
        for p in plugins:
            if run.findings:
                p.check(run, caps)
        run.findings.sort(key=lambda t: (t.finding.priority, t.finding.path, t.finding.start))
        run.to(State.PUBLISHING)
        for p in plugins:
            p.publish(run)
        run.to(State.DONE)
    except Exception as exc:  # noqa: BLE001 - ranh giới duy nhất đổi lỗi thành FAILED
        run.error = f"{exc}" if isinstance(exc, ReviewError) else f"{type(exc).__name__}: {exc}"
        run.to(State.FAILED)
    return run


def anchor(run: Run, findings: list[Finding]) -> list[Tracked]:
    """Lỗi phải chạm vào diff. Hai lỗi trên cùng đoạn code được gộp, giữ mức nặng hơn."""
    files = {f.path: f for f in run.snapshot.files}
    out: dict[str, Tracked] = {}
    for f in sorted(findings, key=lambda f: f.priority):
        file = files.get(f.path)
        if file is None or not any(f.start <= n <= f.end for n in file.lines):
            run.drop(f, "nằm ngoài diff")
            continue
        lines = (run.snapshot.read(f.path) or "").splitlines()[f.start - 1 : f.end]
        item = Tracked(f, "\n".join(line.strip() for line in lines))
        if first := out.get(item.id):
            first.finding = first.finding.model_copy(
                update={"body": f"{first.finding.body}\n\nCùng chỗ này: {f.title}. {f.body}"}
            )
        else:
            out[item.id] = item
    return list(out.values())


# ---------- Git ----------
def git(repo: Path, *args: str, ok: tuple[int, ...] = (0,)) -> str:
    who = {f"GIT_{r}_{k}": "rv" for r in ("AUTHOR", "COMMITTER") for k in ("NAME", "EMAIL")}
    res = subprocess.run(
        ["git", "-c", "core.quotePath=false", *args],
        cwd=repo, capture_output=True, check=False, env={**os.environ, **who},
    )
    if res.returncode not in ok:
        raise ReviewError(f"git {args[0]}: {res.stderr.decode(errors='replace').strip()}")
    return res.stdout.decode(errors="replace")


def blob(repo: Path, rev: str, path: str) -> str | None:
    try:
        return git(repo, "cat-file", "blob", f"{rev}:{path}")
    except ReviewError:
        return None


def resolve(repo: Path, ref: str) -> str:
    return git(repo, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}").strip()


def endpoints(repo: Path, target: Target) -> tuple[str, str]:
    match target:
        case Uncommitted():
            head = resolve(repo, "HEAD")
            # Tạo commit tạm của working tree mà không đụng tới index, nhánh hay danh sách stash.
            return head, git(repo, "stash", "create").strip() or head
        case BaseBranch(branch):
            head = resolve(repo, "HEAD")
            return git(repo, "merge-base", resolve(repo, branch), head).strip(), head
        case Commit(sha):
            head = resolve(repo, sha)
            parents = git(repo, "rev-list", "--parents", "-n1", head).split()[1:]
            return (parents[0] if parents else EMPTY_TREE), head


def take_snapshot(repo: Path, target: Target, ends: tuple[str, str], exclude: Sequence[str]) -> Snapshot:
    base, head = ends
    skip = [re.compile(p) for p in exclude]
    files: list[FileDiff] = []
    excluded: list[tuple[str, str]] = []
    size = 0
    names = git(repo, "diff", "--name-only", "--no-renames", "-z", base, head).split("\0")
    for path in filter(None, names):
        if any(p.search(path) for p in skip):
            excluded.append((path, "khớp exclude"))
            continue
        patch = git(
            repo, "diff", "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames",
            "-U5", base, head, "--", f":(literal){path}",
        )
        text, lines = number_lines(patch)
        if not text:
            excluded.append((path, "binary hoặc chỉ đổi quyền file"))
        elif size + len(text) > MAX_DIFF_CHARS:
            excluded.append((path, "diff quá lớn"))
        else:
            size += len(text)
            files.append(FileDiff(path, text, frozenset(lines)))
    if isinstance(target, Uncommitted):
        new = git(repo, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
        excluded += [(p, "chưa git add") for p in new if p]
    return Snapshot(repo, base, head, tuple(files), tuple(excluded))


def number_lines(patch: str) -> tuple[str, set[int]]:
    out: list[str] = []
    valid: set[int] = set()
    n = 0
    for raw in patch.split("\n"):
        if m := re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", raw):
            n = int(m[1])
            out.append(raw)
        elif not out:
            continue  # phần header trước hunk đầu tiên
        elif raw.startswith(("-", "\\")):
            out.append(f"      {raw}")
        elif raw:
            valid.add(n)  # cả dòng ngữ cảnh: lỗi do xóa code chỉ gắn được vào dòng bên cạnh
            out.append(f"{n:>5} {raw}")
            n += 1
    return "\n".join(out), valid
