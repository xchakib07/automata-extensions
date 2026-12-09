"""Tests des grammaires régulières, des arbres de dérivation et de to_grammar."""

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedGNFA
from automata_extensions.grammar import ParseTree, RegularGrammar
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
    words,
)

AB = {"a", "b"}


def make_grammar():
    """Grammaire du langage (aa|b)*."""
    return RegularGrammar.parse("S -> a A | b S | ε\nA -> a S")


def automaton_cases():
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
        parse("(ab)*").to_nfa(alphabet=AB),
        parse("a*b|ba").to_nfa(alphabet=AB),
    ]


# ----------------------------------------------------------------------
# Lecture et affichage
# ----------------------------------------------------------------------

def test_parse_grammar():
    grammar = make_grammar()
    assert grammar.variables == frozenset({"S", "A"})
    assert grammar.terminals == frozenset({"a", "b"})
    assert grammar.start == "S"
    assert len(grammar.rules) == 4


def test_parse_round_trip():
    grammar = make_grammar()
    assert RegularGrammar.parse(str(grammar)) == grammar
    assert str(grammar) == "S -> ε | a A | b S\nA -> a S"


def test_parse_errors():
    for text in [
        "",
        "S a A",
        "S -> a b",
        "S -> A a\nA -> a",
        "S -> a A | ",
        "S -> a A",
        "S -> ε a",
        "S T -> a",
    ]:
        with pytest.raises(ValueError):
            RegularGrammar.parse(text)


def test_invalid_grammars():
    with pytest.raises(ValueError):
        RegularGrammar({"S"}, {"a"}, {("S", ("a", "a"))}, "S")
    with pytest.raises(ValueError):
        RegularGrammar({"S"}, {"a"}, {("T", ())}, "S")
    with pytest.raises(ValueError):
        RegularGrammar({"S"}, {"a"}, {("S", ())}, "T")
    with pytest.raises(ValueError):
        RegularGrammar({"S"}, {"S"}, {("S", ())}, "S")
    with pytest.raises(ValueError):
        RegularGrammar({"S"}, {"ε"}, {("S", ())}, "S")


def test_rules_of():
    grammar = make_grammar()
    assert grammar.rules_of("S") == ((), ("a", "A"), ("b", "S"))
    assert grammar.rules_of("A") == (("a", "S"),)


# ----------------------------------------------------------------------
# Mots engendrés et arbres de dérivation
# ----------------------------------------------------------------------

def test_accepts_words():
    grammar = make_grammar()
    for word in ["", "b", "aa", "baab", "aabb"]:
        assert grammar.accepts(word)
    for word in ["a", "ab", "aba", "c"]:
        assert not grammar.accepts(word)
    assert grammar.accepts(("b", "b"))


def test_accepts_matches_regex():
    grammar = make_grammar()
    regex = parse("(aa|b)*")
    for word in words():
        assert grammar.accepts(word) == regex.matches(word)


def test_derivation_tree_structure():
    tree = make_grammar().derivation_tree("baa")
    assert tree.label == "S"
    assert tree.word() == "baa"
    assert tree.depth() == 4
    assert tree.size() == 8
    assert tree.children[0] == ParseTree("b")
    assert tree.children[1].label == "S"


def test_derivation_tree_none():
    grammar = make_grammar()
    for word in ["a", "c", "aba"]:
        assert grammar.derivation_tree(word) is None


def test_derivation_sentential_forms():
    grammar = make_grammar()
    assert grammar.derivation("baa") == (
        "S", "b S", "b a A", "b a a S", "b a a",
    )
    assert grammar.derivation("") == ("S", "ε")
    assert grammar.derivation("b") == ("S", "b S", "b")
    assert grammar.derivation("a") is None


def test_tree_to_dot():
    dot = make_grammar().derivation_tree("baa").to_dot()
    assert dot.startswith("digraph tree {")
    assert dot.endswith("}\n")
    assert 'n0 [label="S", shape=ellipse];' in dot
    assert 'n1 [label="b", shape=plaintext];' in dot
    assert 'n7 [label="ε", shape=plaintext];' in dot
    assert "n0 -> n1;" in dot
    assert "n0 -> n2;" in dot
    assert "n8" not in dot


def test_tree_to_text():
    lines = make_grammar().derivation_tree("baa").to_text().splitlines()
    assert lines[0] == "S"
    assert lines[1] == "  b"
    assert len(lines) == 8
    assert lines[-1] == "        ε"


# ----------------------------------------------------------------------
# Grammaire vers automate
# ----------------------------------------------------------------------

def test_to_nfa_structure():
    nfa = make_grammar().to_nfa()
    assert nfa.states == frozenset({"S", "A"})
    assert nfa.initial_state == "S"
    assert nfa.final_states == frozenset({"S"})
    assert nfa.transitions["S"] == {
        "a": frozenset({"A"}),
        "b": frozenset({"S"}),
    }


def test_to_nfa_terminal_rule():
    nfa = RegularGrammar.parse("S -> a").to_nfa()
    assert nfa.states == frozenset({"S", "F"})
    assert nfa.final_states == frozenset({"F"})
    assert nfa.accepts_input("a")
    assert not nfa.accepts_input("")
    assert not nfa.accepts_input("aa")


def test_to_nfa_fresh_final_state():
    nfa = RegularGrammar.parse("F -> a F | a").to_nfa()
    assert nfa.states == frozenset({"F", "F_1"})
    assert nfa.accepts_input("aaa")
    assert not nfa.accepts_input("")


def test_to_nfa_agrees_with_derivations():
    grammar = make_grammar()
    nfa = grammar.to_nfa()
    for word in words():
        assert nfa.accepts_input(word) == grammar.accepts(word)


def test_to_dfa():
    grammar = make_grammar()
    dfa = grammar.to_dfa()
    assert isinstance(dfa, ExtendedDFA)
    assert dfa.is_complete()
    for word in words():
        assert dfa.accepts_input(word) == grammar.accepts(word)


# ----------------------------------------------------------------------
# Automate vers grammaire
# ----------------------------------------------------------------------

def test_to_grammar_even_a():
    expected = RegularGrammar.parse("e -> a o | b e | ε\no -> a e | b o")
    assert make_even_a().to_grammar() == expected


def test_to_grammar_round_trip():
    for automaton in automaton_cases():
        grammar = automaton.to_grammar()
        assert grammar.to_nfa().language_equals(automaton)
        for word in words():
            assert grammar.accepts(word) == automaton.accepts_input(word)


def test_to_grammar_fallback_names():
    dfa = ExtendedDFA(
        states={"a", "b"},
        input_symbols={"a", "b"},
        transitions={"a": {"a": "b", "b": "a"}, "b": {"a": "a", "b": "b"}},
        initial_state="a",
        final_states={"b"},
    )
    grammar = dfa.to_grammar()
    assert grammar.variables == frozenset({"X0", "X1"})
    assert grammar.start == "X0"
    assert ("X1", ()) in grammar.rules
    assert grammar.to_nfa().language_equals(dfa)


def test_to_grammar_rejects_gnfa():
    gnfa = ExtendedGNFA.from_nfa(make_ab_nfa())
    with pytest.raises(TypeError):
        gnfa.to_grammar()


def test_to_grammar_keeps_original_untouched():
    dfa = make_redundant_even_a()
    dfa.to_grammar()
    assert dfa.states == frozenset({"e1", "e2", "o"})
    assert dfa.initial_state == "e1"