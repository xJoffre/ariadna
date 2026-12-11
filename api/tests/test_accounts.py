from fastapi.testclient import TestClient

from ariadna import github
from ariadna.api import STATE_COOKIE, app


def test_user_of_two_organizations_works_in_the_selected_one(store, signed_in):
    ana = signed_in(1)
    first = ana.post("/organizations", json={"name": "Teselia"}).json()
    second = ana.post("/organizations", json={"name": "Nubaria"}).json()
    assert ana.get("/organization").json() == {"detail": "no_organization_selected"}
    for organization in (first, second):
        assert ana.put("/session/organization", json=organization).status_code == 200
        current = ana.get("/organization").json()
        assert (current["organization_id"], current["role"]) == (
            organization["organization_id"],
            "owner",
        )
    names = {item["name"] for item in ana.get("/me").json()["organizations"]}
    assert names == {"Teselia", "Nubaria"}


def test_an_organization_without_membership_cannot_be_selected(store, signed_in):
    foreign = signed_in(2).post("/organizations", json={"name": "Ajena"}).json()
    response = signed_in(1).put("/session/organization", json=foreign)
    assert (response.status_code, response.json()) == (403, {"detail": "not_a_member"})


def test_requests_without_a_session_are_rejected(store):
    response = TestClient(app).get("/organization")
    assert (response.status_code, response.json()) == (401, {"detail": "not_signed_in"})


def test_logout_deletes_the_session(store, signed_in):
    assert signed_in(1).post("/auth/logout").status_code == 204
    assert not store.sessions


def test_login_redirects_to_github_with_the_state_it_remembers():
    response = TestClient(app).get("/auth/login", follow_redirects=False)
    location = response.headers["location"]
    assert location.startswith(github.AUTHORIZE_URL)
    assert f"state={response.cookies[STATE_COOKIE]}" in location


def test_callback_rejects_a_forged_state(store):
    client = TestClient(app)
    client.cookies.set(STATE_COOKIE, "expected")
    response = client.get(
        "/auth/callback",
        params={"code": "any", "state": "forged"},
        follow_redirects=False,
    )
    assert (response.status_code, response.json()) == (
        400,
        {"detail": "invalid_oauth_state"},
    )
