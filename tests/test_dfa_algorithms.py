"""Tests des algorithmes d'analyse sur les automates étendus."""

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedFA, ExtendedNFA


def make_dfa():
    """DFA : mots sur {a} avec au moins un a. Tous les états sont utiles."""
    return ExtendedDFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q1"}, "q1": {"a": "q1"}},
        initial_state="q0",
        final_states={"q1"},
    )


def make_nfa():
    """NFA de test.

    q3 est un puits : accessible mais pas coaccessible.
    q4 est inaccessible mais coaccessible.
    """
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


def make_diamond():
    """NFA en losange, pour distinguer le BFS du DFS."""
    return ExtendedNFA(
        states={"s0", "s1", "s2", "s3"},
        input_symbols={"a", "b"},
        transitions={
            "s0": {"a": {"s1"}, "b": {"s2"}},
            "s1": {"a": {"s3"}},
            "s2": {"a": {"s3"}},
        },
        initial_state="s0",
        final_states={"s3"},
    )


def make_empty_language_dfa():
    """DFA dont l'unique état final est inaccessible : langage vide."""
    return ExtendedDFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q0"}, "q1": {"a": "q1"}},
        initial_state="q0",
        final_states={"q1"},
    )


def test_extended_dfa_accepts_words():
    dfa = make_dfa()
    assert dfa.accepts_input("aa")
    assert not dfa.accepts_input("")


def test_extended_dfa_is_an_extended_fa():
    assert isinstance(make_dfa(), ExtendedFA)


def test_accessible_states_ignores_unreachable_state():
    """q2 n'est jamais atteint depuis q0 : il ne doit pas être accessible."""
    dfa = ExtendedDFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a"},
        transitions={
            "q0": {"a": "q1"},
            "q1": {"a": "q1"},
            "q2": {"a": "q2"},
        },
        initial_state="q0",
        final_states={"q1"},
    )
    assert dfa.accessible_states() == frozenset({"q0", "q1"})


def test_accessible_states_with_dead_end():
    nfa = make_nfa()
    assert nfa.accessible_states() == frozenset({"q0", "q1", "q2", "q3"})


def test_bfs_order():
    assert make_diamond().bfs() == ("s0", "s1", "s2", "s3")
    assert make_diamond().bfs("s1") == ("s1", "s3")


def test_dfs_orders():
    expected = ("s0", "s1", "s3", "s2")
    assert make_diamond().dfs_iterative() == expected
    assert make_diamond().dfs_recursive() == expected


def test_traversal_unknown_state_raises():
    nfa = make_nfa()
    with pytest.raises(ValueError):
        nfa.bfs("zz")
    with pytest.raises(ValueError):
        nfa.dfs_iterative("zz")


def test_is_accessible():
    nfa = make_nfa()
    assert nfa.is_accessible("q3")
    assert not nfa.is_accessible("q4")


def test_coaccessible_states():
    nfa = make_nfa()
    assert nfa.coaccessible_states() == frozenset({"q0", "q1", "q2", "q4"})


def test_is_coaccessible():
    nfa = make_nfa()
    assert nfa.is_coaccessible("q4")
    assert not nfa.is_coaccessible("q3")


def test_useful_states():
    nfa = make_nfa()
    assert nfa.useful_states() == frozenset({"q0", "q1", "q2"})


def test_is_trim():
    assert make_dfa().is_trim()
    assert not make_nfa().is_trim()


def test_reachable_from():
    nfa = make_nfa()
    assert nfa.reachable_from("q1") == frozenset({"q1", "q2", "q3"})
    assert nfa.reachable_from("q2") == frozenset({"q2"})


def test_predecessors():
    nfa = make_nfa()
    assert nfa.predecessors("q2") == frozenset({"q1", "q4"})
    assert nfa.predecessors("q3") == frozenset({"q1", "q3"})
    assert nfa.predecessors("q0") == frozenset()


def test_is_empty():
    assert not make_nfa().is_empty()
    assert make_empty_language_dfa().is_empty()


def test_has_cycle():
    assert make_nfa().has_cycle()  # boucle sur q3
    assert not make_diamond().has_cycle()


def test_has_cycle_from():
    nfa = make_nfa()
    assert nfa.has_cycle_from("q1")  # q1 mène à la boucle de q3
    assert not nfa.has_cycle_from("q2")
    assert not nfa.has_cycle_from("q4")


def test_epsilon_transitions_are_followed():
    """Une ε-transition compte comme une arête (erreur fréquente à éviter)."""
    nfa = ExtendedNFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a"},
        transitions={"q0": {"": {"q1"}}, "q1": {"a": {"q2"}}},
        initial_state="q0",
        final_states={"q2"},
    )
    assert nfa.accessible_states() == frozenset({"q0", "q1", "q2"})
    assert nfa.is_trim()