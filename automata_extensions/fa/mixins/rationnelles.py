"""Conversion d'un automate en expression rationnelle (élimination d'états, Arden)."""

from dataclasses import dataclass
from typing import Dict, Iterable, Optional, Tuple

from ...regex.expressions import (
    EMPTY,
    EPSILON,
    Regex,
    Symbol,
    make_concat,
    make_star,
    make_union,
)
from .visualisation import _sort_key


class _Marker:
    """État artificiel (début ou fin) ajouté à l'automate normalisé."""

    def __init__(self, name: str):
        self.name = name

    def __repr__(self) -> str:
        return self.name


START = _Marker("début")
END = _Marker("fin")


@dataclass(frozen=True)
class EliminationStep:
    """Une étape de l'élimination d'états.

    Attributes
    ----------
    eliminated : l'état supprimé à cette étape (None pour l'automate de départ).
    edges : dictionnaire {(source, cible): expression} des flèches qui restent.
        Les états artificiels sont `START` (début) et `END` (fin).
    """

    eliminated: object
    edges: Dict[Tuple[object, object], Regex]


def _degree_product(edges, state) -> int:
    """Nombre de flèches créées en supprimant `state` (entrantes × sortantes)."""
    incoming = sum(1 for p, q in edges if q == state and p != state)
    outgoing = sum(1 for p, q in edges if p == state and q != state)
    return incoming * outgoing


def _eliminate(edges, state) -> None:
    """Supprime `state` : chaque chemin p -> state -> q devient une flèche p -> q."""
    loop = edges.pop((state, state), None)
    middle = make_star(loop) if loop is not None else EPSILON
    incoming = [(p, expr) for (p, q), expr in edges.items() if q == state]
    outgoing = [(q, expr) for (p, q), expr in edges.items() if p == state]
    for p, _ in incoming:
        del edges[(p, state)]
    for q, _ in outgoing:
        del edges[(state, q)]
    for p, expr_in in incoming:
        for q, expr_out in outgoing:
            path = make_concat(expr_in, middle, expr_out)
            edges[(p, q)] = make_union(edges.get((p, q), EMPTY), path)


