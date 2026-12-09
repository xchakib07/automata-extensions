"""Tests des transformations : trim, complétion, complément, reverse, ..."""

from itertools import product

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA

ALPHABET = {"a", "b"}


def words(alphabet, max_len=4):
    """Génère tous les mots sur `alphabet` de longueur au plus `max_len`."""
    for length in range(max_len + 1):
        for letters in product(sorted(alphabet), repeat=length):
            yield "".join(letters)


def same_language(first, second, alphabet=ALPHABET, max_len=4):
    """Compare deux automates sur tous les mots courts."""
    return all(
        first.accepts_input(word) == second.accepts_input(word)
        for word in words(alphabet, max_len)
    )


def make_partial_dfa():
    """DFA partiel du langage {ab}. q3 est inaccessible."""
    return ExtendedDFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": "q1"},
            "q1": {"b": "q2"},
            "q2": {},
            "q3": {"a": "q3"},
        },
        initial_state="q0",
        final_states={"q2"},
        allow_partial=True,
    )


def make_total_dfa():
    """DFA complet sur {a} : mots avec au moins un a."""
    return ExtendedDFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q1"}, "q1": {"a": "q1"}},
        initial_state="q0",
        final_states={"q1"},
    )


def make_ending_with_a_nfa():
    """NFA non déterministe : mots sur {a, b} qui finissent par a."""
    return ExtendedNFA(
        states={"q0", "q1"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": {"q0", "q1"}, "b": {"q0"}}},
        initial_state="q0",
        final_states={"q1"},
    )


def make_dead_end_nfa():
    """q3 est un puits accessible ; q4 est inaccessible."""
    return ExtendedNFA(
        states={"q0", "q1", "q2", "q3", "q4"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": {"q1"}},
            "q1": {"b": {"q2"}, "a": {"q3"}},
            "q3": {"a": {"q3"}},
            "q4": {"a": {"q2"}},
        },
        initial_state="q0",
        final_states={"q2"},
    )


def make_epsilon_nfa():
    """NFA avec une ε-transition : langage {a}."""
    return ExtendedNFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a"},
        transitions={"q0": {"": {"q1"}}, "q1": {"a": {"q2"}}},
        initial_state="q0",
        final_states={"q2"},
    )


# ----------------------------------------------------------------------
# Complétion
# ----------------------------------------------------------------------

def test_is_complete():
    assert not make_partial_dfa().is_complete()
    assert make_total_dfa().is_complete()
    assert not make_ending_with_a_nfa().is_complete()


def test_complete_dfa():
    dfa = make_partial_dfa()
    total = dfa.complete()
    assert total.is_complete()
    assert "puits" in total.states
    assert "puits" not in dfa.states  # l'original n'est pas modifié
    assert same_language(dfa, total)


def test_complete_already_complete():
    dfa = make_total_dfa()
    assert dfa.complete().states == dfa.states


def test_complete_fresh_sink_name():
    dfa = ExtendedDFA(
        states={"q0", "puits"},
        input_symbols={"a"},
        transitions={"q0": {"a": "puits"}, "puits": {}},
        initial_state="q0",
        final_states={"puits"},
        allow_partial=True,
    )
    total = dfa.complete()
    assert "puits_1" in total.states
    assert total.is_complete()
    assert total.transitions["puits"]["a"] == "puits_1"


def test_complete_nfa():
    nfa = make_ending_with_a_nfa()
    total = nfa.complete()
    assert total.is_complete()
    assert same_language(nfa, total)


# ----------------------------------------------------------------------
# Complément et universalité
# ----------------------------------------------------------------------

def test_complement_dfa():
    dfa = make_partial_dfa()
    comp = dfa.complement()
    assert all(
        comp.accepts_input(word) != dfa.accepts_input(word)
        for word in words(ALPHABET)
    )


def test_complement_nfa():
    nfa = make_ending_with_a_nfa()
    comp = nfa.complement()
    assert isinstance(comp, ExtendedDFA)
    assert all(
        comp.accepts_input(word) != nfa.accepts_input(word)
        for word in words(ALPHABET)
    )


def test_double_complement():
    dfa = make_partial_dfa()
    assert same_language(dfa, dfa.complement().complement())


