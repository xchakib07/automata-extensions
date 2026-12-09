"""Conversion d'un automate fini en grammaire régulière."""

from .visualisation import _label, _sort_key


class GrammaireMixin:
    """Mixin regroupant le passage d'un automate vers une grammaire.

    S'appuie sur `ConversionMixin`, `SimulationMixin` (suppression des
    ε-transitions) et sur le package `automata_extensions.grammar`. Ne
    fonctionne pas sur un GNFA.
    """

    __slots__ = ()

    def _ext_variable_names(self) -> dict:
        """Choisit un nom de non-terminal pour chaque état.

        On garde l'étiquette de l'état quand elle convient (unique, sans
        espace, différente d'un symbole de l'alphabet et de « ε », « | »,
        « -> »). Sinon, on renomme les états X0, X1, ... dans un ordre stable.
        """
        states = sorted(self.states, key=_sort_key)
        names = {state: _label(state) for state in states}
        values = list(names.values())
        invalid = (
            len(set(values)) != len(values)
            or any(
                not name
                or any(char.isspace() for char in name)
                or name in ("ε", "|", "->")
                for name in values
            )
            or bool(set(values) & set(self.input_symbols))
        )
        if invalid:
            names = {state: f"X{index}" for index, state in enumerate(states)}
        return names

    def to_grammar(self):
        """Convertit l'automate en grammaire régulière linéaire à droite (n° 55).

        Chaque état devient un non-terminal. Chaque transition p --a--> q
        devient la règle `P -> a Q`, et chaque état final F donne `F -> ε`.
        L'axiome est le non-terminal de l'état initial. Les ε-transitions d'un
        NFA sont d'abord supprimées. Les noms des états servent de noms de
        non-terminaux quand ils conviennent ; sinon les états sont renommés
        X0, X1, ...

        Returns
        -------
        RegularGrammar qui engendre le langage de l'automate.

        Raises
        ------
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        O(|Q| + |E|).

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
        >>> print(dfa.to_grammar())
        e -> ε | a o | b e
        o -> a e | b o
        """
        self._ext_require_dfa_or_nfa("to_grammar")
        from ...grammar import RegularGrammar

        automaton = self.remove_epsilon()
        names = automaton._ext_variable_names()
        rules = {
            (names[source], (symbol, names[target]))
            for source, symbol, target in automaton._ext_edges()
        }
        rules |= {(names[final], ()) for final in automaton.final_states}
        return RegularGrammar(
            variables=frozenset(names.values()),
            terminals=frozenset(automaton.input_symbols),
            rules=frozenset(rules),
            start=names[automaton.initial_state],
        )