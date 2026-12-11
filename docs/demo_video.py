"""Script de démonstration pour la vidéo de présentation.

Chaque bloc (A à I) affiche un titre, puis chaque instruction exécutée
suivie de son résultat. Entre deux blocs, le script attend « Entrée ».

Utilisation (à la racine du projet) :
    python docs/demo_video.py          # tous les blocs, avec pauses
    python docs/demo_video.py C        # un seul bloc
    python docs/demo_video.py C D      # plusieurs blocs
    python docs/demo_video.py --nopause
"""

import sys
from pathlib import Path

# Permet de lancer le script depuis la racine du projet sans installation.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from automata_extensions.fa import ExtendedDFA, ExtendedNFA  # noqa: E402
from automata_extensions.grammar import RegularGrammar  # noqa: E402
from automata_extensions.regex import (  # noqa: E402
    SystemOfEquations,
    arden,
    parse,
)

PAUSE = "--nopause" not in sys.argv
OUTPUT = Path(__file__).resolve().parent / "demo_output"


# --------------------------------------------------------------------------
# Outils d'affichage
# --------------------------------------------------------------------------

def titre(texte):
    """Affiche un grand titre de bloc."""
    print()
    print("=" * 70)
    print(f"  {texte}")
    print("=" * 70)


def contexte(texte):
    """Affiche une phrase de contexte."""
    print(f"\n# {texte}")


def montre(code, env):
    """Affiche une instruction puis le résultat de son évaluation."""
    resultat = eval(code, globals(), env)
    if isinstance(resultat, (set, frozenset)):
        resultat = sorted(resultat, key=str)
    print(f">>> {code}")
    print(f"    {resultat}")


def pause():
    """Attend que l'on appuie sur Entrée (sauf avec --nopause)."""
    if PAUSE:
        input("\n[Entrée pour continuer] ")


# --------------------------------------------------------------------------
# Automates d'exemple (exercices de TD)
# --------------------------------------------------------------------------

def nfa_exemple():
    """NFA à 4 états : q3 est accessible mais pas coaccessible."""
    return ExtendedNFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": {"q1"}},
            "q1": {"b": {"q2"}, "a": {"q3"}},
            "q3": {"a": {"q3"}},
        },
        initial_state="q0",
        final_states={"q2"},
    )


def pair_a():
    """DFA des mots ayant un nombre pair de « a »."""
    return ExtendedDFA(
        states={"e", "o"},
        input_symbols={"a", "b"},
        transitions={
            "e": {"a": "o", "b": "e"},
            "o": {"a": "e", "b": "o"},
        },
        initial_state="e",
        final_states={"e"},
    )


def finit_par_a():
    """DFA des mots qui finissent par « a »."""
    return ExtendedDFA(
        states={"x", "y"},
        input_symbols={"a", "b"},
        transitions={
            "x": {"a": "y", "b": "x"},
            "y": {"a": "y", "b": "x"},
        },
        initial_state="x",
        final_states={"y"},
    )


def dfa_ab():
    """DFA partiel qui reconnaît le seul mot « ab » (q3 inutile)."""
    return ExtendedDFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": "q1"},
            "q1": {"b": "q2"},
            "q2": {},
            "q3": {"a": "q3"},
        },
        initial_state="q0",
        final_states={"q2"},
        allow_partial=True,
    )


def redondant():
    """DFA « nombre pair de a » à 3 états : e1 et e2 sont équivalents."""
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


# --------------------------------------------------------------------------
# Blocs de la démonstration
# --------------------------------------------------------------------------

def bloc_a():
    titre("A. Parcours, états utiles et graphe")
    env = {"nfa": nfa_exemple()}
    contexte("NFA de TD : q3 boucle sur lui-même et ne mène à aucun état final.")
    for code in [
        "nfa.bfs()",
        "nfa.dfs_iterative()",
        "nfa.dfs_recursive()",
        "nfa.accessible_states()",
        "nfa.is_accessible('q3')",
        "nfa.coaccessible_states()",
        "nfa.is_coaccessible('q3')",
        "nfa.useful_states()",
        "nfa.is_trim()",
        "nfa.trim().states",
        "nfa.trim().is_trim()",
        "nfa.reachable_from('q1')",
        "nfa.predecessors('q3')",
        "nfa.has_cycle()",
        "nfa.has_cycle_from('q2')",
        "nfa.is_empty()",
        "nfa.is_finite()",
        "nfa.induced_subautomaton({'q0', 'q1'}).states",
    ]:
        montre(code, env)
    contexte("Composantes fortement connexes (Kosaraju) : q1 et q2 forment un cycle.")
    env["g"] = ExtendedNFA(
        states={"q0", "q1", "q2", "q3"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": {"q1"}},
            "q1": {"a": {"q2"}},
            "q2": {"a": {"q1"}, "b": {"q3"}},
        },
        initial_state="q0",
        final_states={"q3"},
    )
    montre("sorted(map(sorted, g.strongly_connected_components()))", env)
    montre("g.is_finite()", env)


