"""Tests de la conversion automate -> expression rationnelle."""

import pytest

from automata_extensions.fa import ExtendedGNFA, ExtendedNFA
from automata_extensions.fa.mixins.rationnelles import (
    END,
    START,
    EliminationStep,
)
from automata_extensions.regex import EMPTY, EPSILON, Regex, parse
from fabrique import (
    make_ab_nfa,
    make_ab_partial,
    make_all_words_dfa,
    make_empty_dfa,
    make_ends_with_a_nfa,
    make_even_a,
    make_even_a_with_unreachable,
    make_odd_a,
    make_redundant_even_a,
    words,
)

AB = {"a", "b"}


def make_epsilon_language_nfa():
    """NFA à un état final qui reconnaît seulement le mot vide."""
    return ExtendedNFA(
        states={"q0"},
        input_symbols={"a", "b"},
        transitions={"q0": {}},
        initial_state="q0",
        final_states={"q0"},
    )


def cases():
    """Automates variés : DFA, NFA, partiel, vide, universel, avec ε."""
    return [
        make_even_a(),
        make_odd_a(),
        make_redundant_even_a(),
        make_ends_with_a_nfa(),
        make_ab_nfa(),
        make_ab_partial("q"),
        make_all_words_dfa(),
        make_empty_dfa(),
        make_even_a_with_unreachable(),
        make_epsilon_language_nfa(),
        parse("(ab)*").to_nfa(alphabet=AB),
        parse("a*b|ba").to_nfa(alphabet=AB),
    ]


def check_same_language(automaton, regex):
    """Vérifie, de trois façons, que `regex` décrit le langage de `automaton`."""
    alphabet = automaton.input_symbols
    for word in words():
        assert regex.matches(word) == automaton.accepts_input(word)
    assert regex.to_dfa(alphabet=alphabet).language_equals(automaton)
    assert regex.to_nfa(alphabet=alphabet).language_equals(automaton)


# ----------------------------------------------------------------------
# Élimination d'états
# ----------------------------------------------------------------------

def test_to_regex_ab_partial():
    assert make_ab_partial("q").to_regex() == parse("ab")


def test_to_regex_all_words():
    assert make_all_words_dfa().to_regex() == parse("(a|b)*")


def test_to_regex_empty_language():
    assert make_empty_dfa().to_regex() == EMPTY


def test_to_regex_epsilon_language():
    assert make_epsilon_language_nfa().to_regex() == EPSILON


def test_to_regex_matches_language():
    for automaton in cases():
        check_same_language(automaton, automaton.to_regex())


def test_to_regex_returns_regex_object():
    result = make_even_a().to_regex()
    assert isinstance(result, Regex)
    assert str(result) == "(ab*a|b)*"


def test_to_regex_custom_order():
    dfa = make_even_a()
    for order in (["e", "o"], ["o", "e"]):
        check_same_language(dfa, dfa.to_regex(order=order))


def test_to_regex_invalid_order():
    dfa = make_even_a()
    for order in (["e"], ["e", "e"], ["e", "o", "x"], ["e", "x"]):
        with pytest.raises(ValueError):
            dfa.to_regex(order=order)


def test_to_regex_ignores_useless_states():
    dfa = make_even_a_with_unreachable()
    check_same_language(dfa, dfa.to_regex())
    assert len(dfa.eliminate_states()) == 3  # 2 états utiles + l'étape initiale


def test_eliminate_states_steps():
    steps = make_ab_partial("q").eliminate_states()
    assert len(steps) == 4
    assert all(isinstance(step, EliminationStep) for step in steps)
    assert steps[0].eliminated is None
    assert set(steps[0].edges) == {
        (START, "q0"), ("q0", "q1"), ("q1", "q2"), ("q2", END),
    }
    assert sorted(step.eliminated for step in steps[1:]) == ["q0", "q1", "q2"]
    assert steps[-1].edges == {(START, END): parse("ab")}


def test_eliminate_states_each_step_removes_state():
    for step in make_even_a().eliminate_states()[1:]:
        for source, target in step.edges:
            assert source != step.eliminated
            assert target != step.eliminated


def test_eliminate_states_normalized_start():
    first = make_even_a().eliminate_states()[0]
    assert first.edges[(START, "e")] == EPSILON
    assert first.edges[("e", END)] == EPSILON
    assert first.edges[("e", "e")] == parse("b")
    assert first.edges[("e", "o")] == parse("a")
    assert all(
        source is not END and target is not START
        for source, target in first.edges
    )


def test_to_regex_rejects_gnfa():
    gnfa = ExtendedGNFA.from_nfa(make_ab_nfa())
    with pytest.raises(TypeError):
        gnfa.to_regex()
    with pytest.raises(TypeError):
        gnfa.eliminate_states()


def test_to_regex_keeps_original_untouched():
    dfa = make_redundant_even_a()
    dfa.to_regex()
    dfa.eliminate_states()
    assert dfa.states == frozenset({"e1", "e2", "o"})
    assert dfa.initial_state == "e1"
    assert dfa.final_states == frozenset({"e1", "e2"})


# ----------------------------------------------------------------------
# Lemme d'Arden
# ----------------------------------------------------------------------

def test_arden_ab_partial():
    assert make_ab_partial("q").to_regex_arden() == parse("ab")


def test_arden_all_words():
    assert make_all_words_dfa().to_regex_arden() == parse("(a|b)*")


def test_arden_empty_language():
    assert make_empty_dfa().to_regex_arden() == EMPTY


def test_arden_epsilon_language():
    assert make_epsilon_language_nfa().to_regex_arden() == EPSILON


def test_arden_matches_language():
    for automaton in cases():
        check_same_language(automaton, automaton.to_regex_arden())


def test_arden_agrees_with_elimination():
    for automaton in cases():
        alphabet = automaton.input_symbols
        first = automaton.to_regex().to_dfa(alphabet=alphabet)
        second = automaton.to_regex_arden().to_dfa(alphabet=alphabet)
        assert first.language_equals(second)


def test_arden_rejects_gnfa():
    gnfa = ExtendedGNFA.from_nfa(make_ab_nfa())
    with pytest.raises(TypeError):
        gnfa.to_regex_arden()


def test_arden_keeps_original_untouched():
    dfa = make_redundant_even_a()
    dfa.to_regex_arden()
    assert dfa.states == frozenset({"e1", "e2", "o"})
    assert dfa.initial_state == "e1"