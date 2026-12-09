"""Algorithmes de graphe : composantes fortement connexes, langage infini."""

from typing import FrozenSet


class GrapheMixin:
    """Mixin regroupant des algorithmes de graphe sur les automates finis.

    S'appuie sur `AnalyseMixin`, `ConversionMixin` et `SimulationMixin`.

    Exemple commun aux méthodes de cette classe ::

        >>> from automata_extensions.fa import ExtendedNFA
        >>> nfa = ExtendedNFA(
        ...     states={"q0", "q1", "q2", "q3"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "q0": {"a": {"q1"}},
        ...         "q1": {"a": {"q2"}},
        ...         "q2": {"a": {"q1"}, "b": {"q3"}},
        ...     },
        ...     initial_state="q0",
        ...     final_states={"q3"},
        ... )
    """

    __slots__ = ()

    def strongly_connected_components(self) -> FrozenSet[FrozenSet]:
        """Calcule les composantes fortement connexes (algorithme de Kosaraju).

        Deux états sont dans la même composante s'ils sont atteignables l'un
        depuis l'autre. Les composantes forment une partition des états.

        1. Un premier parcours en profondeur note l'ordre de fin de visite.
        2. On parcourt ensuite le graphe renversé, dans l'ordre inverse de
           fin de visite : chaque parcours donne une composante.

        Returns
        -------
        frozenset
            Ensemble de composantes, chacune étant un frozenset d'états.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> sorted(map(sorted, nfa.strongly_connected_components()))
        [['q0'], ['q1', 'q2'], ['q3']]
        """
        order = []
        visited = set()

        def explore(state):
            visited.add(state)
            for successor in sorted(self._successors(state), key=str):
                if successor not in visited:
                    explore(successor)
            order.append(state)

        for state in sorted(self.states, key=str):
            if state not in visited:
                explore(state)

        predecessors = self._predecessors_map()
        assigned = set()
        components = []
        for state in reversed(order):
            if state in assigned:
                continue
            assigned.add(state)
            component = set()
            stack = [state]
            while stack:
                current = stack.pop()
                component.add(current)
                for predecessor in predecessors[current]:
                    if predecessor not in assigned:
                        assigned.add(predecessor)
                        stack.append(predecessor)
            components.append(frozenset(component))
        return frozenset(components)

    def is_finite(self) -> bool:
        """Teste si le langage reconnu est fini.

        Le langage est infini s'il existe un cycle qui passe par des états
        utiles. Les ε-transitions sont supprimées d'abord : un cycle formé
        uniquement d'ε-transitions ne produit aucun mot de plus.

        Complexité
        ----------
        O(|Q| · (|Q| + |E|)), à cause de la suppression des ε-transitions.

        Exemple
        -------
        >>> nfa.is_finite()
        False
        """
        self._ext_require_dfa_or_nfa("is_finite")
        return not self.remove_epsilon().trim().has_cycle()