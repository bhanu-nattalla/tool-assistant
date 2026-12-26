import threading
from types import SimpleNamespace as NS

from assistant import agent


def block(i):
    return NS(id=f"t{i}", name="slow", input={})


def test_tools_run_in_parallel(monkeypatch):
    barrier = threading.Barrier(2, timeout=2)  # passes only if both run at once
    monkeypatch.setitem(agent.HANDLERS, "slow", lambda: barrier.wait() >= 0)
    results = agent.run_tools([block(1), block(2)])
    assert [r["tool_use_id"] for r in results] == ["t1", "t2"]
    assert not any(r.get("is_error") for r in results)


def test_timeout(monkeypatch):
    release = threading.Event()
    monkeypatch.setitem(agent.HANDLERS, "slow", lambda: release.wait(2))
    result = agent.run_tools([block(1)], timeout=0.05)[0]
    release.set()
    assert result["is_error"]
