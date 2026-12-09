"""Simulation, ε-fermeture, déterminisation et suppression des ε-transitions."""

from collections import deque
from collections.abc import Hashable, Iterable
from typing import FrozenSet

from automata.fa.dfa import DFA
from automata.fa.nfa import NFA


class SimulationMixin:
    """Mixin regroupant l'exécution d'un mot et les algorithmes sur les ε.

    S'appuie sur `ConversionMixin` pour le contrôle du type d'automate.

    Exemple commun aux méthodes de cette classe ::

        >>> from automata_extensions.fa import ExtendedNFA
        >>> nfa = ExtendedNFA(
        ...     states={"q0", "q1", "q2"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "q0": {"": {"q1"}},
        ...         "q1": {"a": {"q1", "q2"}},
        ...     },
        ...     initial_state="q0",
        ...     final_states={"q2"},
        ... )

    Ce NFA reconnaît les mots « a », « aa », « aaa », ...
    """

    __slots__ = ()

    # ------------------------------------------------------------------
    # Outils internes
    # ------------------------------------------------------------------

    def _ext_closure_of(self, states) -> FrozenSet:
        """ε-fermeture d'un ensemble d'états (sans vérification)."""
        closure = set(states)
        if isinstance(self, NFA):
            stack = list(closure)
            while stack:
                state = stack.pop()
                for target in self.transitions.get(state, {}).get("", ()):
                    if target not in closure:
                        closure.add(target)
                        stack.append(target)
        return frozenset(closure)

    def _ext_as_state_set(self, states) -> FrozenSet:
        """Transforme un état seul ou un ensemble d'états en frozenset."""
        try:
            if states in self.states:
                return frozenset({states})
        except TypeError:  # un ensemble n'est pas hashable : ce n'est pas un état
            pass
        if isinstance(states, str):
            raise ValueError(f"état inconnu : {states!r}")
        result = frozenset(states)
        unknown = result - self.states
        if unknown:
            raise ValueError(f"états inconnus : {sorted(map(repr, unknown))}")
        return result

    # ------------------------------------------------------------------
    # ε-fermeture (n° 34)
    # ------------------------------------------------------------------

    def epsilon_closure(self, states) -> FrozenSet:
        """Calcule l'ε-fermeture d'un état ou d'un ensemble d'états.

        C'est l'ensemble des états atteignables en suivant uniquement des
        ε-transitions (les états de départ sont inclus). Pour un DFA, qui n'a
        pas d'ε-transition, la fermeture est l'ensemble de départ.

        Parameters
        ----------
        states : un état, ou un ensemble d'états.

        Returns
        -------
        frozenset
            L'ε-fermeture.

        Raises
        ------
        ValueError
            Si un état est inconnu.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> sorted(nfa.epsilon_closure("q0"))
        ['q0', 'q1']
        """
        self._ext_require_dfa_or_nfa("epsilon_closure")
        return self._ext_closure_of(self._ext_as_state_set(states))

    # ------------------------------------------------------------------
    # Reconnaissance d'un mot et trace (n° 15 et 16)
    # ------------------------------------------------------------------

    def trace(self, word: Iterable[Hashable]) -> tuple:
        """Calcule la trace d'exécution d'un mot.

        La trace est la suite des ensembles d'états actifs : d'abord l'ε-fermeture
        de l'état initial, puis un ensemble après chaque symbole lu. Pour un DFA,
        chaque ensemble a un seul état, ou aucun si l'automate est bloqué.

        Parameters
        ----------
        word : le mot (une chaîne, ou une suite de symboles).

        Returns
        -------
        tuple
            Tuple de frozensets, de longueur len(word) + 1.

        Raises
        ------
        ValueError
            Si le mot contient un symbole absent de l'alphabet.

        Complexité
        ----------
        O(|w| · (|Q| + |E|)).

        Exemple
        -------
        >>> [sorted(step) for step in nfa.trace("a")]
        [['q0', 'q1'], ['q1', 'q2']]
        """
        self._ext_require_dfa_or_nfa("trace")
        unknown = set(word) - self.input_symbols
        if unknown:
            raise ValueError(f"symboles inconnus : {sorted(map(repr, unknown))}")
        active = self._ext_closure_of({self.initial_state})
        steps = [active]
        for symbol in word:
            reached = set()
            for state in active:
                arrows = self.transitions.get(state, {})
                if isinstance(self, DFA):
                    if symbol in arrows:
                        reached.add(arrows[symbol])
                else:
                    reached.update(arrows.get(symbol, ()))
            active = self._ext_closure_of(reached)
            steps.append(active)
        return tuple(steps)

    def accepts(self, word: Iterable[Hashable]) -> bool:
        """Teste si l'automate reconnaît le mot, en simulant son exécution.

        Le mot est accepté si le dernier ensemble de la trace contient un
        état final.

        Complexité
        ----------
        O(|w| · (|Q| + |E|)).

        Exemple
        -------
        >>> nfa.accepts("aa")
        True
        >>> nfa.accepts("")
        False
        """
        return bool(self.trace(word)[-1] & self.final_states)

    # ------------------------------------------------------------------
    # Déterminisation (n° 35)
    # ------------------------------------------------------------------

    def determinize(self):
        """Détermine l'automate par la construction des sous-ensembles.

        Chaque état du DFA est un ensemble d'états du NFA. On part de
        l'ε-fermeture de l'état initial, puis on construit seulement les
        ensembles accessibles. L'ensemble vide joue le rôle de puits, donc le
        DFA obtenu est complet. Un DFA est renvoyé tel quel.

        Returns
        -------
        ExtendedDFA dont les états sont des frozensets d'états du NFA.

        Complexité
        ----------
        O(2^|Q| · |Σ| · |Q|) dans le pire cas.

        Exemple
        -------
        >>> dfa = nfa.determinize()
        >>> len(dfa.states)
        3
        >>> dfa.accepts_input("aa")
        True
        """
        self._ext_require_dfa_or_nfa("determinize")
        if isinstance(self, DFA):
            return self
        from ..dfa import ExtendedDFA

        start = self._ext_closure_of({self.initial_state})
        states = {start}
        transitions = {}
        queue = deque([start])
        while queue:
            subset = queue.popleft()
            transitions[subset] = {}
            for symbol in sorted(self.input_symbols, key=str):
                reached = set()
                for state in subset:
                    reached.update(self.transitions.get(state, {}).get(symbol, ()))
                target = self._ext_closure_of(reached)
                transitions[subset][symbol] = target
                if target not in states:
                    states.add(target)
                    queue.append(target)
        finals = {subset for subset in states if subset & self.final_states}
        return ExtendedDFA(
            states=states,
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=start,
            final_states=finals,
        )

    # ------------------------------------------------------------------
    # Suppression des ε-transitions (n° 37)
    # ------------------------------------------------------------------

    def remove_epsilon(self):
        """Supprime les ε-transitions en les propageant avec les ε-fermetures.

        Les états restent les mêmes. Pour chaque état p et chaque symbole a,
        la nouvelle transition mène à l'ε-fermeture des états atteints par a
        depuis l'ε-fermeture de p. Un état devient final si son ε-fermeture
        contient un état final. Un DFA est renvoyé tel quel.

        Returns
        -------
        Automate sans ε-transition qui reconnaît le même langage.

        Complexité
        ----------
        O(|Q| · |Σ| · (|Q| + |E|)).

        Exemple
        -------
        >>> sorted(nfa.remove_epsilon().transitions["q0"]["a"])
        ['q1', 'q2']
        """
        self._ext_require_dfa_or_nfa("remove_epsilon")
        if isinstance(self, DFA):
            return self
        transitions = {state: {} for state in self.states}
        for state in self.states:
            closure = self._ext_closure_of({state})
            for symbol in self.input_symbols:
                reached = set()
                for member in closure:
                    reached.update(
                        self.transitions.get(member, {}).get(symbol, ())
                    )
                target = self._ext_closure_of(reached)
                if target:
                    transitions.setdefault(state, {})[symbol] = set(target)
        finals = {
            state for state in self.states
            if self._ext_closure_of({state}) & self.final_states
        }
        return self.__class__(
            states=self.states,
            input_symbols=self.input_symbols,
            transitions=transitions,
            initial_state=self.initial_state,
            final_states=finals,
        )