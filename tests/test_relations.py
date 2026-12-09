"""Tests des relations : produit, inclusion, égalité, isomorphisme."""

import pytest

from automata_extensions.fa import ExtendedDFA
from fabrique import (
    make_ab_nfa,
    make_ab_partial,
    make_all_words_dfa,
    make_empty_dfa,
    make_empty_dfa_single_state,
    make_ends_with_a_nfa,
    make_even_a,
    make_odd_a,
    make_redundant_even_a,
    make_renamed_even_a,
    make_unary_dfa,
    make_variant_even_a,
    words,
)


# ----------------------------------------------------------------------
# Produit cartésien
# ----------------------------------------------------------------------

def test_product_intersection():
    first, second = make_even_a(), make_ends_with_a_nfa()
    both = first.product(second)
    assert all(
        both.accepts_input(word)
        == (first.accepts_input(word) and second.accepts_input(word))
        for word in words()
    )


def test_product_custom_acceptance():
    first, second = make_even_a(), make_ends_with_a_nfa()
    either = first.product(second, lambda left, right: left or right)
    assert all(
        either.accepts_input(word)
        == (first.accepts_input(word) or second.accepts_input(word))
        for word in words()
    )


def test_product_keeps_only_reachable_pairs():
    pairs = make_even_a().product(make_even_a()).states
    assert pairs == frozenset({("e", "e"), ("o", "o")})


def test_product_is_a_complete_dfa():
    result = make_ab_partial("q").product(make_ends_with_a_nfa())
    assert isinstance(result, ExtendedDFA)
    assert result.is_complete()


def test_product_alphabet_mismatch():
    with pytest.raises(ValueError):
        make_even_a().product(make_unary_dfa())


def test_product_rejects_foreign_object():
    with pytest.raises(TypeError):
        make_even_a().product(object())


# ----------------------------------------------------------------------
# Inclusion
# ----------------------------------------------------------------------

def test_language_subset_true_cases():
    assert make_even_a().language_subset(make_all_words_dfa())
    assert make_empty_dfa().language_subset(make_even_a())
    assert make_ends_with_a_nfa().language_subset(make_all_words_dfa())
    assert make_even_a().language_subset(make_redundant_even_a())


def test_language_subset_false_cases():
    assert not make_all_words_dfa().language_subset(make_even_a())
    assert not make_even_a().language_subset(make_ends_with_a_nfa())
    assert not make_ends_with_a_nfa().language_subset(make_even_a())


def test_language_subset_is_reflexive():
    assert make_even_a().language_subset(make_even_a())
    assert make_ends_with_a_nfa().language_subset(make_ends_with_a_nfa())


def test_language_subset_alphabet_mismatch():
    with pytest.raises(ValueError):
        make_even_a().language_subset(make_unary_dfa())


# ----------------------------------------------------------------------
# Égalité et disjonction
# ----------------------------------------------------------------------

def test_language_equals_redundant_automaton():
    assert make_even_a().language_equals(make_redundant_even_a())


def test_language_equals_nfa_and_its_determinization():
    nfa = make_ends_with_a_nfa()
    assert nfa.language_equals(nfa.determinize())


def test_language_equals_different_languages():
    assert not make_even_a().language_equals(make_ends_with_a_nfa())
    assert not make_even_a().language_equals(make_odd_a())


def test_language_equals_is_symmetric():
    first, second = make_even_a(), make_redundant_even_a()
    assert first.language_equals(second) == second.language_equals(first)
    first, second = make_even_a(), make_odd_a()
    assert first.language_equals(second) == second.language_equals(first)


def test_language_equals_empty_languages():
    assert make_empty_dfa().language_equals(make_empty_dfa_single_state())


def test_language_equals_partial_dfa_and_nfa():
    assert make_ab_partial("q").language_equals(make_ab_nfa())


def test_language_disjoint_with_complement():
    even = make_even_a()
    assert even.language_disjoint(even.complement())


def test_language_disjoint_overlapping_languages():
    # « aa » est dans les deux langages.
    assert not make_even_a().language_disjoint(make_ends_with_a_nfa())


def test_language_disjoint_empty_language():
    assert make_empty_dfa().language_disjoint(make_all_words_dfa())


# ----------------------------------------------------------------------
# Isomorphisme
# ----------------------------------------------------------------------

def test_is_isomorphic_renamed_automaton():
    assert make_even_a().is_isomorphic(make_renamed_even_a())


def test_is_isomorphic_partial_dfa():
    assert make_ab_partial("p").is_isomorphic(make_ab_partial("r"))


def test_is_isomorphic_is_symmetric():
    first, second = make_even_a(), make_renamed_even_a()
    assert first.is_isomorphic(second) == second.is_isomorphic(first)


def test_is_isomorphic_different_number_of_states():
    assert not make_even_a().is_isomorphic(make_redundant_even_a())


def test_is_isomorphic_different_final_states():
    assert not make_even_a().is_isomorphic(make_odd_a())


def test_is_isomorphic_different_transitions():
    assert not make_even_a().is_isomorphic(make_variant_even_a())


def test_is_isomorphic_different_alphabet():
    assert not make_even_a().is_isomorphic(make_unary_dfa())


def test_is_isomorphic_rejects_nfa():
    with pytest.raises(TypeError):
        make_even_a().is_isomorphic(make_ends_with_a_nfa())