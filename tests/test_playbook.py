import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from playbook import fill, load_templates, main


def _templates_by_id():
    return {template["id"]: template for template in load_templates()}


def test_list_templates_outputs_expected_template_ids(capsys):
    exit_code = main(["playbook.py", "list"])
    assert exit_code == 0

    output = capsys.readouterr().out
    assert "follow-up:" in output
    assert "status-update:" in output
    assert "triage-summary:" in output
    assert "meeting-recap:" in output


def test_fill_template_replaces_placeholders():
    follow_up = _templates_by_id()["follow-up"]

    rendered = fill(
        follow_up,
        {
            "client": "Acme Media",
            "task": "edited property photos",
            "due_date": "2026-10-27",
        },
    )

    assert "Acme Media" in rendered
    assert "edited property photos" in rendered
    assert "2026-10-27" in rendered


def test_unknown_template_raises_key_error():
    with pytest.raises(KeyError):
        main(["playbook.py", "unknown-template"])


def test_missing_template_value_raises_value_error():
    with pytest.raises(ValueError, match="Missing value for placeholder"):
        main(
            [
                "playbook.py",
                "follow-up",
                "client=Acme Media",
                "task=edited property photos",
            ]
        )


from playbook import score


def test_score_full_marks_for_complete_prompt():
    result = score(
        "You are an operations coordinator. Write a short follow-up email "
        "to Acme Media about the overdue delivery, mention the due date, "
        "and reply as a bullet list."
    )
    assert result["score"] == "4/4"
    assert all(result["checks"].values())
    assert result["tips"] == []


def test_score_flags_missing_role_and_format_and_excess_length():
    weak = score("hello there")
    assert weak["checks"]["role"] is False
    assert weak["checks"]["output_format"] is False
    assert any("role" in tip for tip in weak["tips"])
    long_prompt = "You are a coordinator. Write an email. " + "x" * 1300
    assert any("very long" in tip for tip in score(long_prompt)["tips"])


def test_main_fill_prints_prompt_and_score(capsys):
    # A value may itself contain "=", e.g. a task note with an equation.
    exit_code = main([
        "playbook.py", "follow-up", "client=Acme Media",
        "task=check total=42 invoice", "due_date=2026-10-27",
    ])
    assert exit_code == 0
    out = capsys.readouterr().out
    assert "check total=42 invoice" in out
    assert "'score': '4/4'" in out
