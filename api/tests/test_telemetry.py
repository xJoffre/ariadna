from ariadna import telemetry


def test_series_created_at_start_match_the_labels_of_real_calls():
    call = {
        "model": "qwen3.5:4b",
        "litellm_params": {"custom_llm_provider": "ollama_chat"},
    }
    assert telemetry.provider(call) == telemetry.labels("ollama_chat/qwen3.5:4b")
    assert telemetry.labels("voyage/rerank-2.5") == {
        "provider": "voyage",
        "model": "rerank-2.5",
    }
