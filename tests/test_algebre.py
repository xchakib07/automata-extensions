"""Tests des morphismes, des quotients d'automates et du monoïde syntaxique."""

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedGNFA
from automata_extensions.regex import parse
from fabrique import (
    make_ab_nfa,
    make_ab_partial,
    make_all_words_dfa,
    make_empty_dfa,
    make_ends_with_a_nfa,
    make_even_a,
    make_odd_a,
    make_redundant_even_a,
    make_unary_dfa,
    make_variant_even_a,
    words,
)

AB = {"a", "b"}


def identity(automaton):
    """Application identité sur les états d'un automate."""
    return {state: state for state in automaton.states}


def ab_star_monoid():
    """Monoïde syntaxique du langage (ab)*."""
    return parse("(ab)*").to_nfa(alphabet=AB).syntactic_monoid()


# ----------------------------------------------------------------------
# Morphismes
# ----------------------------------------------------------------------

def test_find_morphism_redundant_to_minimal():
    redundant, minimal = make_redundant_even_a(), make_even_a()
    mapping = redundant.find_morphism(minimal)
    assert mapping == {"e1": "e", "e2": "e", "o": "o"}
    assert redundant.is_morphism(mapping, minimal)


def test_find_morphism_none_cases():
    assert make_even_a().find_morphism(make_redundant_even_a()) is None
    assert make_even_a().find_morphism(make_unary_dfa()) is None
    assert make_even_a().find_morphism(make_odd_a()) is None
    from fabrique import make_even_a_with_unreachable

    assert make_even_a_with_unreachable().find_morphism(make_even_a()) is None


def test_find_morphism_rejects_nfa():
    with pytest.raises(TypeError):
        make_ends_with_a_nfa().find_morphism(make_even_a())
    with pytest.raises(TypeError):
        make_even_a().find_morphism(make_ends_with_a_nfa())


def test_is_morphism_identity():
    for automaton in (
        make_even_a(),
        make_redundant_even_a(),
        make_ab_partial("q"),
        make_ends_with_a_nfa(),
        make_ab_nfa(),
    ):
        assert automaton.is_morphism(identity(automaton), automaton)


def test_is_morphism_rejections():
    even, redundant = make_even_a(), make_redundant_even_a()
    assert redundant.is_morphism({"e1": "e", "e2": "e", "o": "o"}, even)
    assert not redundant.is_morphism({"e1": "o", "e2": "e", "o": "o"}, even)
    assert not redundant.is_morphism({"e1": "e", "e2": "o", "o": "o"}, even)
    assert not redundant.is_morphism({"e1": "e", "e2": "e", "o": "e"}, even)
    assert not redundant.is_morphism({"e1": "e", "e2": "e"}, even)
    assert not redundant.is_morphism({"e1": "e", "e2": "e", "o": "zz"}, even)
    assert not redundant.is_morphism(
        {"e1": "e", "e2": "e", "o": "o"}, make_unary_dfa()
    )
    assert not even.is_morphism({"e": "e", "o": "o"}, make_variant_even_a())


def test_is_morphism_foreign_object():
    with pytest.raises(TypeError):
        make_even_a().is_morphism({}, object())


# ----------------------------------------------------------------------
# Automate quotient
# ----------------------------------------------------------------------

def test_quotient_automaton_merges_equivalent_states():
    redundant = make_redundant_even_a()
    quotient, projection = redundant.quotient_automaton([{"e1", "e2"}, {"o"}])
    assert len(quotient.states) == 2
    assert projection["e1"] == projection["e2"] == frozenset({"e1", "e2"})
    assert redundant.is_morphism(projection, quotient)
    assert quotient.language_equals(redundant)
    assert quotient.is_isomorphic(make_even_a())


def test_quotient_automaton_with_equivalence_classes():
    redundant = make_redundant_even_a()
    quotient, _ = redundant.quotient_automaton(redundant.equivalence_classes())
    assert len(quotient.states) == 2
    assert quotient.is_isomorphic(make_even_a())


def test_quotient_automaton_singletons():
    for automaton in (make_even_a(), make_ab_partial("q")):
        partition = [{state} for state in automaton.states]
        quotient, projection = automaton.quotient_automaton(partition)
        assert quotient.is_isomorphic(automaton)
        assert automaton.is_morphism(projection, quotient)


def test_quotient_automaton_invalid_partitions():
    even = make_even_a()
    for partition in (
        [{"e"}],
        [{"e", "o"}, {"o"}],
        [{"e"}, set(), {"o"}],
        [{"e", "o"}],
        [{"e"}, {"o"}, {"x"}],
    ):
        with pytest.raises(ValueError):
            even.quotient_automaton(partition)


def test_quotient_automaton_incompatible_transitions():
    chain = ExtendedDFA(
        states={"p", "q", "r"},
        input_symbols={"a"},
        transitions={"p": {"a": "q"}, "q": {"a": "r"}, "r": {"a": "r"}},
        initial_state="p",
        final_states={"r"},
    )
    with pytest.raises(ValueError):
        chain.quotient_automaton([{"p", "q"}, {"r"}])
    partial = ExtendedDFA(
        states={"p", "q"},
        input_symbols={"a"},
        transitions={"p": {"a": "q"}, "q": {}},
        initial_state="p",
        final_states=set(),
        allow_partial=True,
    )
    with pytest.raises(ValueError):
        partial.quotient_automaton([{"p", "q"}])


