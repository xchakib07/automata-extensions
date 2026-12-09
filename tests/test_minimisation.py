"""Tests de la minimisation : distinguables, classes, is_minimal, minimize."""

import pytest

from fabrique import (
    make_ab_partial,
    make_all_words_dfa,
    make_empty_dfa,
    make_ends_with_a_nfa,
    make_even_a,
    make_even_a_with_unreachable,
    make_redundant_even_a,
    same_language,
)


# ----------------------------------------------------------------------
# États distinguables
# ----------------------------------------------------------------------

def test_distinguishable_pairs_redundant_automaton():
    pairs = make_redundant_even_a().distinguishable_pairs()
    assert pairs == frozenset({
        frozenset({"e1", "o"}),
        frozenset({"e2", "o"}),
    })


def test_distinguishable_pairs_partial_dfa():
    # Le puits ajouté par la complétion donne 4 états, tous distinguables.
    assert len(make_ab_partial("q").distinguishable_pairs()) == 6


def test_distinguishable_pairs_single_state():
    assert make_all_words_dfa().distinguishable_pairs() == frozenset()


def test_distinguishable_pairs_nfa():
    # Le NFA est déterminisé en 2 états distinguables.
    assert len(make_ends_with_a_nfa().distinguishable_pairs()) == 1


# ----------------------------------------------------------------------
# Classes d'équivalence
# ----------------------------------------------------------------------

def test_equivalence_classes_redundant():
    classes = make_redundant_even_a().equivalence_classes()
    assert classes == frozenset({
        frozenset({"e1", "e2"}),
        frozenset({"o"}),
    })


def test_equivalence_classes_all_singletons():
    classes = make_even_a().equivalence_classes()
    assert classes == frozenset({frozenset({"e"}), frozenset({"o"})})


def test_equivalence_classes_cover_all_states():
    redundant = make_redundant_even_a()
    classes = redundant.equivalence_classes()
    assert frozenset().union(*classes) == redundant.states
    assert sum(len(group) for group in classes) == len(redundant.states)


# ----------------------------------------------------------------------
# Test de minimalité
# ----------------------------------------------------------------------

def test_is_minimal_true_cases():
    assert make_even_a().is_minimal()
    assert make_all_words_dfa().is_minimal()
    assert make_redundant_even_a().minimize().is_minimal()


def test_is_minimal_redundant_automaton():
    assert not make_redundant_even_a().is_minimal()


def test_is_minimal_partial_dfa():
    assert not make_ab_partial("q").is_minimal()


def test_is_minimal_unreachable_state():
    assert not make_even_a_with_unreachable().is_minimal()


def test_is_minimal_rejects_nfa():
    with pytest.raises(TypeError):
        make_ends_with_a_nfa().is_minimal()


# ----------------------------------------------------------------------
# Minimisation
# ----------------------------------------------------------------------

def test_minimize_redundant():
    redundant = make_redundant_even_a()
    small = redundant.minimize()
    assert len(small.states) == 2
    assert same_language(redundant, small)


def test_minimize_is_idempotent():
    once = make_redundant_even_a().minimize()
    assert once.minimize().is_isomorphic(once)


def test_minimize_nfa():
    nfa = make_ends_with_a_nfa()
    small = nfa.minimize()
    assert len(small.states) == 2
    assert small.is_minimal()
    assert same_language(nfa, small)


def test_minimize_partial_dfa():
    partial = make_ab_partial("q")
    small = partial.minimize()
    assert len(small.states) == 4
    assert small.is_minimal()
    assert same_language(partial, small)


def test_minimize_empty_language():
    empty = make_empty_dfa()
    small = empty.minimize()
    assert len(small.states) == 1
    assert small.final_states == frozenset()
    assert small.is_empty()
    assert same_language(empty, small)


def test_minimize_removes_unreachable_states():
    small = make_even_a_with_unreachable().minimize()
    assert len(small.states) == 2
    assert same_language(make_even_a(), small)


def test_minimize_result_is_isomorphic_to_minimal_dfa():
    small = make_redundant_even_a().minimize()
    assert make_even_a().is_isomorphic(small)


def test_minimize_keeps_original_untouched():
    redundant = make_redundant_even_a()
    redundant.minimize()
    assert len(redundant.states) == 3


def test_minimize_universal_language():
    small = make_all_words_dfa().minimize()
    assert len(small.states) == 1
    assert small.final_states == frozenset({"q0"})
    assert small.accepts_input("abba")


def test_minimize_canonical_names():
    small = make_redundant_even_a().minimize()
    assert small.states == frozenset({"q0", "q1"})
    assert small.initial_state == "q0"


def test_minimize_language_equals_original():
    nfa = make_ends_with_a_nfa()
    assert nfa.language_equals(nfa.minimize())