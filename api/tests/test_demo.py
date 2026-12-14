import tomllib

import pytest

from ariadna.demo import CORPUS, DEMO_DIR, drive_grantee, read_markdown

IDENTITIES = tomllib.loads((DEMO_DIR / "identities.example.toml").read_text("utf-8"))
REPOSITORIES = tomllib.loads((CORPUS / "repos.toml").read_text("utf-8"))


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
    assert path.parent.name in REPOSITORIES
    assert meta["title"] and body.strip()
    assert meta.get("state", "open") in {"open", "closed"}


def test_each_repository_has_files_and_known_teams():
    for name, spec in REPOSITORIES.items():
        assert (CORPUS / "github" / name / "README.md").exists(), name
        assert set(spec["teams"]) <= set(IDENTITIES["teams"]), name
