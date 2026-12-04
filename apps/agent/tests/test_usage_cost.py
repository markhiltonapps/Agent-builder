from livekit.agents.metrics.usage import LLMModelUsage, STTModelUsage

from agent_builder.usage_cost import one_line, summarize_usage


def test_gemini_cost_comes_from_the_token_counts():
    # 10 minutes: the caller talks 7 (10,500 audio tokens in), the agent 3 (4,500 out)
    usage = LLMModelUsage(
        provider="google",
        model="gemini-3.1-flash-live-preview",
        input_audio_tokens=10_500,
        input_text_tokens=20_000,
        output_audio_tokens=4_500,
        output_text_tokens=2_000,
    )
    got = summarize_usage([usage], duration_s=600)
    # 10.5k*3 + 20k*0.75 + 4.5k*12 + 2k*4.5, per million
    assert got["estimated_cost_usd"] == round((31_500 + 15_000 + 54_000 + 9_000) / 1e6, 5)
    assert got["per_minute_usd"] == round(got["estimated_cost_usd"] / 10, 5)
    assert got["unpriced"] == []


def test_openai_voice_is_a_flat_rate_and_the_backend_model_is_listed_but_not_priced():
    voice = LLMModelUsage(provider="openai", model="gpt-live-1", session_duration=120.0)
    backend = LLMModelUsage(provider="openai", model="gpt-5", input_tokens=900, output_tokens=100)
    got = summarize_usage([voice, backend], duration_s=130)
    assert got["estimated_cost_usd"] == 0.1  # 2 minutes at $0.05
    assert got["unpriced"] == ["openai/gpt-5"]
    assert "unpriced: openai/gpt-5" in one_line(got)


def test_openai_voice_falls_back_to_the_call_length_and_other_usage_is_skipped():
    voice = LLMModelUsage(provider="openai", model="gpt-live-1")
    stt = STTModelUsage(provider="x", model="y", audio_duration=60)
    got = summarize_usage([voice, stt], duration_s=60)
    assert got["estimated_cost_usd"] == 0.05 and len(got["entries"]) == 1


def test_a_call_with_no_usage_is_zero_and_never_divides_by_zero():
    got = summarize_usage([], duration_s=0)
    assert got["estimated_cost_usd"] == 0 and got["per_minute_usd"] is None
    assert "n/a" in one_line(got)