def bloc_b():
    titre("B. Simulation, epsilon-transitions et déterminisation")
    env = {
        "nfa": ExtendedNFA(
            states={"q0", "q1", "q2"},
            input_symbols={"a", "b"},
            transitions={
                "q0": {"": {"q1"}},
                "q1": {"a": {"q1", "q2"}},
            },
            initial_state="q0",
            final_states={"q2"},
        )
    }
    contexte("NFA avec une epsilon-transition q0 -> q1 ; il reconnaît a, aa, aaa...")
    for code in [
        "nfa.epsilon_closure('q0')",
        "[sorted(etape) for etape in nfa.trace('aa')]",
        "nfa.accepts('aa')",
        "nfa.accepts('')",
        "nfa.accepts('ab')",
        "nfa.is_deterministic()",
        "len(nfa.determinize().states)",
        "nfa.determinize().is_deterministic()",
        "{a: sorted(c) for a, c in nfa.remove_epsilon().transitions['q0'].items()}",
        "nfa.remove_epsilon().accepts('aa')",
    ]:
        montre(code, env)


def bloc_c():
    titre("C. Transformations et propriétés du langage")
    env = {"dfa": dfa_ab(), "pair": pair_a()}
    contexte("DFA partiel qui reconnaît le seul mot 'ab'.")
    for code in [
        "dfa.is_complete()",
        "dfa.complete().states",
        "dfa.complete().is_complete()",
        "dfa.complement().accepts_input('ab')",
        "dfa.complement().accepts_input('ba')",
        "dfa.is_universal()",
        "dfa.complement().complement().is_universal()",
    ]:
        montre(code, env)
    contexte("Exercice de TD : le langage miroir avec reverse().")
    for code in [
        "dfa.reverse().accepts_input('ba')",
        "dfa.reverse().accepts_input('ab')",
    ]:
        montre(code, env)
    contexte("Langage préfixe-clos, sur l'automate 'nombre pair de a'.")
    for code in [
        "pair.is_prefix_closed()",
        "pair.largest_prefix_closed_sublanguage().accepts_input('bbb')",
        "pair.largest_prefix_closed_sublanguage().accepts_input('aa')",
        "pair.largest_prefix_closed_sublanguage().is_prefix_closed()",
    ]:
        montre(code, env)


def bloc_d():
    titre("D. Opérations et comparaisons de langages")
    env = {"pair": pair_a(), "fin_a": finit_par_a(), "ab": dfa_ab().to_nfa()}
    contexte("pair = nombre pair de a ; fin_a = finit par a ; ab = le mot 'ab'.")
    for code in [
        "pair.product(fin_a).accepts_input('aa')",
        "pair.language_union(fin_a).accepts_input('a')",
        "pair.language_intersection(fin_a).accepts_input('a')",
        "pair.language_difference(fin_a).accepts_input('b')",
        "ab.concatenation(ab).accepts_input('abab')",
        "ab.star().accepts_input('ababab')",
        "ab.star().accepts_input('')",
        "pair.quotient_left('a').accepts_input('a')",
        "ab.quotient_right('b').accepts_input('a')",
        "pair.language_subset(pair)",
        "pair.language_subset(fin_a)",
        "pair.language_equals(pair.complement().complement())",
        "pair.language_disjoint(pair.complement())",
        "pair.is_isomorphic(fin_a)",
        "pair.is_isomorphic(redondant().minimize())",
    ]:
        montre(code, env)


def bloc_e():
    titre("E. Minimisation et changements de représentation")
    env = {"dfa": redondant()}
    contexte("DFA 'nombre pair de a' à 3 états : e1 et e2 jouent le même rôle.")
    for code in [
        "sorted(map(sorted, dfa.distinguishable_pairs()))",
        "sorted(map(sorted, dfa.equivalence_classes()))",
        "dfa.is_minimal()",
        "len(dfa.minimize().states)",
        "dfa.minimize().is_minimal()",
        "len(dfa.brzozowski_minimize().states)",
        "dfa.minimize().is_isomorphic(dfa.brzozowski_minimize())",
        "type(dfa.to_nfa()).__name__",
        "sorted(dfa.to_nfa().to_dfa(rename=True).states)",
    ]:
        montre(code, env)