def test_is_universal():
    everything_dfa = ExtendedDFA(
        states={"q0"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": "q0", "b": "q0"}},
        initial_state="q0",
        final_states={"q0"},
    )
    everything_nfa = ExtendedNFA(
        states={"q0"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": {"q0"}, "b": {"q0"}}},
        initial_state="q0",
        final_states={"q0"},
    )
    empty_language = ExtendedDFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q0"}, "q1": {"a": "q1"}},
        initial_state="q0",
        final_states={"q1"},
    )
    assert everything_dfa.is_universal()
    assert everything_nfa.is_universal()
    assert not make_ending_with_a_nfa().is_universal()
    assert not make_partial_dfa().is_universal()
    assert not empty_language.is_universal()


# ----------------------------------------------------------------------
# Reverse
# ----------------------------------------------------------------------

def test_reverse_dfa():
    dfa = make_partial_dfa()
    rev = dfa.reverse()
    assert isinstance(rev, ExtendedNFA)
    assert "init" not in dfa.states  # l'original n'est pas modifié
    assert all(
        rev.accepts_input(word[::-1]) == dfa.accepts_input(word)
        for word in words(ALPHABET)
    )


def test_reverse_twice():
    dfa = make_partial_dfa()
    twice = dfa.reverse().reverse()
    assert "init_1" in twice.states  # nom d'état frais au second passage
    assert same_language(dfa, twice)


def test_reverse_several_final_states():
    nfa = ExtendedNFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": {"q1"}, "b": {"q2"}}},
        initial_state="q0",
        final_states={"q1", "q2"},
    )
    rev = nfa.reverse()
    assert rev.accepts_input("a")
    assert rev.accepts_input("b")
    assert not rev.accepts_input("")
    assert not rev.accepts_input("ab")


def test_reverse_nfa_with_epsilon():
    nfa = make_epsilon_nfa()
    rev = nfa.reverse()
    assert all(
        rev.accepts_input(word[::-1]) == nfa.accepts_input(word)
        for word in words({"a"})
    )


# ----------------------------------------------------------------------
# Trim
# ----------------------------------------------------------------------

def test_trim_nfa():
    nfa = make_dead_end_nfa()
    trimmed = nfa.trim()
    assert trimmed.states == frozenset({"q0", "q1", "q2"})
    assert trimmed.is_trim()
    assert trimmed.transitions["q1"] == {"b": frozenset({"q2"})}
    assert same_language(nfa, trimmed)
    assert len(nfa.states) == 5  # l'original n'est pas modifié


def test_trim_partial_dfa():
    dfa = make_partial_dfa()
    trimmed = dfa.trim()
    assert trimmed.states == frozenset({"q0", "q1", "q2"})
    assert trimmed.is_trim()
    assert same_language(dfa, trimmed)


def test_trim_empty_language():
    dfa = ExtendedDFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q0"}, "q1": {"a": "q1"}},
        initial_state="q0",
        final_states={"q1"},
    )
    trimmed = dfa.trim()
    assert trimmed.states == frozenset({"q0"})
    assert trimmed.final_states == frozenset()
    assert trimmed.is_empty()
    assert len(dfa.states) == 2


def test_trim_keeps_trim_automaton():
    dfa = make_total_dfa()
    assert dfa.trim().states == dfa.states


# ----------------------------------------------------------------------
# Sous-automate induit
# ----------------------------------------------------------------------

def test_induced_subautomaton_dfa():
    sub = make_partial_dfa().induced_subautomaton({"q0", "q1"})
    assert sub.states == frozenset({"q0", "q1"})
    assert sub.final_states == frozenset()
    assert sub.transitions["q0"] == {"a": "q1"}
    assert sub.transitions["q1"] == {}


def test_induced_subautomaton_nfa():
    sub = make_dead_end_nfa().induced_subautomaton({"q0", "q1", "q3"})
    assert sub.transitions["q1"] == {"a": frozenset({"q3"})}
    assert sub.transitions["q3"] == {"a": frozenset({"q3"})}
    assert sub.final_states == frozenset()


def test_induced_subautomaton_errors():
    dfa = make_partial_dfa()
    with pytest.raises(ValueError):
        dfa.induced_subautomaton({"q1", "q2"})  # sans l'état initial
    with pytest.raises(ValueError):
        dfa.induced_subautomaton({"q0", "zz"})  # état inconnu


# ----------------------------------------------------------------------
# Déterminisme
# ----------------------------------------------------------------------

def test_is_deterministic():
    assert make_total_dfa().is_deterministic()
    assert make_dead_end_nfa().is_deterministic()
    assert not make_ending_with_a_nfa().is_deterministic()
    assert not make_epsilon_nfa().is_deterministic()