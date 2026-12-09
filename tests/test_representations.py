"""Tests des changements de représentation et de la minimisation de Brzozowski."""

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedGNFA, ExtendedNFA
from automata_extensions.regex import parse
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
    same_language,
)


def minimization_cases():
    """Automates variés (DFA, NFA, partiel, vide, universel, inaccessible)."""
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
    ]


# ----------------------------------------------------------------------
# to_nfa
# ----------------------------------------------------------------------

def test_to_nfa_from_dfa():
    dfa = make_even_a()
    nfa = dfa.to_nfa()
    assert isinstance(nfa, ExtendedNFA)
    assert nfa.states == dfa.states
    assert same_language(dfa, nfa)


def test_to_nfa_nfa_returns_self():
    nfa = make_ends_with_a_nfa()
    assert nfa.to_nfa() is nfa


def test_to_nfa_partial_dfa():
    dfa = make_ab_partial("q")
    nfa = dfa.to_nfa()
    assert isinstance(nfa, ExtendedNFA)
    assert same_language(dfa, nfa)


# ----------------------------------------------------------------------
# to_dfa
# ----------------------------------------------------------------------

def test_to_dfa_from_nfa():
    nfa = make_ends_with_a_nfa()
    dfa = nfa.to_dfa()
    assert isinstance(dfa, ExtendedDFA)
    assert dfa.is_complete()
    assert same_language(nfa, dfa)


def test_to_dfa_dfa_returns_self():
    dfa = make_even_a()
    assert dfa.to_dfa() is dfa


def test_to_dfa_rename():
    nfa = make_ends_with_a_nfa()
    dfa = nfa.to_dfa(rename=True)
    assert dfa.states == frozenset({"q0", "q1"})
    assert dfa.initial_state == "q0"
    assert same_language(nfa, dfa)


def test_to_dfa_rename_partial_dfa():
    partial = make_ab_partial("q")
    dfa = partial.to_dfa(rename=True)
    assert len(dfa.states) == 4
    assert dfa.is_complete()
    assert same_language(partial, dfa)


# ----------------------------------------------------------------------
# Minimisation de Brzozowski
# ----------------------------------------------------------------------

def test_brzozowski_minimize_matches_minimize():
    for automaton in minimization_cases():
        small = automaton.brzozowski_minimize()
        reference = automaton.minimize()
        assert same_language(automaton, small)
        assert len(small.states) == len(reference.states)
        assert small.is_isomorphic(reference)


def test_brzozowski_minimize_state_counts():
    expected = [
        (make_even_a(), 2),
        (make_redundant_even_a(), 2),
        (make_ends_with_a_nfa(), 2),
        (make_ab_nfa(), 4),
        (make_ab_partial("q"), 4),
        (make_all_words_dfa(), 1),
        (make_empty_dfa(), 1),
        (make_even_a_with_unreachable(), 2),
    ]
    for automaton, count in expected:
        assert len(automaton.brzozowski_minimize().states) == count


def test_brzozowski_minimize_result_is_minimal():
    for automaton in minimization_cases():
        small = automaton.brzozowski_minimize()
        assert small.is_minimal()
        assert small.states <= frozenset(f"q{i}" for i in range(10))


def test_brzozowski_minimize_keeps_original_untouched():
    redundant = make_redundant_even_a()
    redundant.brzozowski_minimize()
    assert redundant.states == frozenset({"e1", "e2", "o"})
    assert redundant.initial_state == "e1"


def test_conversions_reject_gnfa():
    gnfa = ExtendedGNFA.from_nfa(make_ab_nfa())
    with pytest.raises(TypeError):
        gnfa.to_nfa()
    with pytest.raises(TypeError):
        gnfa.to_dfa()
    with pytest.raises(TypeError):
        gnfa.brzozowski_minimize()


def test_brzozowski_minimize_nfa_with_epsilon():
    nfa = parse("(ab)*").to_nfa(alphabet={"a", "b"})
    small = nfa.brzozowski_minimize()
    assert len(small.states) == 3
    assert same_language(nfa, small)
    assert small.is_isomorphic(nfa.minimize())