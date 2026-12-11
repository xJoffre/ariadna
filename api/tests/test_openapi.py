from ariadna import openapi


def test_the_committed_contract_matches_the_api():
    committed = openapi.CONTRACT.read_text(encoding="utf-8")
    assert committed == openapi.render(), (
        "api/openapi.json is out of date: run `uv run python -m ariadna.openapi`"
    )


def test_every_operation_has_a_readable_unique_id():
    operations = [
        operation["operationId"]
        for path in openapi.app.openapi()["paths"].values()
        for operation in path.values()
    ]
    assert len(operations) == len(set(operations))
    assert all(operation.isidentifier() for operation in operations)