def test_quotient_automaton_nfa_gives_superset():
    nfa = make_ab_nfa()
    quotient, projection = nfa.quotient_automaton([{"q0", "q1"}, {"q2"}])
    assert nfa.is_morphism(projection, quotient)
    assert nfa.language_subset(quotient)
    assert not nfa.language_equals(quotient)
    assert quotient.accepts_input("aab")


def test_quotient_automaton_rejects_gnfa():
    gnfa = ExtendedGNFA.from_nfa(make_ab_nfa())
    with pytest.raises(TypeError):
        gnfa.quotient_automaton([{"q0"}])


def test_quotient_automaton_keeps_original_untouched():
    redundant = make_redundant_even_a()
    redundant.quotient_automaton([{"e1", "e2"}, {"o"}])
    assert redundant.states == frozenset({"e1", "e2", "o"})
    assert redundant.initial_state == "e1"


# ----------------------------------------------------------------------
# Monoïde syntaxique
# ----------------------------------------------------------------------

def test_syntactic_monoid_even_a():
    monoid = make_even_a().syntactic_monoid()
    assert len(monoid) == 2
    assert [element.word for element in monoid.elements] == ["", "a"]
    assert monoid.table == ((0, 1), (1, 0))
    assert monoid.accepting == frozenset({0})
    assert monoid.generators == (("a", 1), ("b", 0))


def test_syntactic_monoid_ab_partial():
    monoid = make_ab_partial("q").syntactic_monoid()
    assert len(monoid) == 5
    assert sorted(element.word for element in monoid.elements) == [
        "", "a", "aa", "ab", "b",
    ]
    assert monoid.index_of("ba") == monoid.index_of("aa")
    assert {monoid.elements[i].word for i in monoid.accepting} == {"ab"}
    size = len(monoid)
    assert any(
        all(
            monoid.table[zero][j] == zero and monoid.table[j][zero] == zero
            for j in range(size)
        )
        for zero in range(size)
    )


def test_syntactic_monoid_ab_star():
    monoid = ab_star_monoid()
    assert len(monoid) == 6
    assert sorted(element.word for element in monoid.elements) == [
        "", "a", "aa", "ab", "b", "ba",
    ]
    assert {monoid.elements[i].word for i in monoid.accepting} == {"", "ab"}


def test_syntactic_monoid_trivial():
    universal = make_all_words_dfa().syntactic_monoid()
    assert len(universal) == 1
    assert universal.table == ((0,),)
    assert universal.accepting == frozenset({0})
    empty = make_empty_dfa().syntactic_monoid()
    assert len(empty) == 1
    assert empty.accepting == frozenset()


def test_syntactic_monoid_index_of():
    monoid = make_even_a().syntactic_monoid()
    assert monoid.index_of("") == 0
    assert monoid.index_of("aab") == 0
    assert monoid.index_of("ab") == 1
    assert monoid.index_of(("a", "b", "a")) == 0
    star = ab_star_monoid()
    assert star.index_of("abab") == star.index_of("ab")
    assert star.index_of("ba") != star.index_of("ab")
    assert star.index_of("aa") == star.index_of("bb")


def test_syntactic_monoid_properties():
    even = make_even_a().syntactic_monoid()
    assert even.is_commutative()
    assert even.idempotents() == (0,)
    assert not even.is_aperiodic()
    star = ab_star_monoid()
    assert not star.is_commutative()
    assert len(star.idempotents()) == 4
    assert star.is_aperiodic()
    assert make_all_words_dfa().syntactic_monoid().is_aperiodic()


def test_syntactic_monoid_matches_language():
    for automaton in (
        make_even_a(),
        make_ab_partial("q"),
        make_ends_with_a_nfa(),
        parse("(ab)*").to_nfa(alphabet=AB),
        make_redundant_even_a(),
    ):
        monoid = automaton.syntactic_monoid()
        for word in words():
            assert (monoid.index_of(word) in monoid.accepting) == (
                automaton.accepts_input(word)
            )


def test_syntactic_monoid_is_syntactic_congruence():
    for automaton in (make_even_a(), make_ab_partial("q")):
        monoid = automaton.syntactic_monoid()
        for first in words(max_len=3):
            for second in words(max_len=3):
                if monoid.index_of(first) != monoid.index_of(second):
                    continue
                for left in words(max_len=2):
                    for right in words(max_len=2):
                        assert automaton.accepts_input(
                            left + first + right
                        ) == automaton.accepts_input(left + second + right)


def test_transition_monoid_versus_syntactic_monoid():
    even = make_even_a()
    assert len(even.transition_monoid()) == len(even.syntactic_monoid()) == 2
    redundant = make_redundant_even_a()
    assert len(redundant.syntactic_monoid()) == 2
    assert len(redundant.transition_monoid()) > 2


def test_monoid_to_text():
    text = make_even_a().syntactic_monoid().to_text()
    assert text.splitlines() == ["  | ε a", "ε | ε a", "a | a ε"]
    star = ab_star_monoid().to_text()
    assert len(star.splitlines()) == 7


def test_monoid_unknown_symbol():
    with pytest.raises(ValueError):
        make_even_a().syntactic_monoid().index_of("c")


def test_monoid_rejects_gnfa():
    gnfa = ExtendedGNFA.from_nfa(make_ab_nfa())
    with pytest.raises(TypeError):
        gnfa.syntactic_monoid()
    with pytest.raises(TypeError):
        gnfa.transition_monoid()