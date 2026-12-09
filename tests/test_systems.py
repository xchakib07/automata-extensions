"""Tests du lemme d'Arden et des systèmes d'équations rationnelles."""

import pytest

from automata_extensions.fa import ExtendedGNFA
from automata_extensions.regex import (
    EMPTY,
    EPSILON,
    SystemOfEquations,
    arden,
    parse,
)
from fabrique import (
    make_ab_nfa,
    make_ab_partial,
    make_empty_dfa,
    make_ends_with_a_nfa,
    make_even_a,
    make_redundant_even_a,
    words,
)

AB = {"a", "b"}


def system_cases():
    """Automates variés pour les systèmes d'équations."""
    return [
        make_even_a(),
        make_redundant_even_a(),
        make_ends_with_a_nfa(),
        make_ab_partial("q"),
        parse("(ab)*").to_nfa(alphabet=AB),
        make_empty_dfa(),
    ]


def same_regex_language(first, second):
    """Compare deux expressions par leurs DFA sur l'alphabet {a, b}."""
    return first.to_dfa(alphabet=AB).language_equals(second.to_dfa(alphabet=AB))


# ----------------------------------------------------------------------
# Lemme d'Arden
# ----------------------------------------------------------------------

def test_arden_basic():
    assert arden(parse("a"), parse("b")) == parse("a*b")


def test_arden_special_cases():
    assert arden(EMPTY, parse("b")) == parse("b")
    assert arden(parse("a"), EMPTY) == EMPTY
    assert arden(parse("a"), EPSILON) == parse("a*")
    assert arden(EPSILON, parse("b")) == parse("b")


def test_arden_solves_equation():
    for a_text in ["a", "a|b", "a*", "ab", "ε"]:
        for b_text in ["b", "∅", "ε", "ab", "b*"]:
            a, b = parse(a_text), parse(b_text)
            x = arden(a, b)
            for word in words(max_len=4):
                split = any(
                    a.matches(word[:cut]) and x.matches(word[cut:])
                    for cut in range(len(word) + 1)
                )
                assert x.matches(word) == (b.matches(word) or split)


# ----------------------------------------------------------------------
# Systèmes d'équations
# ----------------------------------------------------------------------

def test_system_str():
    system = SystemOfEquations.from_automaton(make_even_a())
    assert str(system).splitlines() == [
        "X_e = b X_e + a X_o + ε",
        "X_o = a X_e + b X_o",
    ]


def test_system_accessors():
    system = SystemOfEquations(
        ["X", "Y"], {("X", "Y"): parse("a")}, {"Y": EPSILON}
    )
    assert system.variables == ("X", "Y")
    assert system.coefficient("X", "Y") == parse("a")
    assert system.coefficient("Y", "X") == EMPTY
    assert system.constant("Y") == EPSILON
    assert system.constant("X") == EMPTY


def test_system_solve_single_equation():
    system = SystemOfEquations(
        ["X"], {("X", "X"): parse("a")}, {"X": parse("b")}
    )
    assert system.solve() == {"X": parse("a*b")}


def test_system_solve_two_variables():
    # X = a Y + ε  et  Y = b X : donc X = (ab)*
    system = SystemOfEquations(
        ["X", "Y"],
        {("X", "Y"): parse("a"), ("Y", "X"): parse("b")},
        {"X": EPSILON},
    )
    solution = system.solve()
    expected_x = parse("(ab)*")
    expected_y = parse("b(ab)*")
    for word in words(max_len=6):
        assert solution["X"].matches(word) == expected_x.matches(word)
        assert solution["Y"].matches(word) == expected_y.matches(word)


def test_system_solve_ab_partial_exact():
    system = SystemOfEquations.from_automaton(make_ab_partial("q"))
    assert system.solve() == {
        "q0": parse("ab"),
        "q1": parse("b"),
        "q2": EPSILON,
    }


def test_system_solve_matches_residual_languages():
    for automaton in system_cases():
        solution = SystemOfEquations.from_automaton(automaton).solve()
        assert set(solution) == set(automaton.states)
        for state in automaton.states:
            started = automaton._ext_rebuild(
                automaton.states,
                automaton._ext_edges(),
                state,
                automaton.final_states,
            )
            for word in words():
                assert solution[state].matches(word) == started.accepts_input(
                    word
                )


def test_system_solve_order_does_not_change_language():
    system = SystemOfEquations.from_automaton(make_even_a())
    default = system.solve()
    for order in (["e", "o"], ["o", "e"]):
        other = system.solve(order=order)
        for variable in ("e", "o"):
            assert same_regex_language(default[variable], other[variable])


def test_system_solve_invalid_order():
    system = SystemOfEquations.from_automaton(make_even_a())
    for order in (["e"], ["e", "e"], ["e", "o", "x"], ["e", "x"]):
        with pytest.raises(ValueError):
            system.solve(order=order)


def test_system_invalid_construction():
    with pytest.raises(ValueError):
        SystemOfEquations(["X", "X"])
    with pytest.raises(ValueError):
        SystemOfEquations(["X"], {("X", "Y"): parse("a")})
    with pytest.raises(ValueError):
        SystemOfEquations(["X"], {}, {"Y": EPSILON})


def test_system_from_gnfa_rejected():
    gnfa = ExtendedGNFA.from_nfa(make_ab_nfa())
    with pytest.raises(TypeError):
        SystemOfEquations.from_automaton(gnfa)


def test_system_initial_solution_matches_to_regex_arden():
    for automaton in system_cases():
        solution = SystemOfEquations.from_automaton(automaton).solve()
        initial = solution[automaton.initial_state]
        reference = automaton.to_regex_arden()
        alphabet = automaton.input_symbols
        assert initial.to_dfa(alphabet=alphabet).language_equals(
            reference.to_dfa(alphabet=alphabet)
        )


def test_system_empty_language():
    solution = SystemOfEquations.from_automaton(make_empty_dfa()).solve()
    assert solution["q0"] == EMPTY
    assert solution["q1"] == parse("(a|b)*")