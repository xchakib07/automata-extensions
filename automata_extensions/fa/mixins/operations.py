"""Opérations sur les langages : ensembles, concaténation, étoile, quotients."""

from automata.fa.dfa import DFA


class OperationsMixin:
    """Mixin regroupant les opérations qui construisent un nouvel automate.

    S'appuie sur `RelationsMixin` (produit cartésien), `ConversionMixin`
    (reconstruction et `reverse`) et `SimulationMixin` (trace d'un mot).
    Les noms commencent par `language_` quand la bibliothèque possède déjà
    une méthode proche (`union`, `intersection`, ...) : on évite ainsi de la
    masquer. Les opérations ne modifient jamais les automates de départ.

    Exemple commun aux méthodes de cette classe ::

        >>> from automata_extensions.fa import ExtendedDFA, ExtendedNFA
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
        >>> ab = ExtendedNFA(
        ...     states={"q0", "q1", "q2"},
        ...     input_symbols={"a", "b"},
        ...     transitions={"q0": {"a": {"q1"}}, "q1": {"b": {"q2"}}},
        ...     initial_state="q0",
        ...     final_states={"q2"},
        ... )

    `even_a` reconnaît les mots qui ont un nombre pair de « a » ;
    `ab` reconnaît le seul mot « ab ».
    """

    __slots__ = ()

    def _ext_check_operand(self, other, operation: str) -> None:
        """Vérifie que `other` est un automate étendu (DFA ou NFA)."""
        if not hasattr(other, "_ext_edges"):
            raise TypeError(
                f"{operation} attend un automate étendu "
                "(ExtendedDFA ou ExtendedNFA)"
            )
        other._ext_require_dfa_or_nfa(operation)

    # ------------------------------------------------------------------
    # Union, intersection, différence (n° 42, 43, 44)
    # ------------------------------------------------------------------

    def language_union(self, other):
        """Calcule un automate de l'union des deux langages (n° 42).

        Construction par produit cartésien : un couple est final si l'un de
        ses états est final. Les alphabets doivent être égaux.

        Returns
        -------
        ExtendedDFA complet dont les états sont des couples.

        Raises
        ------
        ValueError
            Si les alphabets sont différents.

        Complexité
        ----------
        O(|Q1| · |Q2| · |Σ|).

        Exemple
        -------
        >>> even_a.language_union(ab).accepts_input("ab")
        True
        """
        return self.product(
            other, lambda in_first, in_second: in_first or in_second
        )

    def language_intersection(self, other):
        """Calcule un automate de l'intersection des deux langages (n° 43).

        Construction par produit cartésien : un couple est final si ses deux
        états sont finaux. Les alphabets doivent être égaux.

        Returns
        -------
        ExtendedDFA complet dont les états sont des couples.

        Raises
        ------
        ValueError
            Si les alphabets sont différents.

        Complexité
        ----------
        O(|Q1| · |Q2| · |Σ|).

        Exemple
        -------
        >>> even_a.language_intersection(ab).accepts_input("ab")
        False
        """
        return self.product(other)

    def language_difference(self, other):
        """Calcule un automate de la différence L(self) \\ L(other) (n° 44).

        C'est l'intersection avec le complément de `other`, obtenue en un
        seul produit : un couple est final si le premier état est final et
        le second ne l'est pas. Les alphabets doivent être égaux.

        Returns
        -------
        ExtendedDFA complet dont les états sont des couples.

        Raises
        ------
        ValueError
            Si les alphabets sont différents.

        Complexité
        ----------
        O(|Q1| · |Q2| · |Σ|).

        Exemple
        -------
        >>> even_a.language_difference(ab).accepts_input("aa")
        True
        """
        return self.product(
            other, lambda in_first, in_second: in_first and not in_second
        )

    # ------------------------------------------------------------------
    # Concaténation et étoile (n° 45 et 46)
    # ------------------------------------------------------------------

    def concatenation(self, other):
        """Calcule un automate de la concaténation L(self) · L(other) (n° 45).

        Les états des deux automates sont étiquetés (0, état) et (1, état)
        pour rester distincts. Chaque état final du premier est relié à
        l'état initial du second par une ε-transition, et seuls les états
        finaux du second restent finaux. Les alphabets peuvent différer : le
        résultat utilise leur réunion.

        Returns
        -------
        ExtendedNFA avec ε-transitions.

        Complexité
        ----------
        O(|Q1| + |Q2| + |E1| + |E2|).

        Exemple
        -------
        >>> ab.concatenation(ab).accepts_input("abab")
        True
        >>> ab.concatenation(ab).accepts_input("ab")
        False
        """
        self._ext_require_dfa_or_nfa("concatenation")
        self._ext_check_operand(other, "concatenation")
        from ..nfa import ExtendedNFA

        edges = [
            ((0, source), symbol, (0, target))
            for source, symbol, target in self._ext_edges()
        ]
        edges.extend(
            ((1, source), symbol, (1, target))
            for source, symbol, target in other._ext_edges()
        )
        edges.extend(
            ((0, final), "", (1, other.initial_state))
            for final in self.final_states
        )
        states = {(0, state) for state in self.states}
        states |= {(1, state) for state in other.states}
        return ExtendedNFA(
            states=states,
            input_symbols=self.input_symbols | other.input_symbols,
            transitions=self._ext_pack(states, edges, False),
            initial_state=(0, self.initial_state),
            final_states={(1, final) for final in other.final_states},
        )

    def star(self):
        """Calcule un automate de l'étoile de Kleene L(self)* (n° 46).

        On ajoute un nouvel état, à la fois initial et final : il accepte le
        mot vide, et une ε-transition le relie à l'ancien état initial. Chaque
        ancien état final est relié à ce nouvel état par une ε-transition,
        ce qui permet de recommencer un mot. Le nouvel état s'appelle « init »
        (ou « init_1 », ... si le nom est déjà pris).

        Returns
        -------
        ExtendedNFA avec ε-transitions.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> ab.star().accepts_input("abab")
        True
        >>> ab.star().accepts_input("aba")
        False
        """
        self._ext_require_dfa_or_nfa("star")
        from ..nfa import ExtendedNFA

        start = self._ext_fresh_state("init")
        edges = list(self._ext_edges())
        edges.append((start, "", self.initial_state))
        edges.extend((final, "", start) for final in self.final_states)
        states = self.states | {start}
        return ExtendedNFA(
            states=states,
            input_symbols=self.input_symbols,
            transitions=self._ext_pack(states, edges, False),
            initial_state=start,
            final_states={start},
        )

    # ------------------------------------------------------------------
    # Quotients par un mot (n° 47 et 48)
    # ------------------------------------------------------------------

    def quotient_left(self, word):
        """Calcule le quotient à gauche u⁻¹L = {v | uv ∈ L} (n° 47).

        On lit le mot `u` : les états atteints deviennent les nouveaux états
        de départ. Pour un DFA, le résultat est un DFA qui garde tous les
        états de départ (certains peuvent devenir inaccessibles : utiliser
        `trim()` pour les enlever) ; si le mot bloque l'automate, le langage
        est vide. Pour un NFA, un nouvel état initial « init » est relié par
        des ε-transitions aux états atteints.

        Parameters
        ----------
        word : mot `u` (une chaîne ou une suite de symboles).

        Raises
        ------
        ValueError
            Si le mot contient un symbole inconnu.

        Complexité
        ----------
        O(|u| · (|Q| + |E|) + |Q| + |E|).

        Exemple
        -------
        >>> even_a.quotient_left("a").accepts_input("a")
        True
        """
        self._ext_require_dfa_or_nfa("quotient_left")
        reached = self.trace(word)[-1]
        edges = list(self._ext_edges())
        if isinstance(self, DFA):
            if not reached:
                return self._ext_rebuild(
                    frozenset({self.initial_state}),
                    (),
                    self.initial_state,
                    frozenset(),
                )
            (start,) = reached
            return self._ext_rebuild(
                self.states, edges, start, self.final_states
            )
        start = self._ext_fresh_state("init")
        edges.extend((start, "", state) for state in reached)
        return self._ext_rebuild(
            self.states | {start}, edges, start, self.final_states
        )

    def quotient_right(self, word):
        """Calcule le quotient à droite Lu⁻¹ = {v | vu ∈ L} (n° 48).

        Construction duale : le quotient à droite de L par `u` est le miroir
        du quotient à gauche, par le mot renversé, du miroir de L. On renverse
        donc l'automate, on calcule le quotient à gauche par le mot renversé,
        puis on renverse à nouveau.

        Parameters
        ----------
        word : mot `u` (une chaîne ou une suite de symboles).

        Returns
        -------
        ExtendedNFA (utiliser `determinize()` pour obtenir un DFA).

        Raises
        ------
        ValueError
            Si le mot contient un symbole inconnu.

        Complexité
        ----------
        O(|u| · (|Q| + |E|) + |Q| + |E|).

        Exemple
        -------
        >>> ab.quotient_right("b").accepts_input("a")
        True
        """
        self._ext_require_dfa_or_nfa("quotient_right")
        reversed_word = tuple(word)[::-1]
        return self.reverse().quotient_left(reversed_word).reverse()