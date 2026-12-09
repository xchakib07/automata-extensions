"""Tests des classes de Myhill-Nerode et de l'automate des quotients."""

import pytest

from automata_extensions.fa.mixins.residuels import NerodeClass
from automata_extensions.regex import parse
from fabrique import (
    make_ab_partial,
    make_all_words_dfa,
    make_empty_dfa,
    make_ends_with_a_nfa,
    make_even_a,
    make_even_a_with_unreachable,
    make_odd_a,
    make_redundant_even_a,
    same_language,
    words,
)

AB = {"a", "b"}


def cases():
    """Automates variés : DFA, NFA, partiel, vide, universel, avec ε."""
    return [
        make_even_a(),
        make_odd_a(),
        make_redundant_even_a(),
        make_ends_with_a_nfa(),
        make_ab_partial("q"),
        make_all_words_dfa(),
        make_empty_dfa(),
        make_even_a_with_unreachable(),
        parse("(ab)*").to_nfa(alphabet=AB),
    ]


def summary(classes):
    """Liste des couples (représentant, final) d'une suite de classes."""
    return [(c.representative, c.is_final) for c in classes]


# ----------------------------------------------------------------------
# Classes de Myhill-Nerode
# ----------------------------------------------------------------------

def test_nerode_classes_even_a():
    assert make_even_a().nerode_classes() == (
        NerodeClass("", True),
        NerodeClass("a", False),
    )


def test_nerode_classes_partial_dfa():
    classes = make_ab_partial("q").nerode_classes()
    assert summary(classes) == [
        ("", False), ("a", False), ("b", False), ("ab", True),
    ]


def test_nerode_classes_nfa():
    classes = make_ends_with_a_nfa().nerode_classes()
    assert summary(classes) == [("", False), ("a", True)]


def test_nerode_classes_trivial_languages():
    assert summary(make_empty_dfa().nerode_classes()) == [("", False)]
    assert summary(make_all_words_dfa().nerode_classes()) == [("", True)]


def test_nerode_index_matches_minimal_dfa():
    for automaton in cases():
        assert automaton.nerode_index() == len(automaton.minimize().states)


def test_nerode_class_of():
    even = make_even_a()
    assert even.nerode_class_of("bab") == NerodeClass("a", False)
    assert even.nerode_class_of("") == NerodeClass("", True)
    partial = make_ab_partial("q")
    assert partial.nerode_class_of("ab") == NerodeClass("ab", True)
    assert partial.nerode_class_of("bbb") == NerodeClass("b", False)
    assert partial.nerode_class_of("aab") == NerodeClass("b", False)
    assert partial.nerode_class_of(("a",)) == NerodeClass("a", False)


def test_nerode_class_of_unknown_symbol():
    with pytest.raises(ValueError):
        make_even_a().nerode_class_of("c")


def test_nerode_equivalent():
    even = make_even_a()
    assert even.nerode_equivalent("aa", "b")
    assert even.nerode_equivalent("a", "ab")
    assert not even.nerode_equivalent("", "a")
    partial = make_ab_partial("q")
    assert partial.nerode_equivalent("b", "aa")
    assert not partial.nerode_equivalent("a", "ab")


def test_nerode_equivalence_matches_quotients():
    for automaton in (
        make_even_a(),
        make_ab_partial("q"),
        make_ends_with_a_nfa(),
        make_redundant_even_a(),
    ):
        for first in words(max_len=2):
            for second in words(max_len=2):
                same_quotient = all(
                    automaton.accepts_input(first + suffix)
                    == automaton.accepts_input(second + suffix)
                    for suffix in words(max_len=4)
                )
                assert automaton.nerode_equivalent(first, second) == same_quotient


# ----------------------------------------------------------------------
# Automate résiduel
# ----------------------------------------------------------------------

def test_residual_automaton_language():
    for automaton in cases():
        assert same_language(automaton, automaton.residual_automaton())


def test_residual_automaton_states_named_by_representatives():
    residual = make_ab_partial("q").residual_automaton()
    assert residual.states == frozenset({"ε", "a", "b", "ab"})
    assert residual.initial_state == "ε"
    assert residual.final_states == frozenset({"ab"})
    assert residual.transitions["ε"] == {"a": "a", "b": "b"}
    assert residual.transitions["a"] == {"a": "b", "b": "ab"}
    assert residual.transitions["ab"] == {"a": "b", "b": "b"}


def test_residual_automaton_even_a():
    residual = make_even_a().residual_automaton()
    assert residual.states == frozenset({"ε", "a"})
    assert residual.final_states == frozenset({"ε"})


def test_residual_automaton_is_minimal_and_isomorphic_to_minimize():
    for automaton in cases():
        residual = automaton.residual_automaton()
        assert residual.is_minimal()
        assert residual.is_isomorphic(automaton.minimize())


def test_residual_automaton_keeps_original_untouched():
    redundant = make_redundant_even_a()
    redundant.residual_automaton()
    redundant.nerode_classes()
    assert redundant.states == frozenset({"e1", "e2", "o"})
    assert redundant.initial_state == "e1"