"""Relations entre automates : produit, inclusion, égalité, isomorphisme."""

from collections import deque
from typing import Callable, Optional

from automata.fa.dfa import DFA


def _both(in_first: bool, in_second: bool) -> bool:
    """Critère d'acceptation par défaut du produit : l'intersection."""
    return in_first and in_second


class RelationsMixin:
    """Mixin regroupant les opérations qui combinent ou comparent deux automates.

    S'appuie sur `ConversionMixin` (complétion), `SimulationMixin`
    (déterminisation) et `AnalyseMixin` (test du vide). Les deux automates
    doivent avoir le même alphabet, sinon une ValueError est levée.

    Exemple commun aux méthodes de cette classe ::

        >>> from automata_extensions.fa import ExtendedDFA
        >>> even_a = ExtendedDFA(
        ...     states={"e", "o"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "e": {"a": "o", "b": "e"},
        ...         "o": {"a": "e", "b": "o"},
        ...     },
        ...     initial_state="e",
        ...     final_states={"e"},
        ... )
        >>> ends_with_a = ExtendedDFA(
        ...     states={"x", "y"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "x": {"a": "y", "b": "x"},
        ...         "y": {"a": "y", "b": "x"},
        ...     },
        ...     initial_state="x",
        ...     final_states={"y"},
        ... )

    `even_a` reconnaît les mots qui ont un nombre pair de « a » ;
    `ends_with_a` reconnaît les mots qui finissent par « a ».
    """

    __slots__ = ()

    # ------------------------------------------------------------------
    # Outils internes
    # ------------------------------------------------------------------

    def _ext_complete_dfa(self, operation: str):
        """Renvoie un DFA complet équivalent (complété, ou déterminisé)."""
        self._ext_require_dfa_or_nfa(operation)
        if isinstance(self, DFA):
            return self.complete()
        return self.determinize()

    def _ext_check_comparable(self, other, operation: str) -> None:
        """Vérifie que `other` est un automate étendu de même alphabet."""
        if not hasattr(other, "_ext_complete_dfa"):
            raise TypeError(
                f"{operation} attend un automate étendu "
                "(ExtendedDFA ou ExtendedNFA)"
            )
        if self.input_symbols != other.input_symbols:
            raise ValueError(
                f"{operation} : les deux automates doivent avoir "
                "le même alphabet"
            )

    # ------------------------------------------------------------------
    # Produit cartésien (n° 23)
    # ------------------------------------------------------------------

    def product(
        self, other, accept: Optional[Callable[[bool, bool], bool]] = None
    ):
        """Construit le produit cartésien de deux automates.

        Les deux automates sont d'abord rendus déterministes et complets. On
        construit ensuite « paresseusement » seulement les couples d'états
        accessibles, à partir du couple des états initiaux. Un couple est
        final quand `accept(p est final, q est final)` vaut True.

        Parameters
        ----------
        other : autre automate étendu, de même alphabet.
        accept : fonction de deux booléens qui décide si un couple est final.
            Par défaut, l'intersection (les deux états sont finaux).

        Returns
        -------
        ExtendedDFA complet dont les états sont des couples (p, q).

        Raises
        ------
        ValueError
            Si les alphabets sont différents.
        TypeError
            Si `other` n'est pas un automate étendu.

        Complexité
        ----------
        O(|Q1| · |Q2| · |Σ|) (plus la déterminisation d'un éventuel NFA).

        Exemple
        -------
        >>> both = even_a.product(ends_with_a)
        >>> both.accepts_input("aa")
        True
        >>> both.accepts_input("a")
        False
        """
        self._ext_check_comparable(other, "product")
        from ..dfa import ExtendedDFA

        if accept is None:
            accept = _both
        first = self._ext_complete_dfa("product")
        second = other._ext_complete_dfa("product")
        symbols = sorted(first.input_symbols, key=str)
        start = (first.initial_state, second.initial_state)
        states = {start}
        transitions = {}
        queue = deque([start])
        while queue:
            pair = queue.popleft()
            left, right = pair
            transitions[pair] = {}
            for symbol in symbols:
                target = (
                    first.transitions[left][symbol],
                    second.transitions[right][symbol],
                )
                transitions[pair][symbol] = target
                if target not in states:
                    states.add(target)
                    queue.append(target)
        finals = {
            pair for pair in states
            if accept(
                pair[0] in first.final_states, pair[1] in second.final_states
            )
        }
        return ExtendedDFA(
            states=states,
            input_symbols=first.input_symbols,
            transitions=transitions,
            initial_state=start,
            final_states=finals,
        )

    # ------------------------------------------------------------------
    # Inclusion, égalité, disjonction (n° 24 et 25)
    # ------------------------------------------------------------------

    def language_subset(self, other) -> bool:
        """Teste l'inclusion de langages : L(self) ⊆ L(other).

        Le langage de `self` est inclus dans celui de `other` si l'ensemble
        des mots de `self` qui ne sont pas dans `other` est vide : on teste le
        vide du produit où les couples finaux sont « final dans self et non
        final dans other ».

        Complexité
        ----------
        O(|Q1| · |Q2| · |Σ|) pour deux DFA.

        Exemple
        -------
        >>> even_a.language_subset(even_a)
        True
        >>> even_a.language_subset(ends_with_a)
        False
        """
        difference = self.product(
            other, lambda in_first, in_second: in_first and not in_second
        )
        return difference.is_empty()

    def language_equals(self, other) -> bool:
        """Teste l'égalité de langages, par double inclusion.

        Complexité
        ----------
        O(|Q1| · |Q2| · |Σ|) pour deux DFA.

        Exemple
        -------
        >>> even_a.language_equals(even_a.complement().complement())
        True
        >>> even_a.language_equals(ends_with_a)
        False
        """
        return self.language_subset(other) and other.language_subset(self)

    def language_disjoint(self, other) -> bool:
        """Teste si les deux langages n'ont aucun mot en commun.

        C'est le test du vide de l'intersection.

        Complexité
        ----------
        O(|Q1| · |Q2| · |Σ|) pour deux DFA.

        Exemple
        -------
        >>> even_a.language_disjoint(even_a.complement())
        True
        >>> even_a.language_disjoint(ends_with_a)
        False
        """
        return self.product(other).is_empty()

    # ------------------------------------------------------------------
    # Isomorphisme (n° 26)
    # ------------------------------------------------------------------

    def is_isomorphic(self, other) -> bool:
        """Teste si deux DFA sont identiques au renommage des états près.

        On parcourt les deux automates en parallèle à partir des états
        initiaux, en construisant une correspondance entre les états. Les
        automates sont isomorphes si cette correspondance est une bijection
        qui respecte les états finaux et les transitions. Tous les états
        doivent être accessibles (sinon le résultat est False : utiliser
        `trim()` ou `minimize()` avant). Deux alphabets différents donnent
        False.

        Raises
        ------
        TypeError
            Si l'un des deux automates n'est pas un DFA.

        Complexité
        ----------
        O(|Q| · |Σ|).

        Exemple
        -------
        >>> even_a.is_isomorphic(even_a)
        True
        >>> even_a.is_isomorphic(ends_with_a)
        False
        """
        if not (isinstance(self, DFA) and isinstance(other, DFA)):
            raise TypeError("is_isomorphic n'est défini que pour deux DFA")
        if self.input_symbols != other.input_symbols:
            return False
        if len(self.states) != len(other.states):
            return False
        mapping = {self.initial_state: other.initial_state}
        inverse = {other.initial_state: self.initial_state}
        queue = deque([self.initial_state])
        while queue:
            left = queue.popleft()
            right = mapping[left]
            if (left in self.final_states) != (right in other.final_states):
                return False
            arrows_left = self.transitions.get(left, {})
            arrows_right = other.transitions.get(right, {})
            if set(arrows_left) != set(arrows_right):
                return False
            for symbol, next_left in arrows_left.items():
                next_right = arrows_right[symbol]
                if next_left in mapping:
                    if mapping[next_left] != next_right:
                        return False
                else:
                    if next_right in inverse:
                        return False
                    mapping[next_left] = next_right
                    inverse[next_right] = next_left
                    queue.append(next_left)
        return len(mapping) == len(self.states)