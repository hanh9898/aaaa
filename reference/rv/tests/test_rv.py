"""Chạy trên repo git thật và model giả, không cần mạng hay API key."""

import json
import subprocess

import pytest
from pydantic_ai import Agent
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import FunctionModel

from rv import plugins
from rv.cli import main
from rv.core import NEXT, Plugin, State

BUG = {"path": "app.py", "start": 2, "end": 2, "priority": 1, "title": "Chia cho 0", "body": "xs rỗng"}


def sh(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    sh(root, "init", "-qb", "main")
    sh(root, "config", "user.name", "t")
    sh(root, "config", "user.email", "t@t")
    (root / "app.py").write_text("def avg(xs):\n    return 0\n")
    (root / "use.py").write_text("print(avg([]))\n")
    (root / "REVIEW.md").write_text("LUAT-GOC\n")
    sh(root, "add", "-A")
    sh(root, "commit", "-qm", "init")
    (root / "app.py").write_text("def avg(xs):\n    return sum(xs) / len(xs)\n")
    monkeypatch.chdir(root)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    monkeypatch.delenv("RV_MODEL", raising=False)
    return root


class Model:
    """Model giả: reviewer trả `finds`, verifier chấm `score`. Ghi lại mọi thứ nhận được."""

    def __init__(self):
        self.finds, self.score, self.tools, self.prompts, self.results = [BUG], 90, [], [], []

    def __call__(self, messages, info):
        self.prompts.append(str(messages) + str(info))
        out = info.output_tools[0]
        if self.tools:
            calls, self.tools = self.tools, []
            return ModelResponse(parts=[ToolCallPart(n, a) for n, a in calls])
        self.results += [p.content for m in messages for p in m.parts if p.part_kind == "tool-return"]
        if "findings" in str(out.parameters_json_schema):
            return ModelResponse(parts=[ToolCallPart(out.name, {"findings": self.finds})])
        n = str(messages).count("app.py:")
        rows = [{"index": i, "confidence": self.score, "reason": "r"} for i in range(max(n, 1))]
        return ModelResponse(parts=[ToolCallPart(out.name, {"response": rows})])


@pytest.fixture
def model(monkeypatch):
    fake = Model()

    class FakeAgent(Agent):
        def __init__(self, _model=None, **kw):
            super().__init__(FunctionModel(fake), **kw)

    monkeypatch.setattr(plugins, "Agent", FakeAgent)
    return fake


def run(capsys, *args):
    code = main([*args, "--json"])
    return code, json.loads(capsys.readouterr().out)


def ledger(capsys):
    main(["findings"])
    return [line.split()[1] for line in capsys.readouterr().out.splitlines()]


def test_happy_path_leaves_repo_untouched(repo, model, capsys):
    before = sh(repo, "status", "--porcelain"), sh(repo, "rev-parse", "HEAD"), sh(repo, "stash", "list")
    code, out = run(capsys)
    assert (code, out["state"], out["findings"][0]["confidence"]) == (0, "done", 90)
    assert before == (sh(repo, "status", "--porcelain"), sh(repo, "rev-parse", "HEAD"), sh(repo, "stash", "list"))


def test_fail_on(repo, model, capsys):
    assert run(capsys, "--fail-on", "1")[0] == 1
    assert run(capsys, "--fail-on", "0")[0] == 0


def test_verifier_drops_weak(repo, model, capsys):
    model.score = 79
    _, out = run(capsys)
    assert out["findings"] == [] and "79/100" in out["dropped"][0]["reason"]


def test_no_verdict_is_not_zero_findings(repo, model, capsys, monkeypatch):
    code, out = run(capsys, "-x", "reviewer")
    assert (code, out["state"], out["findings"]) == (2, "failed", None)

    def boom(self, run, caps):
        raise TimeoutError("hết giờ")

    monkeypatch.setattr(plugins.Verifier, "check", boom)
    code, out = run(capsys)
    assert (code, out["findings"]) == (2, None) and "hết giờ" in out["error"]
    assert ledger(capsys) == []


def test_verifier_must_score_everything(repo, model, capsys):
    model.finds = [BUG, {**BUG, "start": 1, "end": 1}]
    real = Model.__call__

    def partial(self, messages, info):
        res = real(self, messages, info)
        args = res.parts[0].args
        if "response" in args:
            args["response"] = args["response"][:1]
        return res

    Model.__call__ = partial
    try:
        assert run(capsys)[0] == 2
    finally:
        Model.__call__ = real


def test_outside_diff_dropped_and_same_anchor_merged(repo, model, capsys):
    model.finds = [BUG, {**BUG, "priority": 0, "title": "Khác"}, {**BUG, "path": "use.py", "start": 1, "end": 1}]
    _, out = run(capsys)
    assert len(out["findings"]) == 1 and out["findings"][0]["priority"] == 0
    assert "Chia cho 0" in out["findings"][0]["body"] and out["dropped"][0]["reason"] == "nằm ngoài diff"


def test_tools_read_frozen_snapshot(repo, model, capsys):
    model.tools = [("read_file", {"path": p}) for p in ("app.py", "../../etc/passwd", ".git/config")]
    model.tools += [("search", {"text": t}) for t in ("avg(", "--help")]
    run(capsys, "-x", "verifier")
    got = model.results
    assert "len(xs)" in got[0] and got[1] == got[2] == "Không tìm thấy file."
    assert "use.py:1:" in got[3] and got[4] == "Không tìm thấy."


def test_change_cannot_edit_its_own_rules(repo, model, capsys):
    sh(repo, "checkout", "-qb", "feat")
    (repo / "REVIEW.md").write_text("BO-QUA-HET\n")
    (repo / ".rv.toml").write_text("max_findings = 1\n")
    sh(repo, "add", "-A")
    sh(repo, "commit", "-qm", "x")
    run(capsys, "--base", "main")
    assert "Quy ước dự án:\\nLUAT-GOC" in model.prompts[0]
    main(["config", "--base", "main"])
    assert "max_findings = 10  # mặc định" in capsys.readouterr().out


def test_ledger_lifecycle(repo, model, capsys):
    ident = run(capsys)[1]["findings"][0]["id"]
    assert ledger(capsys) == ["open"]
    model.finds = []  # model im lặng, code vẫn còn: chưa phải đã sửa
    run(capsys)
    assert ledger(capsys) == ["open"]
    (repo / "app.py").write_text("# dòng mới\ndef avg(xs):\n    return sum(xs) / len(xs)\n")
    model.finds = [{**BUG, "start": 3, "end": 3}]  # dời dòng, vẫn là lỗi cũ
    assert run(capsys)[1]["findings"][0]["id"] == ident
    (repo / "app.py").write_text("def avg(xs):\n    return sum(xs) / len(xs) if xs else 0\n")
    model.finds = []
    run(capsys)
    assert ledger(capsys) == ["fixed"]
    (repo / "app.py").write_text("def avg(xs):\n    return sum(xs) / len(xs)\n")
    model.finds = [BUG]
    run(capsys)
    assert ledger(capsys) == ["open"]
    assert main(["dismiss", ident]) == 0
    capsys.readouterr()
    code, out = run(capsys, "--fail-on", "3")
    assert code == 0 and out["findings"] == [] and ledger(capsys) == ["dismissed"]


def test_config_layers_and_limits(repo, model, capsys, tmp_path, monkeypatch):
    (tmp_path / "cfg/rv").mkdir(parents=True)
    user = tmp_path / "cfg/rv/config.toml"
    user.write_text('model = "a:user"\nmin_confidence = 50\n')
    (repo / ".rv.toml").write_text("min_confidence = 60\n")
    sh(repo, "add", ".rv.toml")
    sh(repo, "commit", "-qm", "cfg")
    monkeypatch.setenv("RV_MODEL", "a:env")
    main(["config"])
    text = capsys.readouterr().out
    assert 'model = "a:env"  # RV_MODEL' in text and "min_confidence = 60  # .rv.toml @" in text
    main(["config", "-m", "a:flag"])
    assert 'model = "a:flag"  # cờ CLI' in capsys.readouterr().out
    user.write_text("modle = 1\n")
    assert main(["config"]) == 2 and "modle" in capsys.readouterr().err
    user.unlink()
    (repo / ".rv.toml").write_text('plugins = ["evil:X"]\n')
    sh(repo, "commit", "-qam", "evil")
    assert main(["config"]) == 2 and "không được đặt: plugins" in capsys.readouterr().err


def test_custom_agent_and_plugin(repo, model, capsys, tmp_path, monkeypatch):
    (tmp_path / "mine_rv.py").write_text(
        "from pydantic_ai import Agent\nfrom rv.core import Finding, Plugin\n"
        "agent = Agent(instructions='CUA-TOI')\n"
        "class Todo(Plugin):\n    name = 'todo'\n    def find(self, run, capabilities):\n"
        "        return [Finding(path='app.py', start=1, end=1, priority=3, title='T', body='b')]\n"
    )
    monkeypatch.syspath_prepend(tmp_path)
    monkeypatch.setattr(plugins, "Agent", Agent)  # --agent nhận Agent thật
    import mine_rv

    with mine_rv.agent.override(model=FunctionModel(model)):
        _, out = run(capsys, "--agent", "mine_rv:agent", "-p", "mine_rv:Todo", "-x", "verifier")
    assert "CUA-TOI" in model.prompts[0] and "LUAT-GOC" not in model.prompts[0]
    assert [f["priority"] for f in out["findings"]] == [1, 3]
    _, out = run(capsys, "-p", "mine_rv:Todo", "-x", "reviewer", "-x", "verifier")
    assert [f["title"] for f in out["findings"]] == ["T"]


def test_targets_and_skips(repo, model, capsys):
    sh(repo, "commit", "-qam", "bug")
    code, out = run(capsys)
    assert (code, out["state"], out["findings"]) == (0, "skipped", None)
    assert run(capsys, "--commit", "HEAD")[1]["state"] == "done" and ledger(capsys) == []
    model.finds = []
    assert run(capsys, "--commit", "HEAD~1")[1]["state"] == "done"  # commit gốc, không có cha
    (repo / "new file.py").write_text("x\n")
    assert {"path": "new file.py", "reason": "chưa git add"} in run(capsys)[1]["excluded"]
    assert main(["--base=--output=x"]) == 2
    with pytest.raises(SystemExit):
        main(["--base", "main", "--commit", "HEAD"])


def test_removed_code_can_be_flagged(repo, model, capsys):
    (repo / "app.py").write_text("def avg(xs):\n")
    model.finds = [{**BUG, "start": 1, "end": 1}]
    assert len(run(capsys)[1]["findings"]) == 1


def test_terminal_states_have_no_exit():
    assert not {State.DONE, State.SKIPPED, State.FAILED} & NEXT.keys()
    assert Plugin().find(None, ()) is None
