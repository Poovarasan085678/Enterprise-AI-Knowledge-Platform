from agents.critic_agent import critique


def test_no_context_is_not_grounded():
    result = critique("Some answer", [])
    assert result["is_grounded"] is False
    assert result["confidence"] == 0.0


def test_grounded_answer_high_overlap():
    context = [{"content": "The CAP theorem describes consistency availability partition tolerance tradeoffs"}]
    answer = "The CAP theorem describes consistency availability partition tolerance tradeoffs in distributed systems"
    result = critique(answer, context)
    assert result["is_grounded"] is True
    assert result["confidence"] > 0.15


def test_ungrounded_answer_low_overlap():
    context = [{"content": "The CAP theorem describes consistency availability partition tolerance tradeoffs"}]
    answer = "Bananas are yellow fruits grown in tropical climates worldwide"
    result = critique(answer, context)
    assert result["is_grounded"] is False