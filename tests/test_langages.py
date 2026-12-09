"""Tests des propriétés du langage : préfixe-clos et plus grand sous-langage."""

from automata_extensions.fa import ExtendedDFA, ExtendedNFA
from fabrique import (
    make_ab_partial,
    make_all_words_dfa,
    make_empty_dfa,
    make_ends_with_a_nfa,
    make_even_a,
    make_redundant_even_a,
    words,
)


def make_prefix_closed_dfa():
    """DFA partiel du langage {ε, a, ab}, dont tous les états sont finaux."""
    return ExtendedDFA(
        states={"p0", "p1", "p2"},
        input_symbols={"a", "b"},
        transitions={"p0": {"a": "p1"}, "p1": {"b": "p2"}, "p2": {}},
        initial_state="p0",
        final_states={"p0", "p1", "p2"},
        allow_partial=True,
    )


def make_prefix_closed_nfa():
    """NFA du langage {ε, a, ab} : q2 est utile mais non final."""
    return ExtendedNFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": {"q1", "q2"}}, "q2": {"b": {"q3"}}},
        initial_state="q0",
        final_states={"q0", "q1", "q3"},
    )


def make_gap_dfa():
    """DFA du langage {ε} ∪ {a^n, n ≥ 2} : « a » n'est pas dans le langage."""
    return ExtendedDFA(
        states={"s0", "s1", "s2", "s3"},
        input_symbols={"a", "b"},
        transitions={
            "s0": {"a": "s1", "b": "s3"},
            "s1": {"a": "s2", "b": "s3"},
            "s2": {"a": "s2", "b": "s3"},
            "s3": {"a": "s3", "b": "s3"},
        },
        initial_state="s0",
        final_states={"s0", "s2"},
    )


def all_cases():
    """Automates variés, pour comparer avec la définition."""
    return [
        make_prefix_closed_dfa(),
        make_prefix_closed_nfa(),
        make_gap_dfa(),
        make_even_a(),
        make_redundant_even_a(),
        make_ab_partial("q"),
        make_all_words_dfa(),
        make_empty_dfa(),
        make_ends_with_a_nfa(),
    ]


def accepted(automaton):
    """Ensemble des mots courts acceptés."""
    return {word for word in words() if automaton.accepts_input(word)}


def prefix_closed_part(automaton):
    """Mots courts dont tous les préfixes sont acceptés (par définition)."""
    return {
        word for word in words()
        if all(
            automaton.accepts_input(word[:length])
            for length in range(len(word) + 1)
        )
    }


# ----------------------------------------------------------------------
# Langage préfixe-clos
# ----------------------------------------------------------------------

def test_is_prefix_closed_true_cases():
    assert make_prefix_closed_dfa().is_prefix_closed()
    assert make_all_words_dfa().is_prefix_closed()
    assert make_empty_dfa().is_prefix_closed()
    assert make_prefix_closed_nfa().is_prefix_closed()


def test_is_prefix_closed_false_cases():
    assert not make_ab_partial("q").is_prefix_closed()
    assert not make_even_a().is_prefix_closed()
    assert not make_ends_with_a_nfa().is_prefix_closed()
    assert not make_gap_dfa().is_prefix_closed()


def test_is_prefix_closed_matches_definition():
    for automaton in all_cases():
        language = accepted(automaton)
        closed = all(
            word[:length] in language
            for word in language
            for length in range(len(word) + 1)
        )
        assert automaton.is_prefix_closed() == closed


def test_prefix_closed_nfa_with_non_final_useful_state():
    nfa = make_prefix_closed_nfa()
    assert "q2" not in nfa.final_states
    assert "q2" in nfa.useful_states()
    assert nfa.is_prefix_closed()


# ----------------------------------------------------------------------
# Plus grand sous-langage préfixe-clos
# ----------------------------------------------------------------------

def test_largest_prefix_closed_sublanguage_matches_definition():
    for automaton in all_cases():
        result = automaton.largest_prefix_closed_sublanguage()
        assert accepted(result) == prefix_closed_part(automaton)


def test_largest_prefix_closed_sublanguage_even_a():
    result = make_even_a().largest_prefix_closed_sublanguage()
    assert result.accepts_input("bbb")
    assert not result.accepts_input("aa")  # le préfixe « a » n'est pas dans L
    assert accepted(result) == {word for word in words() if "a" not in word}


def test_largest_prefix_closed_sublanguage_empty_if_initial_not_final():
    result = make_ab_partial("q").largest_prefix_closed_sublanguage()
    assert result.states == frozenset({"q0"})
    assert result.is_empty()
    assert make_ends_with_a_nfa().largest_prefix_closed_sublanguage().is_empty()


def test_largest_prefix_closed_sublanguage_unchanged_if_already_closed():
    for automaton in (make_prefix_closed_dfa(), make_prefix_closed_nfa()):
        result = automaton.largest_prefix_closed_sublanguage()
        assert accepted(result) == accepted(automaton)


def test_largest_prefix_closed_sublanguage_gap_dfa():
    result = make_gap_dfa().largest_prefix_closed_sublanguage()
    assert accepted(result) == {""}


def test_largest_prefix_closed_sublanguage_is_prefix_closed():
    for automaton in all_cases():
        assert automaton.largest_prefix_closed_sublanguage().is_prefix_closed()


def test_largest_prefix_closed_sublanguage_keeps_original_untouched():
    dfa = make_even_a()
    dfa.largest_prefix_closed_sublanguage()
    assert dfa.states == frozenset({"e", "o"})
    assert dfa.final_states == frozenset({"e"})