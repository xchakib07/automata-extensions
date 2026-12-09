"""Tests : composantes connexes, langage infini, simulation, déterminisation."""

from itertools import product

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


def words(alphabet, max_len=4):
    """Génère tous les mots sur `alphabet` de longueur au plus `max_len`."""
    for length in range(max_len + 1):
        for letters in product(sorted(alphabet), repeat=length):
            yield "".join(letters)


def same_language(first, second, alphabet, max_len=4):
    """Compare deux automates sur tous les mots courts."""
    return all(
        first.accepts_input(word) == second.accepts_input(word)
        for word in words(alphabet, max_len)
    )


def make_cycle_nfa():
    """q1 et q2 forment un cycle ; q0 et q3 sont seuls dans leur composante."""
    return ExtendedNFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": {"q1"}},
            "q1": {"a": {"q2"}},
            "q2": {"a": {"q1"}, "b": {"q3"}},
        },
        initial_state="q0",
        final_states={"q3"},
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
    """NFA : mots sur {a, b} qui finissent par a."""
    return ExtendedNFA(
        states={"q0", "q1"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": {"q0", "q1"}, "b": {"q0"}}},
        initial_state="q0",
        final_states={"q1"},
    )


def make_dead_end_nfa():
    """Langage {ab}, avec un puits q3 et un état inaccessible q4."""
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
    """NFA avec un cycle d'ε-transitions : langage a+."""
    return ExtendedNFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a"},
        transitions={
            "q0": {"": {"q1"}},
            "q1": {"": {"q2"}},
            "q2": {"a": {"q3"}},
            "q3": {"": {"q0"}},
        },
        initial_state="q0",
        final_states={"q3"},
    )


def make_ab_nfa():
    """NFA du langage {ab}, sans état puits."""
    return ExtendedNFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": {"q1"}}, "q1": {"b": {"q2"}}},
        initial_state="q0",
        final_states={"q2"},
    )


# ----------------------------------------------------------------------
# Composantes fortement connexes
# ----------------------------------------------------------------------

def test_scc_chain_and_cycle():
    expected = frozenset({
        frozenset({"q0"}),
        frozenset({"q1", "q2"}),
        frozenset({"q3"}),
    })
    assert make_cycle_nfa().strongly_connected_components() == expected


def test_scc_single_state():
    dfa = ExtendedDFA(
        states={"q0"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q0"}},
        initial_state="q0",
        final_states={"q0"},
    )
    assert dfa.strongly_connected_components() == frozenset(
        {frozenset({"q0"})}
    )


def test_scc_whole_cycle():
    dfa = ExtendedDFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q1"}, "q1": {"a": "q0"}},
        initial_state="q0",
        final_states={"q0"},
    )
    assert dfa.strongly_connected_components() == frozenset(
        {frozenset({"q0", "q1"})}
    )


def test_scc_partition_covers_all_states():
    nfa = make_cycle_nfa()
    components = nfa.strongly_connected_components()
    assert frozenset().union(*components) == nfa.states
    assert sum(len(component) for component in components) == len(nfa.states)


# ----------------------------------------------------------------------
# Langage fini ou infini
# ----------------------------------------------------------------------

def test_is_finite_finite_languages():
    assert make_partial_dfa().is_finite()
    assert make_dead_end_nfa().is_finite()


def test_is_finite_infinite_languages():
    assert not make_total_dfa().is_finite()
    assert not make_cycle_nfa().is_finite()
    assert not make_ending_with_a_nfa().is_finite()


def test_is_finite_ignores_epsilon_cycles():
    """Une boucle d'ε-transitions ne rend pas le langage infini."""
    nfa = ExtendedNFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a"},
        transitions={"q0": {"": {"q0", "q1"}}, "q1": {"a": {"q2"}}},
        initial_state="q0",
        final_states={"q2"},
    )
    assert nfa.has_cycle()
    assert nfa.is_finite()


def test_is_finite_empty_language():
    dfa = ExtendedDFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q0"}, "q1": {"a": "q1"}},
        initial_state="q0",
        final_states={"q1"},
    )
    assert dfa.is_finite()


# ----------------------------------------------------------------------
# ε-fermeture
# ----------------------------------------------------------------------

def test_epsilon_closure_single_state():
    nfa = make_epsilon_nfa()
    assert nfa.epsilon_closure("q0") == frozenset({"q0", "q1", "q2"})
    assert nfa.epsilon_closure("q3") == frozenset({"q0", "q1", "q2", "q3"})
    assert nfa.epsilon_closure("q2") == frozenset({"q2"})


def test_epsilon_closure_set():
    nfa = make_epsilon_nfa()
    assert nfa.epsilon_closure({"q1", "q3"}) == frozenset(
        {"q0", "q1", "q2", "q3"}
    )
    assert nfa.epsilon_closure(set()) == frozenset()


