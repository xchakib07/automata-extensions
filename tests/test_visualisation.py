"""Tests de l'export : DOT, SVG, PNG, PDF, TikZ."""

import shutil

import pytest

from automata_extensions.fa import ExtendedDFA, ExtendedGNFA, ExtendedNFA
from fabrique import (
    make_ab_nfa,
    make_ab_partial,
    make_all_words_dfa,
    make_ends_with_a_nfa,
    make_even_a,
)

needs_graphviz = pytest.mark.skipif(
    shutil.which("dot") is None, reason="Graphviz (commande dot) introuvable"
)


def make_epsilon_nfa():
    """NFA à deux états reliés par une ε-transition."""
    return ExtendedNFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"": {"q1"}}},
        initial_state="q0",
        final_states={"q1"},
    )


# ----------------------------------------------------------------------
# Format DOT
# ----------------------------------------------------------------------

def test_dot_structure():
    text = make_even_a().dot()
    assert text.startswith("digraph automaton {")
    assert text.endswith("}\n")
    assert "__start -> s0;" in text
    assert 's0 [label="e", shape=doublecircle];' in text
    assert 's1 [label="o", shape=circle];' in text
    assert 's0 -> s1 [label="a"];' in text
    assert 's0 -> s0 [label="b"];' in text


def test_dot_merges_parallel_transitions():
    assert 'label="a,b"' in make_all_words_dfa().dot()


def test_dot_nfa_epsilon_label():
    assert 'label="ε"' in make_epsilon_nfa().dot()


def test_dot_names_sets_and_tuples():
    assert 'label="{q0,q1}"' in make_ends_with_a_nfa().determinize().dot()
    assert 'label="(e,e)"' in make_even_a().product(make_even_a()).dot()


def test_dot_escapes_quotes():
    dfa = ExtendedDFA(
        states={'a"b'},
        input_symbols={"a"},
        transitions={'a"b': {"a": 'a"b'}},
        initial_state='a"b',
        final_states={'a"b'},
    )
    assert 'label="a\\"b"' in dfa.dot()


def test_dot_is_deterministic():
    assert make_even_a().dot() == make_even_a().dot()
    assert make_ends_with_a_nfa().dot() == make_ends_with_a_nfa().dot()


def test_dot_partial_dfa():
    text = make_ab_partial("q").dot()
    assert "__start -> s0;" in text
    assert text.count("doublecircle") == 1


def test_dot_counts_final_states():
    for automaton in (make_even_a(), make_ends_with_a_nfa(), make_ab_nfa()):
        assert automaton.dot().count("doublecircle") == len(
            automaton.final_states
        )


def test_dot_of_gnfa():
    gnfa = ExtendedGNFA.from_nfa(make_ab_nfa())
    text = gnfa.dot()
    assert text.startswith("digraph automaton {")
    assert text.count("doublecircle") == 1


# ----------------------------------------------------------------------
# SVG, PNG, PDF (avec Graphviz)
# ----------------------------------------------------------------------

@needs_graphviz
def test_svg(tmp_path):
    path = tmp_path / "automate.svg"
    text = make_even_a().svg(path)
    assert "<svg" in text
    assert path.read_bytes() == text.encode("utf-8")


@needs_graphviz
def test_png(tmp_path):
    path = tmp_path / "automate.png"
    data = make_even_a().png(path)
    assert data.startswith(b"\x89PNG")
    assert path.read_bytes() == data


@needs_graphviz
def test_pdf(tmp_path):
    path = tmp_path / "automate.pdf"
    data = make_even_a().pdf(path)
    assert data.startswith(b"%PDF")
    assert path.read_bytes() == data


def test_render_without_graphviz(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError):
        make_even_a().svg()


# ----------------------------------------------------------------------
# TikZ et LaTeX
# ----------------------------------------------------------------------

def test_tikz_structure():
    text = make_even_a().tikz()
    assert text.startswith(r"\begin{tikzpicture}")
    assert text.endswith("\\end{tikzpicture}\n")
    assert text.count(r"\node[") == 2
    assert text.count("initial") == 1
    assert text.count("accepting") == 1
    assert r"\node[state, initial, accepting] (s0) at (90:2.0cm) {e};" in text
    assert r"\node[state] (s1) at (-90:2.0cm) {o};" in text
    assert r"(s0) edge[loop above] node {b} (s0)" in text
    assert r"(s0) edge[bend left] node {a} (s1)" in text


def test_tikz_escapes_special_characters():
    dfa = ExtendedDFA(
        states={"q_1"},
        input_symbols={"a"},
        transitions={"q_1": {"a": "q_1"}},
        initial_state="q_1",
        final_states={"q_1"},
    )
    assert r"{q\_1}" in dfa.tikz()
    assert r"$\varepsilon$" in make_epsilon_nfa().tikz()


def test_tikz_single_state():
    text = make_all_words_dfa().tikz()
    assert text.count(r"\node[") == 1
    assert "at (90:0cm)" in text
    assert r"(s0) edge[loop above] node {a,b} (s0)" in text


def test_tikz_without_transitions_has_no_path():
    dfa = ExtendedDFA(
        states={"q0"},
        input_symbols={"a"},
        transitions={"q0": {}},
        initial_state="q0",
        final_states=set(),
        allow_partial=True,
    )
    assert "\\path" not in dfa.tikz()


def test_latex_document():
    dfa = make_even_a()
    text = dfa.latex()
    assert text.startswith(r"\documentclass")
    assert r"\usetikzlibrary{automata,positioning}" in text
    assert dfa.tikz() in text
    assert text.endswith("\\end{document}\n")