import pytest

from assistant import calendar_tool as cal


@pytest.fixture(autouse=True)
def temp_calendar(tmp_path, monkeypatch):
    monkeypatch.setattr(cal, "CALENDAR_FILE", tmp_path / "calendar.json")


def test_add_then_list():
    cal.add_event("Review", "2026-12-28T15:00")
    cal.add_event("Standup", "2026-12-28T09:30")
    titles = [e["title"] for e in cal.list_events("2026-12-28", "2026-12-28")]
    assert titles == ["Standup", "Review"]


def test_empty_range():
    assert cal.list_events("2026-01-01", "2026-01-02") == []


def test_bad_date():
    with pytest.raises(ValueError):
        cal.add_event("Oops", "tomorrow")
