"""Transformations d'automates finis : émondage, complétion, complément, ..."""

from collections.abc import Hashable, Iterable

from automata.fa.dfa import DFA
from automata.fa.gnfa import GNFA


class ConversionMixin:
    """Mixin regroupant les transformations et conversions d'automates.

    Chaque transformation renvoie un **nouvel** automate : `self` n'est
    jamais modifié. Ces méthodes s'appuient sur `AnalyseMixin` (états utiles)
    et fonctionnent pour les DFA et les NFA, pas pour les GNFA.

    Exemple commun aux méthodes de cette classe ::

        >>> from automata_extensions.fa import ExtendedDFA
        >>> dfa = ExtendedDFA(
        ...     states={"q0", "q1", "q2", "q3"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "q0": {"a": "q1"},
        ...         "q1": {"b": "q2"},
        ...         "q2": {},
        ...         "q3": {"a": "q3"},
        ...     },
        ...     initial_state="q0",
        ...     final_states={"q2"},
        ...     allow_partial=True,
        ... )

    Ce DFA (partiel) reconnaît le seul mot « ab ».
    """

    __slots__ = ()

    # ------------------------------------------------------------------
    # Outils internes
    # ------------------------------------------------------------------

    def _ext_require_dfa_or_nfa(self, operation: str) -> None:
        """Lève TypeError si l'automate est un GNFA."""
        if isinstance(self, GNFA):
            raise TypeError(f"{operation} n'est pas défini pour un GNFA")

    def _ext_edges(self) -> tuple:
        """Renvoie toutes les transitions sous forme (source, symbole, cible)."""
        edges = []
        for source in self.states:
            for symbol, target in self.transitions.get(source, {}).items():
                if isinstance(self, DFA):
                    edges.append((source, symbol, target))
                else:
                    edges.extend((source, symbol, t) for t in target)
        return tuple(edges)

    def _ext_fresh_state(self, base: str) -> str:
        """Renvoie un nom d'état absent de l'automate (base, base_1, ...)."""
        candidate = base
        index = 0
        while candidate in self.states:
            index += 1
            candidate = f"{base}_{index}"
        return candidate

    @staticmethod
    def _ext_pack(states, edges, deterministic: bool) -> dict:
        """Regroupe une liste de transitions au format attendu par la lib."""
        if deterministic:
            packed = {state: {} for state in states}
            for source, symbol, target in edges:
                packed[source][symbol] = target
            return packed
        packed = {state: {} for state in (states or ())}
        for source, symbol, target in edges:
            packed.setdefault(source, {}).setdefault(symbol, set()).add(target)
        return packed

    def _ext_rebuild(self, states, edges, initial_state, final_states):
        """Construit un automate du même type que `self` (DFA partiel permis)."""
        if isinstance(self, DFA):
            return self.__class__(
                states=states,
                input_symbols=self.input_symbols,
                transitions=self._ext_pack(states, edges, True),
                initial_state=initial_state,
                final_states=final_states,
                allow_partial=True,
            )
        return self.__class__(
            states=states,
            input_symbols=self.input_symbols,
            transitions=self._ext_pack(states, edges, False),
            initial_state=initial_state,
            final_states=final_states,
        )

    # ------------------------------------------------------------------
    # Sous-automate et émondage (n° 19 et 8)
    # ------------------------------------------------------------------

    def induced_subautomaton(self, states: Iterable[Hashable]):
        """Extrait le sous-automate induit par un ensemble d'états.

        On garde les états demandés et les seules transitions dont la source
        et la cible sont gardées. L'état initial doit être conservé.

        Parameters
        ----------
        states : états à conserver.

        Returns
        -------
        Nouvel automate du même type que `self` (un DFA peut devenir partiel).

        Raises
        ------
        ValueError
            Si un état est inconnu ou si l'état initial est absent.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> sub = dfa.induced_subautomaton({"q0", "q1"})
        >>> sorted(sub.states)
        ['q0', 'q1']
        >>> sub.final_states
        frozenset()
        """
        self._ext_require_dfa_or_nfa("induced_subautomaton")
        kept = frozenset(states)
        unknown = kept - self.states
        if unknown:
            raise ValueError(f"états inconnus : {sorted(map(repr, unknown))}")
        if self.initial_state not in kept:
            raise ValueError("l'état initial doit appartenir au sous-automate")
        edges = [
            edge for edge in self._ext_edges()
            if edge[0] in kept and edge[2] in kept
        ]
        return self._ext_rebuild(
            kept, edges, self.initial_state, self.final_states & kept
        )

    def trim(self):
        """Émonde l'automate : supprime les états qui ne sont pas utiles.

        Un état est utile s'il est accessible et coaccessible. Si le langage
        est vide, on garde seulement l'état initial, sans transition ni état
        final (un automate doit toujours avoir un état initial).

        Returns
        -------
        Nouvel automate émondé, qui reconnaît le même langage.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> sorted(dfa.trim().states)
        ['q0', 'q1', 'q2']
        """
        self._ext_require_dfa_or_nfa("trim")
        useful = self.useful_states()
        if self.initial_state not in useful:
            return self._ext_rebuild(
                frozenset({self.initial_state}), (), self.initial_state,
                frozenset()
            )
        return self.induced_subautomaton(useful)

    # ------------------------------------------------------------------
    # Complétion et complément (n° 20, 21, 22, 38)
    # ------------------------------------------------------------------

    def is_complete(self) -> bool:
        """Teste si chaque état a une transition pour chaque symbole.

        Complexité
        ----------
        O(|Q| · |Σ|).

        Exemple
        -------
        >>> dfa.is_complete()
        False
        """
        self._ext_require_dfa_or_nfa("is_complete")
        for state in self.states:
            arrows = self.transitions.get(state, {})
            for symbol in self.input_symbols:
                if isinstance(self, DFA):
                    if symbol not in arrows:
                        return False
                elif not arrows.get(symbol):
                    return False
        return True

    def complete(self):
        """Complète l'automate avec un état puits.

        Toute transition manquante est redirigée vers un nouvel état « puits »
        qui boucle sur lui-même. Si l'automate est déjà complet, il est
        renvoyé tel quel (il est immuable, donc sans risque).

        Returns
        -------
        Automate complet qui reconnaît le même langage.

        Complexité
        ----------
        O(|Q| · |Σ|).

        Exemple
        -------
        >>> total = dfa.complete()
        >>> total.is_complete()
        True
        >>> sorted(total.states)
        ['puits', 'q0', 'q1', 'q2', 'q3']
        """
        self._ext_require_dfa_or_nfa("complete")
        if self.is_complete():
            return self
        sink = self._ext_fresh_state("puits")
        all_states = self.states | {sink}
        edges = list(self._ext_edges())
        existing = {(source, symbol) for source, symbol, _ in edges}
        for state in all_states:
            for symbol in self.input_symbols:
                if (state, symbol) not in existing:
                    edges.append((state, symbol, sink))
        return self._ext_rebuild(
            all_states, edges, self.initial_state, self.final_states
        )

    def complement(self):
        """Calcule un automate reconnaissant le langage complémentaire.

        On complète d'abord l'automate (oubli classique !), puis on échange
        états finaux et non finaux. Un NFA est d'abord déterminisé, avec la
        construction des sous-ensembles de la bibliothèque.

        Returns
        -------
        ExtendedDFA complet reconnaissant Σ* \\ L.

        Complexité
        ----------
        DFA : O(|Q| · |Σ|). NFA : O(2^|Q| · |Σ|) dans le pire cas.

        Exemple
        -------
        >>> dfa.complement().accepts_input("ab")
        False
        >>> dfa.complement().accepts_input("a")
        True
        """
        self._ext_require_dfa_or_nfa("complement")
        if isinstance(self, DFA):
            total = self.complete()
            return total.__class__(
                states=total.states,
                input_symbols=total.input_symbols,
                transitions=total.transitions,
                initial_state=total.initial_state,
                final_states=total.states - total.final_states,
            )
        from ..dfa import ExtendedDFA

        determinized = ExtendedDFA.from_nfa(
            self, retain_names=True, minify=False
        )
        return determinized.complement()

    def is_universal(self) -> bool:
        """Teste si le langage est universel (il contient tous les mots).

        On calcule le complément, puis on teste s'il est vide. L'universalité
        est relative à l'alphabet de l'automate.

        Complexité
        ----------
        DFA : O(|Q| · |Σ|). NFA : O(2^|Q| · |Σ|) dans le pire cas.

        Exemple
        -------
        >>> dfa.is_universal()
        False
        """
        self._ext_require_dfa_or_nfa("is_universal")
        return self.complement().is_empty()

    # ------------------------------------------------------------------
    # Déterminisme et renversement (n° 33 et 36)
    # ------------------------------------------------------------------

    def is_deterministic(self) -> bool:
        """Teste si l'automate est déterministe.

        Un DFA l'est toujours. Un NFA l'est s'il n'a aucune ε-transition et
        au plus une cible pour chaque couple (état, symbole).

        Complexité
        ----------
        O(|E|).

        Exemple
        -------
        >>> dfa.is_deterministic()
        True
        """
        self._ext_require_dfa_or_nfa("is_deterministic")
        if isinstance(self, DFA):
            return True
        for arrows in self.transitions.values():
            for symbol, targets in arrows.items():
                if len(targets) > 1 or (symbol == "" and targets):
                    return False
        return True

    def reverse(self):
        """Calcule l'automate miroir (langage des mots lus à l'envers).

        On inverse chaque transition. Comme il peut y avoir plusieurs états
        finaux, on ajoute un nouvel état initial « init » relié par des
        ε-transitions aux anciens états finaux ; l'ancien état initial devient
        l'unique état final.

        Returns
        -------
        ExtendedNFA reconnaissant le miroir du langage.

        Complexité
        ----------
        O(|Q| + |E|).

        Exemple
        -------
        >>> dfa.reverse().accepts_input("ba")
        True
        >>> dfa.reverse().accepts_input("ab")
        False
        """
        self._ext_require_dfa_or_nfa("reverse")
        from ..nfa import ExtendedNFA

        start = self._ext_fresh_state("init")
        edges = [
            (target, symbol, source)
            for source, symbol, target in self._ext_edges()
        ]
        edges.extend((start, "", final) for final in self.final_states)
        return ExtendedNFA(
            states=self.states | {start},
            input_symbols=self.input_symbols,
            transitions=self._ext_pack(self.states | {start}, edges, False),
            initial_state=start,
            final_states={self.initial_state},
        )