"""Minimisation : états distinguables, classes d'équivalence, DFA minimal."""

from collections import deque
from typing import FrozenSet

from automata.fa.dfa import DFA


def _marked_pairs(dfa) -> FrozenSet[FrozenSet]:
    """Calcule les couples d'états distinguables d'un DFA complet.

    On marque d'abord les couples (final, non final), puis on marque un couple
    dès qu'une lettre l'envoie sur un couple déjà marqué, jusqu'à stabilité.
    """
    states = sorted(dfa.states, key=str)
    symbols = sorted(dfa.input_symbols, key=str)
    pairs = [
        frozenset({first, second})
        for index, first in enumerate(states)
        for second in states[index + 1:]
    ]
    marked = set()
    for pair in pairs:
        first, second = pair
        if (first in dfa.final_states) != (second in dfa.final_states):
            marked.add(pair)
    changed = True
    while changed:
        changed = False
        for pair in pairs:
            if pair in marked:
                continue
            first, second = pair
            for symbol in symbols:
                target = frozenset({
                    dfa.transitions[first][symbol],
                    dfa.transitions[second][symbol],
                })
                if target in marked:
                    marked.add(pair)
                    changed = True
                    break
    return frozenset(marked)


def _classes(dfa, marked) -> FrozenSet[FrozenSet]:
    """Regroupe les états non distinguables en classes d'équivalence."""
    classes = set()
    for state in dfa.states:
        classes.add(frozenset(
            other for other in dfa.states
            if other == state or frozenset({state, other}) not in marked
        ))
    return frozenset(classes)


class MinimisationMixin:
    """Mixin regroupant les algorithmes de minimisation des automates.

    S'appuie sur `RelationsMixin` (`_ext_complete_dfa`) et `AnalyseMixin`
    (états accessibles). Un NFA est d'abord déterminisé : ses états sont alors
    des ensembles d'états.

    Exemple commun aux méthodes de cette classe ::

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

    Ce DFA reconnaît les mots qui ont un nombre pair de « a ». Les états
    « e1 » et « e2 » jouent le même rôle : ils sont équivalents.
    """

    __slots__ = ()

    def distinguishable_pairs(self) -> FrozenSet[FrozenSet]:
        """Calcule les couples d'états distinguables.

        Deux états sont distinguables s'il existe un mot qui mène l'un à un
        état final et l'autre à un état non final. L'automate est d'abord
        complété (un état « puits » peut apparaître dans le résultat).

        Returns
        -------
        frozenset
            Ensemble de couples {p, q}, chacun étant un frozenset de 2 états.

        Complexité
        ----------
        O(|Q|^4 · |Σ|) dans le pire cas (algorithme pédagogique).

        Exemple
        -------
        >>> sorted(map(sorted, redundant.distinguishable_pairs()))
        [['e1', 'o'], ['e2', 'o']]
        """
        dfa = self._ext_complete_dfa("distinguishable_pairs")
        return _marked_pairs(dfa)

    def equivalence_classes(self) -> FrozenSet[FrozenSet]:
        """Calcule les classes d'équivalence de Myhill-Nerode des états.

        Deux états sont équivalents s'ils ne sont pas distinguables. Les
        classes forment une partition des états de l'automate complet.

        Returns
        -------
        frozenset
            Ensemble de classes, chacune étant un frozenset d'états.

        Complexité
        ----------
        O(|Q|^4 · |Σ|) dans le pire cas.

        Exemple
        -------
        >>> sorted(map(sorted, redundant.equivalence_classes()))
        [['e1', 'e2'], ['o']]
        """
        dfa = self._ext_complete_dfa("equivalence_classes")
        return _classes(dfa, _marked_pairs(dfa))

    def is_minimal(self) -> bool:
        """Teste si le DFA est minimal.

        Un DFA est minimal s'il est complet, si tous ses états sont
        accessibles et si chaque classe d'équivalence contient un seul état.

        Raises
        ------
        TypeError
            Si l'automate n'est pas un DFA.

        Complexité
        ----------
        O(|Q|^4 · |Σ|) dans le pire cas.

        Exemple
        -------
        >>> redundant.is_minimal()
        False
        >>> redundant.minimize().is_minimal()
        True
        """
        if not isinstance(self, DFA):
            raise TypeError("is_minimal n'est défini que pour un DFA")
        if not self.is_complete():
            return False
        if self.accessible_states() != self.states:
            return False
        classes = _classes(self, _marked_pairs(self))
        return all(len(group) == 1 for group in classes)

    def minimize(self):
        """Calcule le DFA minimal complet qui reconnaît le même langage.

        1. On complète (ou on détermine) l'automate.
        2. On supprime les états inaccessibles.
        3. On fusionne les états équivalents.

        Les états du résultat sont renommés q0, q1, ... dans l'ordre d'un
        parcours en largeur : deux DFA minimaux de même langage sont donc
        isomorphes (et ici identiques).

        Returns
        -------
        ExtendedDFA minimal et complet.

        Complexité
        ----------
        O(|Q|^4 · |Σ|) dans le pire cas.

        Exemple
        -------
        >>> small = redundant.minimize()
        >>> len(small.states)
        2
        >>> small.accepts_input("aab")
        True
        """
        from ..dfa import ExtendedDFA

        dfa = self._ext_complete_dfa("minimize")
        dfa = dfa.induced_subautomaton(dfa.accessible_states())
        classes = _classes(dfa, _marked_pairs(dfa))
        class_of = {state: group for group in classes for state in group}
        symbols = sorted(dfa.input_symbols, key=str)

        start = class_of[dfa.initial_state]
        names = {start: "q0"}
        transitions = {}
        queue = deque([start])
        while queue:
            group = queue.popleft()
            representative = next(iter(group))
            transitions[names[group]] = {}
            for symbol in symbols:
                target = class_of[dfa.transitions[representative][symbol]]
                if target not in names:
                    names[target] = f"q{len(names)}"
                    queue.append(target)
                transitions[names[group]][symbol] = names[target]
        finals = {
            names[group] for group in names if group & dfa.final_states
        }
        return ExtendedDFA(
            states=set(names.values()),
            input_symbols=dfa.input_symbols,
            transitions=transitions,
            initial_state="q0",
            final_states=finals,
        )