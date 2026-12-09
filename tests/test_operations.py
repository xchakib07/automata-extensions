"""Tests des opérations : ensembles, concaténation, étoile, quotients."""

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedNFA
from fabrique import (
    make_ab_nfa,
    make_ab_partial,
    make_empty_dfa,
    make_ends_with_a_nfa,
    make_even_a,
    make_odd_a,
    make_redundant_even_a,
    make_unary_dfa,
    words,
)


def set_operation_pairs():
    """Couples d'automates (DFA, NFA, DFA partiel) de même alphabet."""
    return [
        (make_even_a(), make_ends_with_a_nfa()),
        (make_ab_partial("q"), make_ends_with_a_nfa()),
        (make_ends_with_a_nfa(), make_even_a()),
        (make_redundant_even_a(), make_odd_a()),
    ]


def operation_cases():
    """Automates variés pour les quotients et l'étoile."""
    return [
        make_even_a(),
        make_ends_with_a_nfa(),
        make_ab_partial("q"),
        make_ab_nfa(),
        make_redundant_even_a(),
    ]


def concatenated(first, second, word):
    """Définition : un mot est dans L1·L2 s'il se coupe en deux morceaux."""
    return any(
        first.accepts_input(word[:cut]) and second.accepts_input(word[cut:])
        for cut in range(len(word) + 1)
    )


def in_star(automaton, word):
    """Définition : un mot est dans L* s'il se découpe en mots de L."""
    if word == "":
        return True
    return any(
        automaton.accepts_input(word[:cut]) and in_star(automaton, word[cut:])
        for cut in range(1, len(word) + 1)
    )


# ----------------------------------------------------------------------
# Union, intersection, différence
# ----------------------------------------------------------------------

def test_language_union():
    for first, second in set_operation_pairs():
        result = first.language_union(second)
        assert all(
            result.accepts_input(word)
            == (first.accepts_input(word) or second.accepts_input(word))
            for word in words()
        )


def test_language_intersection():
    for first, second in set_operation_pairs():
        result = first.language_intersection(second)
        assert all(
            result.accepts_input(word)
            == (first.accepts_input(word) and second.accepts_input(word))
            for word in words()
        )


def test_language_difference():
    for first, second in set_operation_pairs():
        result = first.language_difference(second)
        assert all(
            result.accepts_input(word)
            == (first.accepts_input(word) and not second.accepts_input(word))
            for word in words()
        )


def test_set_operations_return_complete_dfa():
    first, second = make_ab_partial("q"), make_ends_with_a_nfa()
    for result in (
        first.language_union(second),
        first.language_intersection(second),
        first.language_difference(second),
    ):
        assert isinstance(result, ExtendedDFA)
        assert result.is_complete()


def test_set_operations_alphabet_mismatch():
    other = make_unary_dfa()
    with pytest.raises(ValueError):
        make_even_a().language_union(other)
    with pytest.raises(ValueError):
        make_even_a().language_intersection(other)
    with pytest.raises(ValueError):
        make_even_a().language_difference(other)


def test_union_with_complement_is_universal():
    nfa = make_ends_with_a_nfa()
    assert nfa.language_union(nfa.complement()).is_universal()


def test_intersection_with_complement_is_empty():
    dfa = make_even_a()
    assert dfa.language_intersection(dfa.complement()).is_empty()


def test_difference_with_itself_is_empty():
    nfa = make_ends_with_a_nfa()
    assert nfa.language_difference(nfa).is_empty()


def test_difference_with_empty_language():
    result = make_even_a().language_difference(make_empty_dfa())
    assert result.language_equals(make_even_a())


def test_de_morgan():
    first, second = make_even_a(), make_ends_with_a_nfa()
    left = first.language_union(second).complement()
    right = first.complement().language_intersection(second.complement())
    assert left.language_equals(right)


def test_set_operations_reject_foreign_object():
    with pytest.raises(TypeError):
        make_even_a().language_union(object())


# ----------------------------------------------------------------------
# Concaténation
# ----------------------------------------------------------------------

def test_concatenation_ab_twice():
    ab = make_ab_nfa()
    twice = ab.concatenation(ab)
    assert isinstance(twice, ExtendedNFA)
    assert twice.accepts_input("abab")
    assert not twice.accepts_input("ab")
    assert not twice.accepts_input("")


def test_concatenation_matches_definition():
    pairs = [
        (make_even_a(), make_ends_with_a_nfa()),
        (make_ab_partial("q"), make_even_a()),
        (make_ends_with_a_nfa(), make_ab_nfa()),
        (make_even_a(), make_odd_a()),
    ]
    for first, second in pairs:
        result = first.concatenation(second)
        assert all(
            result.accepts_input(word) == concatenated(first, second, word)
            for word in words()
        )


def test_concatenation_keeps_states_apart():
    result = make_even_a().concatenation(make_even_a())
    assert len(result.states) == 4
    assert (0, "e") in result.states
    assert (1, "e") in result.states