def test_epsilon_closure_dfa():
    dfa = make_total_dfa()
    assert dfa.epsilon_closure("q0") == frozenset({"q0"})
    assert dfa.epsilon_closure({"q0", "q1"}) == frozenset({"q0", "q1"})


def test_epsilon_closure_errors():
    nfa = make_epsilon_nfa()
    with pytest.raises(ValueError):
        nfa.epsilon_closure("zz")
    with pytest.raises(ValueError):
        nfa.epsilon_closure({"q0", "zz"})


# ----------------------------------------------------------------------
# Trace et reconnaissance d'un mot
# ----------------------------------------------------------------------

def test_trace_dfa():
    dfa = make_total_dfa()
    assert dfa.trace("aa") == (
        frozenset({"q0"}), frozenset({"q1"}), frozenset({"q1"})
    )
    assert dfa.trace("") == (frozenset({"q0"}),)


def test_trace_nfa():
    steps = make_ending_with_a_nfa().trace("aba")
    assert steps == (
        frozenset({"q0"}),
        frozenset({"q0", "q1"}),
        frozenset({"q0"}),
        frozenset({"q0", "q1"}),
    )


def test_trace_epsilon():
    steps = make_epsilon_nfa().trace("a")
    assert steps[0] == frozenset({"q0", "q1", "q2"})
    assert steps[1] == frozenset({"q0", "q1", "q2", "q3"})


def test_trace_blocked_partial_dfa():
    assert make_partial_dfa().trace("ba") == (
        frozenset({"q0"}), frozenset(), frozenset()
    )


def test_trace_unknown_symbol():
    with pytest.raises(ValueError):
        make_total_dfa().trace("c")


def test_accepts_matches_library():
    cases = [
        (make_total_dfa(), {"a"}),
        (make_partial_dfa(), {"a", "b"}),
        (make_ending_with_a_nfa(), {"a", "b"}),
        (make_epsilon_nfa(), {"a"}),
        (make_dead_end_nfa(), {"a", "b"}),
    ]
    for automaton, alphabet in cases:
        for word in words(alphabet):
            assert automaton.accepts(word) == automaton.accepts_input(word)


def test_accepts_empty_word_with_epsilon():
    nfa = ExtendedNFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"": {"q1"}}},
        initial_state="q0",
        final_states={"q1"},
    )
    assert nfa.accepts("")
    assert not nfa.accepts("a")


# ----------------------------------------------------------------------
# Déterminisation
# ----------------------------------------------------------------------

def test_determinize_nfa():
    nfa = make_ending_with_a_nfa()
    dfa = nfa.determinize()
    assert isinstance(dfa, ExtendedDFA)
    assert dfa.states == frozenset({
        frozenset({"q0"}),
        frozenset({"q0", "q1"}),
    })
    assert dfa.is_complete()
    assert same_language(nfa, dfa, {"a", "b"})


def test_determinize_empty_subset():
    nfa = make_ab_nfa()
    dfa = nfa.determinize()
    assert len(dfa.states) == 4
    assert frozenset() in dfa.states
    assert dfa.is_complete()
    assert same_language(nfa, dfa, {"a", "b"})


def test_determinize_epsilon():
    nfa = make_epsilon_nfa()
    dfa = nfa.determinize()
    assert dfa.initial_state == frozenset({"q0", "q1", "q2"})
    assert same_language(nfa, dfa, {"a"})


def test_determinize_dfa_returns_self():
    dfa = make_total_dfa()
    assert dfa.determinize() is dfa


def test_determinize_original_untouched():
    nfa = make_ending_with_a_nfa()
    nfa.determinize()
    assert nfa.states == frozenset({"q0", "q1"})


# ----------------------------------------------------------------------
# Suppression des ε-transitions
# ----------------------------------------------------------------------

def test_remove_epsilon_language():
    nfa = make_epsilon_nfa()
    assert same_language(nfa, nfa.remove_epsilon(), {"a"})


def test_remove_epsilon_no_epsilon_left():
    nfa = make_epsilon_nfa()
    plain = nfa.remove_epsilon()
    assert plain.states == nfa.states
    assert all(
        symbol != ""
        for arrows in plain.transitions.values()
        for symbol in arrows
    )


def test_remove_epsilon_initial_becomes_final():
    nfa = ExtendedNFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"": {"q1"}}},
        initial_state="q0",
        final_states={"q1"},
    )
    plain = nfa.remove_epsilon()
    assert "q0" in plain.final_states
    assert plain.accepts_input("")
    assert not plain.accepts_input("a")


def test_remove_epsilon_dfa_unchanged():
    dfa = make_partial_dfa()
    assert dfa.remove_epsilon() is dfa