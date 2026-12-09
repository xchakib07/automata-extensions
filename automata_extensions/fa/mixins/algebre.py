"""Morphismes d'automates et monoïde syntaxique."""

from collections import deque
from typing import Dict, Optional

from automata.fa.dfa import DFA

from .visualisation import _sort_key


def _build_monoid(dfa):
    """Construit le monoïde des transformations d'un DFA complet.

    On part de la transformation identité (mot vide), puis on ajoute les
    mots lettre par lettre, en parcours en largeur : un mot n'est gardé que si
    sa transformation est nouvelle. Le mot gardé est donc le plus petit.
    """
    from ...algebra import MonoidElement, SyntacticMonoid

    states = sorted(dfa.states, key=_sort_key)
    index = {state: number for number, state in enumerate(states)}
    symbols = sorted(dfa.input_symbols, key=str)
    generator = {
        symbol: tuple(index[dfa.transitions[state][symbol]] for state in states)
        for symbol in symbols
    }
    identity = tuple(range(len(states)))
    elements = [MonoidElement("", identity)]
    position = {identity: 0}
    queue = deque([0])
    while queue:
        current = elements[queue.popleft()]
        for symbol in symbols:
            # On lit le mot courant, puis la lettre.
            image = tuple(generator[symbol][i] for i in current.transformation)
            if image not in position:
                position[image] = len(elements)
                elements.append(
                    MonoidElement(current.word + str(symbol), image)
                )
                queue.append(position[image])
    table = tuple(
        tuple(
            position[tuple(y.transformation[i] for i in x.transformation)]
            for y in elements
        )
        for x in elements
    )
    initial = index[dfa.initial_state]
    accepting = frozenset(
        number for number, element in enumerate(elements)
        if states[element.transformation[initial]] in dfa.final_states
    )
    generators = tuple((symbol, position[generator[symbol]]) for symbol in symbols)
    return SyntacticMonoid(tuple(elements), table, accepting, generators)


