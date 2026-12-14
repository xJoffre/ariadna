import json
import tomllib

import pytest

from ariadna.demo import (
    CORPUS,
    DEMO_DIR,
    can_read,
    drive_grantee,
    people,
    read_markdown,
    repositories,
)

IDENTITIES = tomllib.loads((DEMO_DIR / "identities.example.toml").read_text("utf-8"))
QUESTIONS = json.loads((DEMO_DIR / "questions.json").read_text("utf-8"))
ANSWERED = {"single", "multi_hop", "outdated"}
UNANSWERED = {"no_answer", "forbidden"}


def test_front_matter_is_split_from_the_body(tmp_path):
    path = tmp_path / "doc.md"
    path.write_text(
        '+++\ntitle = "Guardias"\naccess = []\n+++\n\n# Guardias\n', "utf-8"
    )
    assert read_markdown(path) == ({"title": "Guardias", "access": []}, "# Guardias\n")


@pytest.mark.parametrize(
    "path", sorted((CORPUS / "drive").rglob("*.md")), ids=lambda path: path.name
)
def test_drive_documents_say_who_reads_them(path):
    meta, body = read_markdown(path)
    assert meta["title"] and body.startswith("# ")
    assert meta.get("format", "doc") in {"doc", "pdf"}
    for key in meta["access"]:
        drive_grantee(key, IDENTITIES)


@pytest.mark.parametrize(
    "path", sorted((CORPUS / "issues").rglob("*.md")), ids=lambda path: path.name
)
def test_issues_belong_to_a_declared_repository(path):
    meta, body = read_markdown(path)
    assert path.parent.name in repositories()
    assert meta["title"] and body.strip()
    assert meta.get("state", "open") in {"open", "closed"}


def test_each_repository_has_files_and_known_teams():
    teams = {person["team"] for person in people().values()}
    for name, spec in repositories().items():
        assert (CORPUS / "github" / name / "README.md").exists(), name
        assert set(spec["teams"]) <= teams <= set(IDENTITIES["teams"]), name


@pytest.mark.parametrize("case", QUESTIONS, ids=lambda case: case["id"])
def test_reference_questions_point_at_what_the_persona_can_read(case):
    kind, expected = case["kind"], case["expected"]
    hidden, outdated = case.get("hidden", []), case.get("outdated", [])
    assert case["question"].strip() and case["answer"].strip()
    assert all((CORPUS / path).is_file() for path in expected + hidden + outdated)
    assert all(can_read(case["persona"], path) for path in expected + outdated)
    assert not any(can_read(case["persona"], path) for path in hidden)
    assert bool(expected) == (kind in ANSWERED)
    assert kind != "multi_hop" or len(expected) >= 2
    assert bool(hidden) == (kind == "forbidden")
    assert bool(outdated) == (kind == "outdated")


def test_reference_questions_cover_both_teams_and_every_kind():
    assert 60 <= len(QUESTIONS) <= 100
    assert len({case["id"] for case in QUESTIONS}) == len(QUESTIONS)
    assert {case["persona"] for case in QUESTIONS} == set(people())
    assert {case["kind"] for case in QUESTIONS} == ANSWERED | UNANSWERED
