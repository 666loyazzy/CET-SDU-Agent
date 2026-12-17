from backend.agent.openai_compat import chat_completion_controls, is_gpt_5_6


def test_gpt_5_6_uses_reasoning_compatible_chat_controls() -> None:
    assert is_gpt_5_6("gpt-5.6", "https://api.openai.com/v1") is True
    assert chat_completion_controls(
        model="gpt-5.6",
        base_url="https://api.openai.com/v1",
        max_tokens=7500,
        temperature=0.65,
    ) == {
        "max_completion_tokens": 7500,
        "reasoning_effort": "low",
    }


def test_third_party_compatible_provider_keeps_legacy_controls() -> None:
    assert is_gpt_5_6("gpt-5.6", "https://api.deepseek.com/v1") is False
    assert chat_completion_controls(
        model="deepseek-chat",
        base_url="https://api.deepseek.com/v1",
        max_tokens=500,
        temperature=0.4,
    ) == {"max_tokens": 500, "temperature": 0.4,
          "extra_body": {"thinking": {"type": "disabled"}}}


def test_structured_flash_disables_thinking_and_host_detection_is_exact():
    assert chat_completion_controls(
        model="deepseek-flash", base_url="https://api.deepseek.com/v1",
        max_tokens=500, json_mode=True,
    ) == {"max_tokens": 500, "extra_body": {"thinking": {"type": "disabled"}},
          "response_format": {"type": "json_object"}}
    assert not is_gpt_5_6("gpt-5.6", "https://api.openai.com.example.org/v1")
    assert "extra_body" not in chat_completion_controls(
        model="deepseek-flash", base_url="https://proxy.example/api.deepseek.com",
        max_tokens=500,
    )