def bloc_f():
    titre("F. Expressions rationnelles et équations")
    env = {"r": parse("(a|b)*abb"), "pair": pair_a()}
    contexte("Expression de TD : les mots qui finissent par abb.")
    for code in [
        "str(r)",
        "str(r.derivative('a'))",
        "str(r.derivative_word('ab'))",
        "r.nullable()",
        "r.matches('aabb')",
        "r.matches('abab')",
        "len(r.to_nfa().states)",
        "r.to_nfa().accepts_input('babb')",
        "len(r.to_dfa().states)",
        "len(r.to_nfa().minimize().states)",
    ]:
        montre(code, env)
    contexte("Automate -> expression : élimination d'états, puis Arden.")
    for code in [
        "len(pair.eliminate_states())",
        "str(pair.to_regex())",
        "str(pair.to_regex_arden())",
        "str(arden(parse('a'), parse('b')))",
    ]:
        montre(code, env)
    contexte("Système d'équations associé à l'automate, puis sa résolution.")
    systeme = SystemOfEquations.from_automaton(pair_a())
    print(">>> print(SystemOfEquations.from_automaton(pair))")
    print("    " + str(systeme).replace("\n", "\n    "))
    env["s"] = systeme
    montre("{v: str(e) for v, e in s.solve().items()}", env)
    contexte("Forme différente, même langage : on le vérifie.")
    montre("parse(str(s.solve()['e'])).to_dfa().language_equals(pair)", env)


def bloc_g():
    titre("G. Grammaires régulières et arbres de dérivation")
    env = {"pair": pair_a()}
    contexte("Automate -> grammaire linéaire à droite.")
    print(">>> print(pair.to_grammar())")
    print("    " + str(pair_a().to_grammar()).replace("\n", "\n    "))
    g = RegularGrammar.parse("S -> a S | b S | a A\nA -> b")
    env["g"] = g
    contexte("Grammaire de TD : S -> aS | bS | aA ; A -> b (mots finissant par ab).")
    for code in [
        "g.accepts('bab')",
        "g.accepts('ba')",
        "g.to_nfa().accepts_input('aab')",
        "g.derivation('bab')",
    ]:
        montre(code, env)
    print(">>> print(g.derivation_tree('bab').to_text())")
    print("    " + g.derivation_tree("bab").to_text().rstrip().replace("\n", "\n    "))
    montre("g.derivation_tree('bab').to_dot().splitlines()[0]", env)


def bloc_h():
    titre("H. Myhill-Nerode, morphismes et monoïde syntaxique")
    env = {
        "pair": pair_a(),
        "dfa": redondant(),
        "abb": parse("(a|b)*abb").to_nfa(),
        "m": parse("(ab)*").to_nfa(alphabet={"a", "b"}).syntactic_monoid(),
    }
    for code in [
        "[(c.representative, c.is_final) for c in pair.nerode_classes()]",
        "abb.nerode_index()",
        "pair.nerode_class_of('bab').representative",
        "pair.nerode_equivalent('aa', 'b')",
        "sorted(parse('ab').to_nfa(alphabet={'a','b'}).residual_automaton().states)",
        "dfa.find_morphism(dfa.minimize())",
        "dfa.is_morphism({'e1': 'e', 'e2': 'e', 'o': 'o'}, pair)",
        "len(dfa.quotient_automaton([{'e1', 'e2'}, {'o'}])[0].states)",
        "len(pair.transition_monoid())",
    ]:
        montre(code, env)
    contexte("Monoïde syntaxique de (ab)* : 6 éléments, apériodique.")
    for code in [
        "len(m)",
        "m.is_commutative()",
        "m.is_aperiodic()",
        "m.index_of('abab') == m.index_of('ab')",
    ]:
        montre(code, env)
    print(">>> print(pair.syntactic_monoid().to_text())")
    print("    " + pair_a().syntactic_monoid().to_text().rstrip().replace("\n", "\n    "))


def bloc_i():
    titre("I. Visualisation")
    OUTPUT.mkdir(exist_ok=True)
    pair = pair_a()
    contexte("Description DOT (texte lu par Graphviz).")
    print(">>> print(pair.dot())")
    print("    " + pair.dot().rstrip().replace("\n", "\n    "))
    contexte(f"Export de fichiers dans docs/{OUTPUT.name}/ .")
    pair.svg(OUTPUT / "pair_a.svg")
    pair.png(OUTPUT / "pair_a.png")
    pair.pdf(OUTPUT / "pair_a.pdf")
    (OUTPUT / "pair_a.tex").write_text(pair.latex(), encoding="utf-8")
    for nom in ["pair_a.svg", "pair_a.png", "pair_a.pdf", "pair_a.tex"]:
        print(f"    écrit : docs/{OUTPUT.name}/{nom}")
    contexte("Début du code TikZ.")
    print("    " + "\n    ".join(pair.tikz().splitlines()[:4]))


BLOCS = {
    "A": bloc_a, "B": bloc_b, "C": bloc_c, "D": bloc_d, "E": bloc_e,
    "F": bloc_f, "G": bloc_g, "H": bloc_h, "I": bloc_i,
}


def main():
    choix = [a.upper() for a in sys.argv[1:] if not a.startswith("--")]
    a_lancer = choix or list(BLOCS)
    for i, nom in enumerate(a_lancer):
        BLOCS[nom]()
        if i < len(a_lancer) - 1:
            pause()
    print("\nFin de la démonstration.")


if __name__ == "__main__":
    main()
