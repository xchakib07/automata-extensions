"""Passage d'une représentation à l'autre : NFA, DFA, minimisation de Brzozowski."""

from collections import deque

from automata.fa.dfa import DFA


def _reverse_determinized(automaton):
    """Détermine directement l'automate miroir d'un DFA ou d'un NFA.

    L'état initial du miroir est l'ε-fermeture (à l'envers) des états finaux :
    on n'ajoute aucun état artificiel, car il fausserait la minimalité.
    """
    from ..dfa import ExtendedDFA

    back = {}
    for source, symbol, target in automaton._ext_edges():
        back.setdefault((target, symbol), set()).add(source)

    def closure(states):
        result = set(states)
        stack = list(result)
        while stack:
            state = stack.pop()
            for source in back.get((state, ""), ()):
                if source not in result:
                    result.add(source)
                    stack.append(source)
        return frozenset(result)

    symbols = sorted(automaton.input_symbols, key=str)
    start = closure(automaton.final_states)
    states = {start}
    transitions = {}
    queue = deque([start])
    while queue:
        subset = queue.popleft()
        transitions[subset] = {}
        for symbol in symbols:
            reached = set()
            for state in subset:
                reached.update(back.get((state, symbol), ()))
            target = closure(reached)
            transitions[subset][symbol] = target
            if target not in states:
                states.add(target)
                queue.append(target)
    finals = {subset for subset in states if automaton.initial_state in subset}
    return ExtendedDFA(
        states=states,
        input_symbols=automaton.input_symbols,
        transitions=transitions,
        initial_state=start,
        final_states=finals,
    )


def _canonical_dfa(dfa):
    """Renomme les états d'un DFA complet q0, q1, ... (parcours en largeur).

    Seuls les états accessibles sont gardés.
    """
    from ..dfa import ExtendedDFA

    symbols = sorted(dfa.input_symbols, key=str)
    names = {dfa.initial_state: "q0"}
    queue = deque([dfa.initial_state])
    transitions = {}
    while queue:
        state = queue.popleft()
        transitions[names[state]] = {}
        for symbol in symbols:
            target = dfa.transitions[state][symbol]
            if target not in names:
                names[target] = f"q{len(names)}"
                queue.append(target)
            transitions[names[state]][symbol] = names[target]
    return ExtendedDFA(
        states=set(names.values()),
        input_symbols=dfa.input_symbols,
        transitions=transitions,
        initial_state="q0",
        final_states={
            name for state, name in names.items() if state in dfa.final_states
        },
    )


class RepresentationMixin:
    """Mixin regroupant les changements de représentation d'un automate.

    S'appuie sur `ConversionMixin` (complétion, `_ext_edges`) et
    `SimulationMixin` (déterminisation). Ne fonctionne pas sur un GNFA.

    Exemple commun aux méthodes de cette classe ::

        >>> from automata_extensions.fa import ExtendedNFA
        >>> nfa = ExtendedNFA(
        ...     states={"q0", "q1"},
        ...     input_symbols={"a", "b"},
        ...     transitions={"q0": {"a": {"q0", "q1"}, "b": {"q0"}}},
        ...     initial_state="q0",
        ...     final_states={"q1"},
        ... )

    Ce NFA reconnaît les mots qui finissent par « a ».
    """

    __slots__ = ()

    def to_nfa(self):
        """Convertit l'automate en NFA (n° 52, première moitié).

        Un DFA devient un NFA dont chaque transition mène à un ensemble d'un
        seul état. Un NFA est renvoyé tel quel.

        Raises
        ------
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> nfa.to_nfa() is nfa
        True
        """
        self._ext_require_dfa_or_nfa("to_nfa")
        if not isinstance(self, DFA):
            return self
        from ..nfa import ExtendedNFA

        return ExtendedNFA(
            states=self.states,
            input_symbols=self.input_symbols,
            transitions=self._ext_pack(self.states, self._ext_edges(), False),
            initial_state=self.initial_state,
            final_states=self.final_states,
        )

    def to_dfa(self, rename: bool = False):
        """Convertit l'automate en DFA complet (n° 52).

        Un NFA est déterminisé par la construction des sous-ensembles. Un DFA
        est renvoyé tel quel, sauf avec `rename=True`.

        Parameters
        ----------
        rename : si True, on complète le DFA, on garde les états accessibles
            et on les renomme q0, q1, ... (utile pour l'affichage).

        Raises
        ------
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        O(2^|Q| · |Σ|) dans le pire cas pour un NFA.

        Exemple
        -------
        >>> sorted(nfa.to_dfa(rename=True).states)
        ['q0', 'q1']
        """
        self._ext_require_dfa_or_nfa("to_dfa")
        dfa = self.determinize()
        if rename:
            dfa = _canonical_dfa(dfa.complete())
        return dfa

    def brzozowski_minimize(self):
        """Minimise par l'algorithme de Brzozowski (n° 50).

        On détermine deux fois l'automate miroir : miroir, déterminisation,
        miroir, déterminisation. Le résultat est le DFA minimal complet du
        même langage, avec les états renommés q0, q1, ... : il est identique
        à celui de `minimize()`.

        Raises
        ------
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        O(2^|Q| · |Σ|) dans le pire cas (en pratique, souvent bien moins).

        Exemple
        -------
        >>> len(nfa.brzozowski_minimize().states)
        2
        """
        self._ext_require_dfa_or_nfa("brzozowski_minimize")
        return _canonical_dfa(_reverse_determinized(_reverse_determinized(self)))