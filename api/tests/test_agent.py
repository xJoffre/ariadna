from collections.abc import Iterator
from datetime import UTC, datetime
from itertools import count
from uuid import UUID, uuid4

from ariadna import agent, chat
from ariadna.actions import Action
from ariadna.llm import ToolCall
from ariadna.search import Hit

FIRST = Hit(
    chunk_id=uuid4(),
    document_id=uuid4(),
    title="Vacaciones",
    url="https://docs/vacaciones",
    content="25 días",
    distance=0.1,
)
SECOND = Hit(
    chunk_id=uuid4(),
    document_id=uuid4(),
    title="Calendario",
    url="https://docs/calendario",
    content="Fallas",
    distance=0.2,
)


def tokens(events: list[chat.ChatEvent]) -> str:
    return "".join(
        event.root.text for event in events if isinstance(event.root, chat.TokenEvent)
    )


def refuse(tool, arguments):
    raise AssertionError("unexpected proposal")


def run(
    step,
    search=lambda query: [SECOND],
    read=lambda document_id: "",
    clock=None,
    propose=refuse,
):
    return list(
        agent.events(
            "¿Cuántos días?",
            [FIRST],
            search,
            read,
            propose,
            step,
            lambda messages: 100,
            clock or count().__next__,
        )
    )


def test_a_simple_question_is_answered_in_one_step():
    calls = []

    def step(messages, tools) -> Iterator[str]:
        calls.append(tools)
        yield "Son 25 días [1]."

    events = run(step)
    assert tokens(events) == "Son 25 días [1]."
    assert calls == [agent.TOOLS]
    assert isinstance(events[-1].root, chat.DoneEvent)


def test_the_agent_searches_again_and_cites_what_it_found():
    def step(messages, tools) -> Iterator[str | ToolCall]:
        if messages[-1]["role"] == "tool":
            yield "Son 25 días [1] y en Fallas se cierra antes [2]."
        else:
            yield ToolCall("c1", agent.SEARCH_TOOL, {"query": "Fallas"})

    events = run(step)
    steps = [event.root for event in events if isinstance(event.root, chat.StepEvent)]
    assert [(item.tool, item.detail) for item in steps] == [
        (agent.SEARCH_TOOL, "Fallas")
    ]
    sources = next(
        event.root for event in events if isinstance(event.root, chat.SourcesEvent)
    )
    assert [source.title for source in sources.sources] == ["Vacaciones", "Calendario"]
    assert tokens(events).endswith("[2].")


def test_a_question_that_never_converges_gets_a_partial_answer():
    tool_lists = []

    def step(messages, tools) -> Iterator[str | ToolCall]:
        tool_lists.append(tools)
        if tools is None:
            assert messages[-1]["content"] == agent.FINAL_REQUEST
            yield "Solo sé que son 25 días [1]."
        else:
            yield ToolCall(f"c{len(tool_lists)}", agent.SEARCH_TOOL, {"query": "más"})

    events = run(step)
    assert len(tool_lists) == agent.MAX_STEPS
    assert tool_lists[-1] is None
    assert tokens(events) == "Solo sé que son 25 días [1]."


def test_the_time_budget_forces_the_final_answer():
    tool_lists = []

    def step(messages, tools) -> Iterator[str | ToolCall]:
        tool_lists.append(tools)
        if tools is None:
            yield "Parcial."
        else:
            yield ToolCall("c", agent.SEARCH_TOOL, {"query": "más"})

    events = run(step, clock=iter([0, 1, agent.TIME_BUDGET_SECONDS]).__next__)
    assert tool_lists == [agent.TOOLS, None]
    assert tokens(events) == "Parcial."


def test_only_documents_already_found_can_be_read():
    library = agent.Library()
    library.add([FIRST])
    read: list[UUID] = []

    def reader(document_id: UUID) -> str:
        read.append(document_id)
        return "<b>Todo</b> el documento"

    unknown = ToolCall("c", agent.READ_TOOL, {"number": 7})
    known = ToolCall("c", agent.READ_TOOL, {"number": 1})
    assert "no corresponde" in agent.call_tool(
        unknown, library, lambda q: [], reader, refuse
    )
    content = agent.call_tool(known, library, lambda q: [], reader, refuse)
    assert read == [FIRST.document_id]
    assert "&lt;b&gt;Todo&lt;/b&gt;" in content


def test_a_failing_model_ends_with_an_error_event():
    def step(messages, tools) -> Iterator[str]:
        raise RuntimeError("down")
        yield ""

    events = run(step)
    assert events[-1].root == chat.ErrorEvent(reason="answerFailed")


def test_a_write_tool_only_proposes_the_action():
    proposals = []

    def propose(tool, arguments):
        proposals.append((tool, arguments))
        now = datetime.now(UTC)
        return Action(
            id=uuid4(),
            tool=tool,
            arguments=arguments,
            status="pending",
            result=None,
            created_at=now,
            updated_at=now,
        )

    issue = {"repository": "teselia/turnos", "title": "Fallas", "body": "Revisar"}

    def step(messages, tools) -> Iterator[str | ToolCall]:
        if messages[-1]["role"] == "tool":
            assert messages[-1]["content"] == agent.PROPOSED
            yield "Lo he propuesto; apruébalo en la bandeja."
        else:
            yield ToolCall("c1", agent.ISSUE_TOOL, issue)

    events = run(step, propose=propose)
    assert proposals == [(agent.ISSUE_TOOL, issue)]
    steps = [event.root for event in events if isinstance(event.root, chat.StepEvent)]
    assert [(item.tool, item.detail) for item in steps] == [
        (agent.ISSUE_TOOL, "Fallas")
    ]
