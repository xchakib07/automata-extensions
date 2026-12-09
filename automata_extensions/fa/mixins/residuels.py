"""Classes de Myhill-Nerode et automate des quotients (résiduels)."""

from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class NerodeClass:
    """Classe de l'équivalence de Myhill-Nerode d'un langage.

    Deux mots u et v sont équivalents quand ils ont le même quotient à
    gauche : u⁻¹L = v⁻¹L. Autrement dit, u·w et v·w sont dans L pour les mêmes
    mots w.

    Attributes
    ----------
    representative : le plus petit mot de la classe (le plus court, puis par
        ordre alphabétique) ; "" pour le mot vide.
    is_final : True si les mots de la classe appartiennent au langage.
    """

    representative: str
    is_final: bool


class ResidualMixin:
    """Mixin regroupant les classes de Myhill-Nerode et l'automate résiduel.

    S'appuie sur `MinimisationMixin` : les classes de Myhill-Nerode du langage
    sont en bijection avec les états du DFA minimal complet. Fonctionne pour
    les DFA et les NFA, pas pour les GNFA.
    """

    __slots__ = ()

    def _ext_residual_data(self):
        """Renvoie le DFA minimal et le plus petit mot menant à chaque état."""
        minimal = self.minimize()
        symbols = sorted(minimal.input_symbols, key=str)
        shortest = {minimal.initial_state: ""}
        queue = deque([minimal.initial_state])
        while queue:
            state = queue.popleft()
            for symbol in symbols:
                target = minimal.transitions[state][symbol]
                if target not in shortest:
                    shortest[target] = shortest[state] + str(symbol)
                    queue.append(target)
        return minimal, shortest

    # ------------------------------------------------------------------
    # Classes de Myhill-Nerode (n° 59)
    # ------------------------------------------------------------------

    def nerode_classes(self) -> tuple:
        """Calcule les classes de Myhill-Nerode du langage (n° 59).

        Chaque classe correspond à un quotient à gauche u⁻¹L distinct. Leur
        nombre est fini pour un langage régulier : c'est le nombre d'états du
        DFA minimal. Chaque classe est donnée par son plus petit mot.

        Returns
        -------
        tuple
            Tuple de `NerodeClass`, triées par représentant (le plus court
            d'abord, puis par ordre alphabétique).

        Raises
        ------
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        Celle de la minimisation.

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
        >>> [(c.representative, c.is_final) for c in dfa.nerode_classes()]
        [('', True), ('a', False)]
        """
        minimal, shortest = self._ext_residual_data()
        classes = [
            NerodeClass(word, state in minimal.final_states)
            for state, word in shortest.items()
        ]
        return tuple(
            sorted(classes, key=lambda c: (len(c.representative), c.representative))
        )

    def nerode_index(self) -> int:
        """Renvoie le nombre de classes de Myhill-Nerode (l'indice du langage).

        Complexité
        ----------
        Celle de la minimisation.

        Exemple
        -------
        >>> from automata_extensions.regex import parse
        >>> parse("(a|b)*abb").to_nfa().nerode_index()
        5
        """
        return len(self.nerode_classes())

    def nerode_class_of(self, word) -> NerodeClass:
        """Renvoie la classe de Myhill-Nerode d'un mot.

        Raises
        ------
        ValueError
            Si le mot contient un symbole inconnu.

        Complexité
        ----------
        Celle de la minimisation, plus O(|w|).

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
        >>> dfa.nerode_class_of("bab").representative
        'a'
        """
        minimal, shortest = self._ext_residual_data()
        state = minimal.initial_state
        for symbol in word:
            if symbol not in minimal.input_symbols:
                raise ValueError(f"symbole inconnu : {symbol!r}")
            state = minimal.transitions[state][symbol]
        return NerodeClass(shortest[state], state in minimal.final_states)

    def nerode_equivalent(self, first, second) -> bool:
        """Teste si deux mots sont équivalents pour Myhill-Nerode.

        Ils le sont quand u⁻¹L = v⁻¹L, c'est-à-dire quand ils sont dans la
        même classe.

        Complexité
        ----------
        Celle de la minimisation, plus O(|u| + |v|).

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
        >>> dfa.nerode_equivalent("aa", "b")
        True
        >>> dfa.nerode_equivalent("", "a")
        False
        """
        return self.nerode_class_of(first) == self.nerode_class_of(second)

    # ------------------------------------------------------------------
    # Automate résiduel (n° 60)
    # ------------------------------------------------------------------

    def residual_automaton(self):
        """Construit l'automate des quotients à gauche (n° 60).

        Ses états sont les quotients u⁻¹L, nommés par le plus petit mot u qui
        y mène (« ε » pour le mot vide). La transition de u⁻¹L par la lettre a
        mène à (ua)⁻¹L. L'état initial est L lui-même, et les états finaux
        sont les quotients qui contiennent le mot vide. C'est le DFA minimal
        complet : un quotient vide (∅) apparaît comme état puits si certains
        mots ne peuvent être préfixes d'aucun mot du langage.

        Returns
        -------
        ExtendedDFA minimal et complet dont les états sont des mots.

        Raises
        ------
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        Celle de la minimisation.

        Exemple
        -------
        >>> from automata_extensions.regex import parse
        >>> nfa = parse("ab").to_nfa(alphabet={"a", "b"})
        >>> sorted(nfa.residual_automaton().states)
        ['a', 'ab', 'b', 'ε']
        """
        from ..dfa import ExtendedDFA

        minimal, shortest = self._ext_residual_data()
        name = {state: word or "ε" for state, word in shortest.items()}
        transitions = {
            name[state]: {
                symbol: name[target]
                for symbol, target in minimal.transitions[state].items()
            }
            for state in minimal.states
        }
        return ExtendedDFA(
            states=set(name.values()),
            input_symbols=minimal.input_symbols,
            transitions=transitions,
            initial_state=name[minimal.initial_state],
            final_states={name[state] for state in minimal.final_states},
        )