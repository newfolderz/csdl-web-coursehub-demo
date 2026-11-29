from unittest.mock import MagicMock

import pytest

from backend.app import main


ROWS = [
    {
        "class_id": "INT2204-01",
        "course_code": "INT2204",
        "capacity": 30,
        "enrolled": 30,
        "remaining": 0,
    },
    {
        "class_id": "INT2204-02",
        "course_code": "INT2204",
        "capacity": 30,
        "enrolled": 28,
        "remaining": 2,
    },
    {
        "class_id": "INT2205-01",
        "course_code": "INT2205",
        "capacity": 30,
        "enrolled": 20,
        "remaining": 10,
    },
]


def _call_list_sections(monkeypatch, *, course_code=None, available_only=False):
    connection = MagicMock()
    connection.__enter__.return_value = connection
    connection.execute.return_value.mappings.return_value.all.return_value = ROWS
    monkeypatch.setattr(main.engine, "connect", lambda: connection)

    result = main.list_sections(
        q=None,
        course_code=course_code,
        available_only=available_only,
        skip=0,
        limit=10,
    )
    statement, parameters = connection.execute.call_args.args
    return result, str(statement), parameters


@pytest.mark.parametrize("course_code", ["INT2204", "int2204"])
def test_course_code_filter_matches_case_insensitively(monkeypatch, course_code):
    result, sql, parameters = _call_list_sections(
        monkeypatch,
        course_code=course_code,
    )

    assert [row["class_id"] for row in result] == [
        "INT2204-01",
        "INT2204-02",
    ]
    assert "LOWER(s.course_code) = LOWER(:course_code)" in sql
    assert parameters["course_code"] == course_code


def test_unknown_course_code_returns_empty_list(monkeypatch):
    result, _, parameters = _call_list_sections(
        monkeypatch,
        course_code="INT9999",
    )

    assert result == []
    assert parameters["course_code"] == "INT9999"


def test_course_code_filter_combines_with_available_only(monkeypatch):
    result, sql, parameters = _call_list_sections(
        monkeypatch,
        course_code="INT2204",
        available_only=True,
    )

    assert [row["class_id"] for row in result] == ["INT2204-02"]
    assert "LOWER(s.course_code) = LOWER(:course_code)" in sql
    assert "s.remaining > 0" in sql
    assert parameters["course_code"] == "INT2204"
