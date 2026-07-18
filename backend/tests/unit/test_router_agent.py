from agents.router_agent import route_query


def test_conversational_greeting():
    assert route_query("hi") == "conversational"
    assert route_query("Hello!") == "conversational"
    assert route_query("thanks") == "conversational"


def test_retrieval_query():
    assert route_query("What is the CAP theorem?") == "retrieval"
    assert route_query("Summarize this document") == "retrieval"


def test_case_insensitive_and_punctuation():
    assert route_query("HELLO!!!") == "conversational"
    assert route_query("Hey.") == "conversational"