class AlgebreMixin:
    """Mixin regroupant les morphismes d'automates et le monoïde syntaxique.

    S'appuie sur `ConversionMixin` (reconstruction, arêtes), `RelationsMixin`
    (complétion), `MinimisationMixin` (DFA minimal) et sur le package
    `automata_extensions.algebra`. Ne fonctionne pas sur un GNFA.
    """

    __slots__ = ()

    def _ext_check_target(self, other, operation: str) -> None:
        """Vérifie que `other` est un automate étendu (DFA ou NFA)."""
        self._ext_require_dfa_or_nfa(operation)
        if not hasattr(other, "_ext_edges"):
            raise TypeError(
                f"{operation} attend un automate étendu "
                "(ExtendedDFA ou ExtendedNFA)"
            )
        other._ext_require_dfa_or_nfa(operation)

    # ------------------------------------------------------------------
    # Morphismes (n° 61)
    # ------------------------------------------------------------------

    def is_morphism(self, mapping, other) -> bool:
        """Teste si `mapping` est un morphisme d'automates de self vers other.

        Une application des états de self vers ceux de other est un morphisme
        si elle envoie l'état initial sur l'état initial, un état sur un état
        final exactement quand il est final, et chaque transition p --a--> q
        sur une transition mapping[p] --a--> mapping[q] de other. Les deux
        automates doivent avoir le même alphabet. Un morphisme envoie les mots
        acceptés par self sur des mots acceptés par other : L(self) ⊆ L(other).

        Parameters
        ----------
        mapping : dictionnaire {état de self: état de other}, défini sur tous
            les états de self.
        other : automate étendu (DFA ou NFA).

        Raises
        ------
        TypeError
            Si `other` n'est pas un automate étendu, ou pour un GNFA.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> redundant = ExtendedDFA(
        ...     states={"e1", "e2", "o"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "e1": {"a": "o", "b": "e2"},
        ...         "e2": {"a": "o", "b": "e1"},
        ...         "o": {"a": "e1", "b": "o"},
        ...     },
        ...     initial_state="e1",
        ...     final_states={"e1", "e2"},
        ... )
        >>> minimal = ExtendedDFA(
        ...     states={"e", "o"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "e": {"a": "o", "b": "e"},
        ...         "o": {"a": "e", "b": "o"},
        ...     },
        ...     initial_state="e",
        ...     final_states={"e"},
        ... )
        >>> redundant.is_morphism({"e1": "e", "e2": "e", "o": "o"}, minimal)
        True
        """
        self._ext_check_target(other, "is_morphism")
        if self.input_symbols != other.input_symbols:
            return False
        if set(mapping) != set(self.states):
            return False
        if not set(mapping.values()) <= set(other.states):
            return False
        if mapping[self.initial_state] != other.initial_state:
            return False
        for state in self.states:
            if (state in self.final_states) != (
                mapping[state] in other.final_states
            ):
                return False
        other_edges = set(other._ext_edges())
        return all(
            (mapping[source], symbol, mapping[target]) in other_edges
            for source, symbol, target in self._ext_edges()
        )

    def find_morphism(self, other) -> Optional[Dict]:
        """Cherche le morphisme d'un DFA vers un autre DFA (n° 61).

        Le morphisme, s'il existe, est unique : on le construit en parcourant
        en parallèle les deux automates depuis les états initiaux. Tous les
        états de self doivent être accessibles (sinon le résultat est None :
        utiliser `trim()` avant).

        Returns
        -------
        dict ou None
            L'application {état de self: état de other}, ou None s'il n'y a
            pas de morphisme.

        Raises
        ------
        TypeError
            Si l'un des deux automates n'est pas un DFA étendu.

        Complexité
        ----------
        O(|Q| · |Σ|).

        Exemple
        -------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> redundant = ExtendedDFA(
        ...     states={"e1", "e2", "o"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "e1": {"a": "o", "b": "e2"},
        ...         "e2": {"a": "o", "b": "e1"},
        ...         "o": {"a": "e1", "b": "o"},
        ...     },
        ...     initial_state="e1",
        ...     final_states={"e1", "e2"},
        ... )
        >>> minimal = redundant.minimize()
        >>> redundant.find_morphism(minimal)["e2"]
        'q0'
        """
        if not (isinstance(self, DFA) and isinstance(other, DFA)):
            raise TypeError("find_morphism n'est défini que pour deux DFA")
        if self.input_symbols != other.input_symbols:
            return None
        mapping = {self.initial_state: other.initial_state}
        queue = deque([self.initial_state])
        while queue:
            source = queue.popleft()
            image = mapping[source]
            for symbol, target in self.transitions.get(source, {}).items():
                image_target = other.transitions.get(image, {}).get(symbol)
                if image_target is None:
                    return None
                if target in mapping:
                    if mapping[target] != image_target:
                        return None
                else:
                    mapping[target] = image_target
                    queue.append(target)
        if len(mapping) != len(self.states):
            return None
        return mapping if self.is_morphism(mapping, other) else None

    def quotient_automaton(self, partition):
        """Fusionne les états de chaque bloc d'une partition (n° 61).

        Les états du nouvel automate sont les blocs (des frozensets d'états),
        et l'application qui envoie chaque état sur son bloc est un morphisme.
        Chaque bloc doit contenir des états tous finaux ou tous non finaux ;
        pour un DFA, la partition doit aussi être compatible avec les
        transitions (les états d'un même bloc mènent, par une même lettre, vers
        un même bloc). Pour un NFA, le langage peut grandir : L(self) ⊆
        L(quotient).

        Parameters
        ----------
        partition : ensemble de blocs qui recouvre exactement les états sans
            chevauchement (par exemple le résultat de `equivalence_classes()`).

        Returns
        -------
        tuple
            Le couple (automate quotient, projection), où la projection est le
            dictionnaire {état: bloc}.

        Raises
        ------
        ValueError
            Si la partition est mal formée ou incompatible.
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> redundant = ExtendedDFA(
        ...     states={"e1", "e2", "o"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "e1": {"a": "o", "b": "e2"},
        ...         "e2": {"a": "o", "b": "e1"},
        ...         "o": {"a": "e1", "b": "o"},
        ...     },
        ...     initial_state="e1",
        ...     final_states={"e1", "e2"},
        ... )
        >>> quotient, projection = redundant.quotient_automaton(
        ...     [{"e1", "e2"}, {"o"}]
        ... )
        >>> len(quotient.states)
        2
        """
        self._ext_require_dfa_or_nfa("quotient_automaton")
        blocks = [frozenset(block) for block in partition]
        covered = set()
        for block in blocks:
            if not block:
                raise ValueError("un bloc de la partition est vide")
            if covered & block:
                raise ValueError("les blocs de la partition se chevauchent")
            covered |= block
        if covered != set(self.states):
            raise ValueError(
                "la partition doit recouvrir exactement les états"
            )
        block_of = {state: block for block in blocks for state in block}
        for block in blocks:
            if len({state in self.final_states for state in block}) > 1:
                raise ValueError(
                    "un bloc mélange des états finaux et non finaux"
                )
        if isinstance(self, DFA):
            for block in blocks:
                for symbol in self.input_symbols:
                    defined = {
                        symbol in self.transitions.get(state, {})
                        for state in block
                    }
                    targets = {
                        block_of[self.transitions[state][symbol]]
                        for state in block
                        if symbol in self.transitions.get(state, {})
                    }
                    if len(defined) > 1 or len(targets) > 1:
                        raise ValueError(
                            "partition incompatible avec les transitions"
                        )
        edges = {
            (block_of[source], symbol, block_of[target])
            for source, symbol, target in self._ext_edges()
        }
        quotient = self._ext_rebuild(
            frozenset(blocks),
            edges,
            block_of[self.initial_state],
            {block_of[state] for state in self.final_states},
        )
        return quotient, dict(block_of)

    # ------------------------------------------------------------------
    # Monoïde syntaxique (n° 62)
    # ------------------------------------------------------------------

    def transition_monoid(self):
        """Calcule le monoïde des transformations du DFA complet.

        Chaque mot w induit une transformation des états : l'état p est envoyé
        sur l'état atteint en lisant w depuis p. L'ensemble de ces
        transformations, avec la composition, est le monoïde de transition de
        l'automate (un NFA est d'abord déterminisé, un DFA partiel complété).

        Returns
        -------
        SyntacticMonoid
            Le monoïde, avec sa table de multiplication.

        Raises
        ------
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        O(n^2 · |Q|), où n est la taille du monoïde.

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
        >>> len(dfa.transition_monoid())
        2
        """
        return _build_monoid(self._ext_complete_dfa("transition_monoid"))

    def syntactic_monoid(self):
        """Calcule le monoïde syntaxique du langage (n° 62).

        C'est le monoïde de transition du DFA minimal : deux mots sont dans le
        même élément s'ils s'insèrent de la même façon dans tout contexte
        (x·u·y ∈ L si et seulement si x·v·y ∈ L).

        Returns
        -------
        SyntacticMonoid
            Le monoïde, avec sa table de multiplication et les éléments qui
            contiennent les mots du langage.

        Raises
        ------
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        Celle de la minimisation, plus O(n^2 · |Q|) pour le monoïde.

        Exemple
        -------
        >>> from automata_extensions.regex import parse
        >>> monoid = parse("ab").to_nfa(alphabet={"a", "b"}).syntactic_monoid()
        >>> len(monoid)
        5
        """
        return _build_monoid(self.minimize())