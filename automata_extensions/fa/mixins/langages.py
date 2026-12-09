"""Propriétés du langage reconnu : préfixe-clos, ..."""

from automata.fa.dfa import DFA


class LangageMixin:
    """Mixin regroupant les propriétés et opérations sur le langage reconnu.

    S'appuie sur `AnalyseMixin` (états utiles), `ConversionMixin` (émondage)
    et `SimulationMixin` (déterminisation d'un NFA).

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

    Ce DFA reconnaît les mots qui ont un nombre pair de « a ».
    """

    __slots__ = ()

    def is_prefix_closed(self) -> bool:
        """Teste si le langage est préfixe-clos.

        Un langage est préfixe-clos si tous les préfixes de chacun de ses mots
        lui appartiennent. Pour un DFA, c'est le cas quand tous les états
        utiles (accessibles et coaccessibles) sont finaux. Un NFA est d'abord
        déterminisé, car un NFA peut avoir un état utile non final sans que le
        langage cesse d'être préfixe-clos. Le langage vide est préfixe-clos.

        Raises
        ------
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        DFA : O(|Q| + |E|). NFA : exponentielle dans le pire cas
        (déterminisation).

        Exemple
        -------
        >>> even_a.is_prefix_closed()
        False
        """
        self._ext_require_dfa_or_nfa("is_prefix_closed")
        dfa = self if isinstance(self, DFA) else self.determinize()
        return dfa.useful_states() <= dfa.final_states

    def largest_prefix_closed_sublanguage(self):
        """Calcule un automate du plus grand sous-langage préfixe-clos.

        C'est l'ensemble des mots dont **tous** les préfixes appartiennent au
        langage. Sur un DFA, on supprime les états non finaux (et donc les
        transitions qui y mènent), puis on émonde. Si l'état initial n'est pas
        final, le résultat est le langage vide.

        Returns
        -------
        Un DFA (éventuellement partiel), préfixe-clos, dont tous les états
        sont finaux.

        Raises
        ------
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        DFA : O(|Q| + |E|). NFA : exponentielle dans le pire cas
        (déterminisation).

        Exemple
        -------
        >>> result = even_a.largest_prefix_closed_sublanguage()
        >>> result.accepts_input("bbb")
        True
        >>> result.accepts_input("aa")
        False
        """
        self._ext_require_dfa_or_nfa("largest_prefix_closed_sublanguage")
        dfa = self if isinstance(self, DFA) else self.determinize()
        if dfa.initial_state not in dfa.final_states:
            return dfa._ext_rebuild(
                frozenset({dfa.initial_state}),
                (),
                dfa.initial_state,
                frozenset(),
            )
        return dfa.induced_subautomaton(dfa.final_states).trim()