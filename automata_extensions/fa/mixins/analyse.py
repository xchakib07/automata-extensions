"""Algorithmes d'analyse des automates finis (accessibilité, cycles, ...)."""

from collections import deque
from collections.abc import Hashable
from typing import FrozenSet

from automata.fa.dfa import DFA
from automata.fa.gnfa import GNFA
from automata.fa.nfa import NFA


class AnalyseMixin:
    """Mixin regroupant les algorithmes d'analyse sur les automates finis.

    Exemple commun aux méthodes de cette classe ::

        >>> from automata_extensions.fa import ExtendedNFA
        >>> nfa = ExtendedNFA(
        ...     states={"q0", "q1", "q2", "q3"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "q0": {"a": {"q1"}},
        ...         "q1": {"b": {"q2"}, "a": {"q3"}},
        ...         "q3": {"a": {"q3"}},
        ...     },
        ...     initial_state="q0",
        ...     final_states={"q2"},
        ... )
    """

    __slots__ = ()

    # ------------------------------------------------------------------
    # Outils internes
    # ------------------------------------------------------------------

    def _successors(self, state) -> FrozenSet:
        """Renvoie les états atteints en une transition depuis `state`.

        Fonctionne pour les DFA, les NFA (ε-transitions comprises) et les GNFA.
        """
        result = set()
        arrows = self.transitions.get(state, {})
        if isinstance(self, DFA):
            result.update(arrows.values())
        elif isinstance(self, NFA):
            for targets in arrows.values():
                result.update(targets)
        elif isinstance(self, GNFA):
            for target, regex in arrows.items():
                if regex is not None:
                    result.add(target)
        return frozenset(result)

    def _predecessors_map(self) -> dict:
        """Renvoie un dictionnaire : état -> ensemble de ses prédécesseurs."""
        preds = {state: set() for state in self.states}
        for state in self.states:
            for successor in self._successors(state):
                preds[successor].add(state)
        return preds

    def _accepting_states(self) -> FrozenSet:
        """Renvoie les états acceptants (l'unique état final d'un GNFA)."""
        if isinstance(self, GNFA):
            return frozenset({self.final_state})
        return frozenset(self.final_states)

    def _check_state(self, state) -> None:
        """Lève ValueError si `state` n'est pas un état de l'automate."""
        if state not in self.states:
            raise ValueError(f"état inconnu : {state!r}")

    # ------------------------------------------------------------------
    # Parcours (n° 1 et 2)
    # ------------------------------------------------------------------

    def bfs(self, start: Hashable = None) -> tuple:
        """Parcours en largeur (BFS), à l'aide d'une file.

        Les successeurs sont visités dans l'ordre alphabétique pour que
        l'ordre de visite soit toujours le même.

        Parameters
        ----------
        start : état de départ (l'état initial par défaut).

        Returns
        -------
        tuple
            États visités, dans l'ordre de visite.

        Complexité
        ----------
        O(|Q| + |E|), où |E| est le nombre de transitions.

        Exemple
        -------
        >>> nfa.bfs()
        ('q0', 'q1', 'q2', 'q3')
        """
        if start is None:
            start = self.initial_state
        self._check_state(start)
        order = []
        visited = {start}
        queue = deque([start])
        while queue:
            state = queue.popleft()
            order.append(state)
            for successor in sorted(self._successors(state), key=str):
                if successor not in visited:
                    visited.add(successor)
                    queue.append(successor)
        return tuple(order)

    def dfs_iterative(self, start: Hashable = None) -> tuple:
        """Parcours en profondeur (DFS) itératif, à l'aide d'une pile.

        Parameters
        ----------
        start : état de départ (l'état initial par défaut).

        Returns
        -------
        tuple
            États visités, dans l'ordre de visite (ordre préfixe).

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> nfa.dfs_iterative()
        ('q0', 'q1', 'q2', 'q3')
        """
        if start is None:
            start = self.initial_state
        self._check_state(start)
        order = []
        visited = set()
        stack = [start]
        while stack:
            state = stack.pop()
            if state in visited:
                continue
            visited.add(state)
            order.append(state)
            # On empile dans l'ordre inverse pour dépiler le plus petit d'abord.
            for successor in sorted(self._successors(state), key=str,
                                    reverse=True):
                if successor not in visited:
                    stack.append(successor)
        return tuple(order)

    def dfs_recursive(self, start: Hashable = None) -> tuple:
        """Parcours en profondeur (DFS) récursif.

        Parameters
        ----------
        start : état de départ (l'état initial par défaut).

        Returns
        -------
        tuple
            États visités, dans l'ordre de visite (ordre préfixe).

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> nfa.dfs_recursive()
        ('q0', 'q1', 'q2', 'q3')
        """
        if start is None:
            start = self.initial_state
        self._check_state(start)
        order = []
        visited = set()

        def visit(state):
            visited.add(state)
            order.append(state)
            for successor in sorted(self._successors(state), key=str):
                if successor not in visited:
                    visit(successor)

        visit(start)
        return tuple(order)

    # ------------------------------------------------------------------
    # Accessibilité et coaccessibilité (n° 3 à 7, 9)
    # ------------------------------------------------------------------

    def accessible_states(self) -> FrozenSet:
        """Calcule l'ensemble des états accessibles depuis l'état initial.

        Returns
        -------
        frozenset
            États atteignables par au moins un chemin depuis l'état initial.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> sorted(nfa.accessible_states())
        ['q0', 'q1', 'q2', 'q3']
        """
        return frozenset(self.bfs())

    def is_accessible(self, state: Hashable) -> bool:
        """Teste si `state` est accessible depuis l'état initial.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> nfa.is_accessible("q3")
        True
        """
        self._check_state(state)
        return state in self.accessible_states()

    def coaccessible_states(self) -> FrozenSet:
        """Calcule les états depuis lesquels on peut atteindre un état final.

        Parcours en largeur sur l'automate renversé, depuis les états
        acceptants.

        Returns
        -------
        frozenset
            États coaccessibles.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> sorted(nfa.coaccessible_states())
        ['q0', 'q1', 'q2']
        """
        predecessors = self._predecessors_map()
        visited = set()
        queue = deque(self._accepting_states())
        while queue:
            state = queue.popleft()
            if state in visited:
                continue
            visited.add(state)
            for predecessor in predecessors[state]:
                if predecessor not in visited:
                    queue.append(predecessor)
        return frozenset(visited)

    def is_coaccessible(self, state: Hashable) -> bool:
        """Teste si un état final est atteignable depuis `state`.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> nfa.is_coaccessible("q3")
        False
        """
        self._check_state(state)
        return state in self.coaccessible_states()

    def useful_states(self) -> FrozenSet:
        """Calcule les états utiles (accessibles et coaccessibles).

        Returns
        -------
        frozenset
            Intersection des états accessibles et coaccessibles.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> sorted(nfa.useful_states())
        ['q0', 'q1', 'q2']
        """
        return self.accessible_states() & self.coaccessible_states()

    def is_trim(self) -> bool:
        """Teste si l'automate est émondé (tous ses états sont utiles).

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> nfa.is_trim()
        False
        """
        return self.useful_states() == frozenset(self.states)

    # ------------------------------------------------------------------
    # Langage vide, voisinage (n° 13, 17, 18)
    # ------------------------------------------------------------------

    def is_empty(self) -> bool:
        """Teste si le langage reconnu est vide.

        Le langage est vide si aucun état accessible n'est acceptant.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> nfa.is_empty()
        False
        """
        return not (self.accessible_states() & self._accepting_states())

    def reachable_from(self, state: Hashable) -> FrozenSet:
        """Calcule les états atteignables depuis `state` (lui-même inclus).

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> sorted(nfa.reachable_from("q1"))
        ['q1', 'q2', 'q3']
        """
        return frozenset(self.bfs(state))

    def predecessors(self, state: Hashable) -> FrozenSet:
        """Calcule les prédécesseurs directs de `state`.

        Ce sont les états qui ont une transition vers `state`.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> sorted(nfa.predecessors("q3"))
        ['q1', 'q3']
        """
        self._check_state(state)
        return frozenset(self._predecessors_map()[state])

    # ------------------------------------------------------------------
    # Cycles (n° 11 et 12)
    # ------------------------------------------------------------------

    def _has_cycle_from_states(self, starts) -> bool:
        """Cherche une arête de retour avec un DFS à trois couleurs."""
        white, grey, black = 0, 1, 2
        color = {state: white for state in self.states}

        def visit(state) -> bool:
            color[state] = grey
            for successor in self._successors(state):
                if color[successor] == grey:
                    return True  # arête de retour : cycle trouvé
                if color[successor] == white and visit(successor):
                    return True
            color[state] = black
            return False

        return any(color[state] == white and visit(state) for state in starts)

    def has_cycle(self) -> bool:
        """Teste si le graphe de l'automate contient un cycle.

        Tous les états sont examinés, même les états inaccessibles.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> nfa.has_cycle()
        True
        """
        return self._has_cycle_from_states(self.states)

    def has_cycle_from(self, state: Hashable) -> bool:
        """Teste s'il existe un cycle atteignable depuis `state`.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> nfa.has_cycle_from("q2")
        False
        """
        self._check_state(state)
        return self._has_cycle_from_states([state])