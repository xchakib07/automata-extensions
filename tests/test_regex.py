"""Tests des expressions rationnelles : lecture, dérivées, Thompson, DFA."""

import re

import pytest

from automata_extensions.fa import ExtendedDFA
from automata_extensions.regex import (
    EMPTY,
    EPSILON,
    Symbol,
    make_concat,
    make_star,
    make_union,
    parse,
    regex_to_dfa,
    regex_to_nfa,
)
from fabrique import words

AB = {"a", "b"}
SAMPLES = [
    "a", "ab", "a|b", "(a|b)*abb", "a*b*", "(ab)*", "a?b+", "ε", "∅",
    "(a|ε)b", "(a*b)*", "a*|b*", "(a|b)*a(a|b)",
]


# ----------------------------------------------------------------------
# Lecture et affichage
# ----------------------------------------------------------------------

def test_parse_symbol_and_str():
    assert parse("a") == Symbol("a")
    assert str(parse("a")) == "a"
    assert str(parse("a|b")) == "a|b"
    assert str(parse("(a|b)*abb")) == "(a|b)*abb"


def test_parse_precedence():
    expected = make_union(
        Symbol("a"), make_concat(Symbol("b"), make_star(Symbol("c")))
    )
    assert parse("a|bc*") == expected


def test_parse_round_trip():
    for text in SAMPLES + ["a|b|c", "(a|bc)*d"]:
        assert parse(str(parse(text))) == parse(text)


def test_parse_normal_forms():
    assert parse("b|a|b") == parse("a|b")
    assert str(parse("b|a|b")) == "a|b"
    assert parse("a|a") == parse("a")
    assert parse("εa") == parse("a")
    assert parse("∅a") == EMPTY
    assert parse("a∅|b") == parse("b")
    assert parse("(a*)*") == parse("a*")
    assert parse("∅*") == EPSILON
    assert parse("()") == EPSILON
    assert parse("(a|b)|c") == parse("a|(b|c)")


def test_parse_plus_and_optional():
    assert parse("a+") == parse("aa*")
    assert parse("a?") == parse("a|ε")


def test_parse_escape():
    assert parse("\\*") == Symbol("*")
    assert str(Symbol("*")) == "\\*"
    assert parse("a\\|b") == make_concat(Symbol("a"), Symbol("|"), Symbol("b"))


def test_parse_spaces():
    assert parse("a b | c") == parse("ab|c")


def test_parse_errors():
    for text in ["(a", "a)", "*a", "a|*", "\\", "(a|b))"]:
        with pytest.raises(ValueError):
            parse(text)


def test_repr():
    assert repr(parse("a|b")) == "Regex('a|b')"


# ----------------------------------------------------------------------
# Dérivées de Brzozowski
# ----------------------------------------------------------------------

def test_nullable():
    expected = {
        "ε": True, "∅": False, "a": False, "a*": True, "a|ε": True,
        "ab": False, "a*b*": True, "(a|b)*": True, "a+": False,
    }
    for text, value in expected.items():
        assert parse(text).nullable() == value


def test_derivative_symbol():
    assert parse("a").derivative("a") == EPSILON
    assert parse("a").derivative("b") == EMPTY


def test_derivative_union():
    assert parse("a|b").derivative("a") == EPSILON


def test_derivative_concat():
    assert parse("ab").derivative("a") == Symbol("b")
    assert parse("ab").derivative("b") == EMPTY


def test_derivative_nullable_head():
    assert parse("a*b").derivative("b") == EPSILON
    assert parse("a*b").derivative("a") == parse("a*b")


def test_derivative_star():
    assert parse("a*").derivative("a") == parse("a*")
    assert parse("(ab)*").derivative("a") == parse("b(ab)*")


def test_matches_known_words():
    regex = parse("(a|b)*abb")
    for word in ["abb", "aabb", "babb", "ababb"]:
        assert regex.matches(word)
    for word in ["", "ab", "abba", "abab"]:
        assert not regex.matches(word)
    assert str(parse("abc").derivative_word("ab")) == "c"


def test_matches_agree_with_python_re():
    for text in SAMPLES:
        if "ε" in text or "∅" in text:
            continue
        regex = parse(text)
        for word in words():
            assert regex.matches(word) == bool(re.fullmatch(text, word))


def test_matches_agree_with_automata():
    for text in SAMPLES:
        regex = parse(text)
        nfa = regex.to_nfa(alphabet=AB)
        dfa = regex.to_dfa(alphabet=AB)
        for word in words():
            expected = regex.matches(word)
            assert nfa.accepts_input(word) == expected
            assert dfa.accepts_input(word) == expected


# ----------------------------------------------------------------------
# Construction de Thompson
# ----------------------------------------------------------------------

def test_thompson_single_symbol():
    nfa = parse("a").to_nfa()
    assert nfa.states == frozenset({0, 1})
    assert nfa.initial_state == 0
    assert nfa.final_states == frozenset({1})
    assert nfa.transitions[0] == {"a": frozenset({1})}
    assert nfa.transitions[1] == {}


def test_thompson_state_counts():
    counts = {"a": 2, "ab": 6, "a|b": 6, "a*": 4, "ε": 2, "∅": 2}
    for text, expected in counts.items():
        nfa = parse(text).to_nfa(alphabet={"a", "b"})
        assert len(nfa.states) == expected


def test_to_nfa_alphabet():
    nfa = parse("a").to_nfa(alphabet={"a", "b"})
    assert nfa.input_symbols == frozenset({"a", "b"})
    with pytest.raises(ValueError):
        parse("ab").to_nfa(alphabet={"a"})


def test_to_nfa_uses_epsilon_transitions():
    nfa = parse("a|b").to_nfa()
    assert any("" in arrows for arrows in nfa.transitions.values())


def test_regex_to_nfa_and_dfa_functions():
    assert regex_to_nfa("ab").accepts_input("ab")
    assert not regex_to_nfa("ab").accepts_input("a")
    assert regex_to_nfa(parse("a*")).accepts_input("aaa")
    assert regex_to_dfa("a|b").accepts_input("b")
    assert not regex_to_dfa("a|b").accepts_input("ab")


# ----------------------------------------------------------------------
# Automate des dérivées
# ----------------------------------------------------------------------

def test_to_dfa_complete_and_finite():
    dfa = parse("(a|b)*abb").to_dfa()
    assert isinstance(dfa, ExtendedDFA)
    assert dfa.is_complete()
    assert len(dfa.states) <= 20
    assert len(dfa.minimize().states) == 4


def test_to_dfa_dead_state():
    dfa = parse("ab").to_dfa()
    assert len(dfa.states) == 4
    assert EMPTY in dfa.states
    assert dfa.initial_state == parse("ab")
    assert dfa.final_states == frozenset({EPSILON})


def test_to_dfa_max_states_guard():
    with pytest.raises(RuntimeError):
        parse("(a|b)*abb").to_dfa(max_states=2)


def test_to_dfa_extra_symbol():
    dfa = parse("a").to_dfa(alphabet={"a", "b"})
    assert dfa.is_complete()
    assert dfa.accepts_input("a")
    assert not dfa.accepts_input("b")
    assert not dfa.accepts_input("ab")


def test_to_dfa_same_language_as_nfa():
    for text in SAMPLES:
        regex = parse(text)
        nfa = regex.to_nfa(alphabet=AB)
        dfa = regex.to_dfa(alphabet=AB)
        assert nfa.language_equals(dfa)