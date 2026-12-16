import pytest
from litellm.exceptions import BadRequestError, RateLimitError

from ariadna import llm


def failing(errors: list[Exception]):
    def call() -> str:
        if errors:
            raise errors.pop(0)
        return "ok"

    return call


def limited() -> RateLimitError:
    return RateLimitError("slow down", llm_provider="test", model="test")


def test_rate_limits_are_retried_with_growing_waits():
    waits: list[float] = []
    call = failing([limited(), limited(), limited()])
    assert llm.retrying(call, sleep=waits.append) == "ok"
    assert waits == [2.0, 4.0, 8.0]


def test_the_last_attempt_and_bad_requests_are_not_hidden():
    waits: list[float] = []
    with pytest.raises(RateLimitError):
        llm.retrying(failing([limited()] * 5), attempts=2, sleep=waits.append)
    assert waits == [2.0]
    bad = BadRequestError("bad", model="test", llm_provider="test")
    with pytest.raises(BadRequestError):
        llm.retrying(failing([bad]), sleep=waits.append)
    assert waits == [2.0]
