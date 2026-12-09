"""Automates et outils partagés par les tests de relations et de minimisation."""

from itertools import product as cartesian

from automata_extensions.fa import ExtendedDFA, ExtendedNFA


def words(alphabet=("a", "b"), max_len=5):
    """Génère tous les mots sur `alphabet` de longueur au plus `max_len`."""
    for length in range(max_len + 1):
        for letters in cartesian(sorted(alphabet), repeat=length):
            yield "".join(letters)


def same_language(first, second, alphabet=("a", "b"), max_len=5):
    """Compare deux automates sur tous les mots courts."""
    return all(
        first.accepts_input(word) == second.accepts_input(word)
        for word in words(alphabet, max_len)
    )


def make_even_a():
    """DFA complet : mots avec un nombre pair de « a »."""
    return ExtendedDFA(
        states={"e", "o"},
        input_symbols={"a", "b"},
        transitions={"e": {"a": "o", "b": "e"}, "o": {"a": "e", "b": "o"}},
        initial_state="e",
        final_states={"e"},
    )


def make_odd_a():
    """Mêmes transitions que make_even_a, mais l'état final est « o »."""
    return ExtendedDFA(
        states={"e", "o"},
        input_symbols={"a", "b"},
        transitions={"e": {"a": "o", "b": "e"}, "o": {"a": "e", "b": "o"}},
        initial_state="e",
        final_states={"o"},
    )


def make_renamed_even_a():
    """make_even_a avec des états renommés (x, y)."""
    return ExtendedDFA(
        states={"x", "y"},
        input_symbols={"a", "b"},
        transitions={"x": {"a": "y", "b": "x"}, "y": {"a": "x", "b": "y"}},
        initial_state="x",
        final_states={"x"},
    )


def make_variant_even_a():
    """Même forme que make_even_a, mais « o » lit « b » vers « e »."""
    return ExtendedDFA(
        states={"e", "o"},
        input_symbols={"a", "b"},
        transitions={"e": {"a": "o", "b": "e"}, "o": {"a": "e", "b": "e"}},
        initial_state="e",
        final_states={"e"},
    )


def make_redundant_even_a():
    """Même langage que make_even_a, avec deux états équivalents e1 et e2."""
    return ExtendedDFA(
        states={"e1", "e2", "o"},
        input_symbols={"a", "b"},
        transitions={
            "e1": {"a": "o", "b": "e2"},
            "e2": {"a": "o", "b": "e1"},
            "o": {"a": "e1", "b": "o"},
        },
        initial_state="e1",
        final_states={"e1", "e2"},
    )


def make_even_a_with_unreachable():
    """make_even_a avec un état « u » que rien n'atteint."""
    return ExtendedDFA(
        states={"e", "o", "u"},
        input_symbols={"a", "b"},
        transitions={
            "e": {"a": "o", "b": "e"},
            "o": {"a": "e", "b": "o"},
            "u": {"a": "u", "b": "u"},
        },
        initial_state="e",
        final_states={"e"},
    )


def make_ends_with_a_nfa():
    """NFA : mots sur {a, b} qui finissent par « a »."""
    return ExtendedNFA(
        states={"q0", "q1"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": {"q0", "q1"}, "b": {"q0"}}},
        initial_state="q0",
        final_states={"q1"},
    )


def make_ab_nfa():
    """NFA du langage {ab}."""
    return ExtendedNFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": {"q1"}}, "q1": {"b": {"q2"}}},
        initial_state="q0",
        final_states={"q2"},
    )


def make_ab_partial(prefix):
    """DFA partiel du langage {ab}, avec des états préfixés par `prefix`."""
    s0, s1, s2 = f"{prefix}0", f"{prefix}1", f"{prefix}2"
    return ExtendedDFA(
        states={s0, s1, s2},
        input_symbols={"a", "b"},
        transitions={s0: {"a": s1}, s1: {"b": s2}, s2: {}},
        initial_state=s0,
        final_states={s2},
        allow_partial=True,
    )


def make_all_words_dfa():
    """DFA à un état : tous les mots sur {a, b}."""
    return ExtendedDFA(
        states={"s"},
        input_symbols={"a", "b"},
        transitions={"s": {"a": "s", "b": "s"}},
        initial_state="s",
        final_states={"s"},
    )


def make_empty_dfa():
    """DFA dont l'état final est inaccessible : langage vide."""
    return ExtendedDFA(
        states={"q0", "q1"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": "q0", "b": "q0"},
            "q1": {"a": "q1", "b": "q1"},
        },
        initial_state="q0",
        final_states={"q1"},
    )


def make_empty_dfa_single_state():
    """DFA à un état sans état final : langage vide."""
    return ExtendedDFA(
        states={"q"},
        input_symbols={"a", "b"},
        transitions={"q": {"a": "q", "b": "q"}},
        initial_state="q",
        final_states=set(),
    )


def make_unary_dfa():
    """DFA sur l'alphabet {a} seulement (alphabet différent des autres)."""
    return ExtendedDFA(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q1"}, "q1": {"a": "q1"}},
        initial_state="q0",
        final_states={"q1"},
    )