class RationnelMixin:
    """Mixin regroupant la conversion d'un automate en expression rationnelle.

    S'appuie sur `ConversionMixin` (émondage et arêtes) et sur le package
    `automata_extensions.regex` (objets `Regex`). Ne fonctionne pas sur un
    GNFA. Les symboles de l'automate sont supposés d'un seul caractère pour
    que l'expression s'affiche correctement.
    """

    __slots__ = ()

    def _ext_normalized_edges(self):
        """Renvoie l'automate émondé et ses flèches avec début et fin ajoutés."""
        trimmed = self.trim()
        edges = {}

        def add(source, target, label):
            key = (source, target)
            edges[key] = make_union(edges.get(key, EMPTY), label)

        add(START, trimmed.initial_state, EPSILON)
        for source, symbol, target in trimmed._ext_edges():
            add(source, target, EPSILON if symbol == "" else Symbol(symbol))
        for final in trimmed.final_states:
            add(final, END, EPSILON)
        return trimmed, edges

    # ------------------------------------------------------------------
    # Élimination d'états (n° 39 et 53)
    # ------------------------------------------------------------------

    def eliminate_states(self, order: Optional[Iterable] = None) -> tuple:
        """Élimine les états un par un et renvoie toutes les étapes (n° 39).

        On émonde l'automate, puis on le normalise : un état `START` relié à
        l'état initial par une ε-transition, un état `END` relié depuis chaque
        état final, et des flèches étiquetées par des expressions rationnelles
        (les flèches parallèles sont fusionnées par une union). On supprime
        ensuite les états un par un : pour chaque chemin p -> s -> q, on crée
        la flèche p -> q d'étiquette R(p,s) R(s,s)* R(s,q), que l'on réunit à
        la flèche p -> q déjà présente.

        Parameters
        ----------
        order : ordre de suppression des états utiles (chaque état utile
            exactement une fois). Par défaut, on supprime à chaque étape
            l'état qui crée le moins de nouvelles flèches.

        Returns
        -------
        tuple
            Tuple d'`EliminationStep` : l'automate normalisé (état supprimé :
            None), puis une étape par état supprimé. La dernière étape ne
            contient plus que la flèche (START, END) quand le langage n'est
            pas vide.

        Raises
        ------
        TypeError
            Pour un GNFA.
        ValueError
            Si `order` ne contient pas exactement les états utiles.

        Complexité
        ----------
        O(|Q|^3) opérations sur les expressions (leur taille peut croître vite).

        Exemple
        -------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> from automata_extensions.fa.mixins.rationnelles import START, END
        >>> dfa = ExtendedDFA(
        ...     states={"q0", "q1", "q2"},
        ...     input_symbols={"a", "b"},
        ...     transitions={"q0": {"a": "q1"}, "q1": {"b": "q2"}, "q2": {}},
        ...     initial_state="q0",
        ...     final_states={"q2"},
        ...     allow_partial=True,
        ... )
        >>> steps = dfa.eliminate_states()
        >>> len(steps)
        4
        >>> str(steps[-1].edges[(START, END)])
        'ab'
        """
        self._ext_require_dfa_or_nfa("eliminate_states")
        trimmed, edges = self._ext_normalized_edges()
        remaining = set(trimmed.states)
        sequence = None
        if order is not None:
            sequence = list(order)
            if len(sequence) != len(set(sequence)) or set(sequence) != remaining:
                raise ValueError(
                    "l'ordre doit contenir une fois chaque état utile"
                )
        steps = [EliminationStep(None, dict(edges))]
        while remaining:
            if sequence is None:
                state = min(
                    remaining,
                    key=lambda s: (_degree_product(edges, s), _sort_key(s)),
                )
            else:
                state = sequence[len(steps) - 1]
            remaining.discard(state)
            _eliminate(edges, state)
            steps.append(EliminationStep(state, dict(edges)))
        return tuple(steps)

    def to_regex(self, order: Optional[Iterable] = None) -> Regex:
        """Convertit l'automate en expression rationnelle, par élimination d'états (n° 53).

        C'est le résultat de `eliminate_states` : l'étiquette de la dernière
        flèche (START, END). Un langage vide donne ∅ et le langage {ε} donne ε.

        Parameters
        ----------
        order : ordre de suppression des états utiles (facultatif).

        Returns
        -------
        Regex
            Expression du même langage que l'automate (`str(...)` pour
            l'afficher).

        Raises
        ------
        TypeError
            Pour un GNFA.
        ValueError
            Si `order` ne contient pas exactement les états utiles.

        Complexité
        ----------
        O(|Q|^3) opérations sur les expressions.

        Exemple
        -------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> dfa = ExtendedDFA(
        ...     states={"e", "o"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "e": {"a": "o", "b": "e"},
        ...         "o": {"a": "e", "b": "o"},
        ...     },
        ...     initial_state="e",
        ...     final_states={"e"},
        ... )
        >>> str(dfa.to_regex())
        '(ab*a|b)*'
        """
        steps = self.eliminate_states(order)
        return steps[-1].edges.get((START, END), EMPTY)

    # ------------------------------------------------------------------
    # Système d'équations et lemme d'Arden (n° 54)
    # ------------------------------------------------------------------

    def to_regex_arden(self) -> Regex:
        """Convertit l'automate en expression rationnelle, avec le lemme d'Arden (n° 54).

        À chaque état q correspond le langage X_q des mots qui mènent de q à un
        état final. Ces langages vérifient un système d'équations : X_q est la
        somme des a · X_r pour chaque transition q --a--> r, plus ε si q est
        final. On résout le système par élimination des inconnues : le lemme
        d'Arden dit que X = A·X + B a pour solution X = A*·B (c'est le plus
        petit langage solution), et on remplace X dans les autres équations.
        La solution pour l'état initial est l'expression cherchée.

        Returns
        -------
        Regex
            Expression du même langage que l'automate.

        Raises
        ------
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        O(|Q|^3) opérations sur les expressions.

        Exemple
        -------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> dfa = ExtendedDFA(
        ...     states={"e", "o"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "e": {"a": "o", "b": "e"},
        ...         "o": {"a": "e", "b": "o"},
        ...     },
        ...     initial_state="e",
        ...     final_states={"e"},
        ... )
        >>> str(dfa.to_regex_arden())
        '(ab*a|b)*'
        """
        self._ext_require_dfa_or_nfa("to_regex_arden")
        trimmed = self.trim()
        others = sorted(
            trimmed.states - {trimmed.initial_state}, key=_sort_key
        )
        sequence = others + [trimmed.initial_state]
        rows = {state: {} for state in sequence}
        constant = {
            state: EPSILON if state in trimmed.final_states else EMPTY
            for state in sequence
        }
        for source, symbol, target in trimmed._ext_edges():
            label = EPSILON if symbol == "" else Symbol(symbol)
            rows[source][target] = make_union(
                rows[source].get(target, EMPTY), label
            )
        for state in sequence:
            # Lemme d'Arden : X = A.X + B  donne  X = A*.B
            star = make_star(rows[state].pop(state, EMPTY))
            rows[state] = {
                target: make_concat(star, expr)
                for target, expr in rows[state].items()
            }
            constant[state] = make_concat(star, constant[state])
            # On remplace X_state dans les autres équations.
            for other in sequence:
                if other == state:
                    continue
                link = rows[other].pop(state, None)
                if link is None:
                    continue
                for target, expr in rows[state].items():
                    rows[other][target] = make_union(
                        rows[other].get(target, EMPTY),
                        make_concat(link, expr),
                    )
                constant[other] = make_union(
                    constant[other], make_concat(link, constant[state])
                )
        return constant[trimmed.initial_state]