def test_concatenation_with_empty_language():
    assert make_even_a().concatenation(make_empty_dfa()).is_empty()
    assert make_empty_dfa().concatenation(make_even_a()).is_empty()


def test_concatenation_different_alphabets():
    first, second = make_even_a(), make_unary_dfa()
    result = first.concatenation(second)
    assert result.input_symbols == frozenset({"a", "b"})
    assert all(
        result.accepts_input(word) == concatenated(first, second, word)
        for word in words(("a",))
    )


def test_concatenation_keeps_originals_untouched():
    first, second = make_even_a(), make_ab_nfa()
    first.concatenation(second)
    assert first.states == frozenset({"e", "o"})
    assert second.states == frozenset({"q0", "q1", "q2"})
    assert second.final_states == frozenset({"q2"})


# ----------------------------------------------------------------------
# Étoile de Kleene
# ----------------------------------------------------------------------

def test_star_matches_definition():
    cases = operation_cases() + [make_empty_dfa()]
    for automaton in cases:
        star = automaton.star()
        assert isinstance(star, ExtendedNFA)
        assert all(
            star.accepts_input(word) == in_star(automaton, word)
            for word in words(max_len=4)
        )


def test_star_ab():
    star = make_ab_nfa().star()
    assert star.accepts_input("")
    assert star.accepts_input("ab")
    assert star.accepts_input("abab")
    assert not star.accepts_input("aba")
    assert not star.accepts_input("ba")


def test_star_of_empty_language():
    star = make_empty_dfa().star()
    assert star.accepts_input("")
    assert not star.accepts_input("a")


def test_star_fresh_state_name():
    dfa = ExtendedDFA(
        states={"init", "x"},
        input_symbols={"a"},
        transitions={"init": {"a": "x"}, "x": {"a": "x"}},
        initial_state="init",
        final_states={"x"},
    )
    star = dfa.star()
    assert "init_1" in star.states
    assert len(star.states) == 3
    assert star.accepts_input("")


def test_star_is_idempotent():
    ab = make_ab_nfa()
    assert ab.star().star().language_equals(ab.star())


def test_star_keeps_original_untouched():
    ab = make_ab_nfa()
    ab.star()
    assert ab.states == frozenset({"q0", "q1", "q2"})
    assert ab.final_states == frozenset({"q2"})
    assert ab.initial_state == "q0"


# ----------------------------------------------------------------------
# Quotient à gauche
# ----------------------------------------------------------------------

def test_quotient_left_matches_definition():
    for automaton in operation_cases():
        for prefix in words(max_len=2):
            quotient = automaton.quotient_left(prefix)
            for suffix in words(max_len=4):
                assert quotient.accepts_input(suffix) == (
                    automaton.accepts_input(prefix + suffix)
                )


def test_quotient_left_blocked_partial_dfa():
    quotient = make_ab_partial("q").quotient_left("b")
    assert isinstance(quotient, ExtendedDFA)
    assert quotient.is_empty()


def test_quotient_left_result_types():
    assert isinstance(make_even_a().quotient_left("a"), ExtendedDFA)
    assert isinstance(make_ends_with_a_nfa().quotient_left("a"), ExtendedNFA)


def test_quotient_left_unknown_symbol():
    with pytest.raises(ValueError):
        make_even_a().quotient_left("c")


def test_quotient_left_empty_word():
    dfa = make_even_a()
    assert dfa.quotient_left("").language_equals(dfa)


def test_quotient_left_even_a_is_odd_a():
    assert make_even_a().quotient_left("a").language_equals(make_odd_a())
    assert make_even_a().quotient_left(("a",)).language_equals(make_odd_a())


def test_quotient_left_keeps_original_untouched():
    dfa = make_even_a()
    dfa.quotient_left("a")
    assert dfa.initial_state == "e"
    assert dfa.states == frozenset({"e", "o"})


# ----------------------------------------------------------------------
# Quotient à droite
# ----------------------------------------------------------------------

def test_quotient_right_matches_definition():
    for automaton in operation_cases():
        for suffix in words(max_len=2):
            quotient = automaton.quotient_right(suffix)
            for prefix in words(max_len=4):
                assert quotient.accepts_input(prefix) == (
                    automaton.accepts_input(prefix + suffix)
                )


def test_quotient_right_even_a_is_odd_a():
    assert make_even_a().quotient_right("a").language_equals(make_odd_a())


def test_quotient_right_result_type():
    assert isinstance(make_even_a().quotient_right("a"), ExtendedNFA)


def test_quotient_right_unknown_symbol():
    with pytest.raises(ValueError):
        make_even_a().quotient_right("c")


def test_quotient_right_empty_word():
    dfa = make_even_a()
    assert dfa.quotient_right("").language_equals(dfa)


def test_quotient_right_keeps_original_untouched():
    dfa = make_even_a()
    dfa.quotient_right("a")
    assert dfa.initial_state == "e"
    assert dfa.states == frozenset({"e", "o"})