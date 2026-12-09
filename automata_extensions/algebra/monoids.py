"""Monoïde syntaxique d'un langage régulier."""

from dataclasses import dataclass
from typing import FrozenSet, Tuple


@dataclass(frozen=True)
class MonoidElement:
    """Un élément du monoïde : une classe de mots qui agissent de la même façon.

    Attributes
    ----------
    word : le plus petit mot de la classe (le plus court, puis par ordre
        alphabétique) ; "" pour le mot vide.
    transformation : transformation des états du DFA : la case i contient
        l'indice de l'état atteint en lisant le mot depuis l'état d'indice i.
    """

    word: str
    transformation: Tuple[int, ...]


@dataclass(frozen=True)
class SyntacticMonoid:
    """Monoïde des transformations induites par les mots sur un DFA complet.

    Pour le DFA minimal d'un langage, c'est le monoïde syntaxique du langage.
    Chaque élément est une classe de mots ; le produit de deux éléments est la
    classe du mot obtenu en concaténant deux mots représentants. L'élément
    d'indice 0 est toujours l'élément neutre (la classe du mot vide).

    Attributes
    ----------
    elements : les éléments, dans l'ordre de découverte (mots courts d'abord).
    table : table de multiplication, `table[i][j]` est l'indice du produit
        de l'élément i par l'élément j.
    accepting : indices des éléments dont les mots appartiennent au langage.
    generators : couples (symbole, indice de l'élément du symbole).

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
    >>> monoid = dfa.syntactic_monoid()
    >>> len(monoid)
    2
    >>> monoid.table
    ((0, 1), (1, 0))
    """

    elements: Tuple[MonoidElement, ...]
    table: Tuple[Tuple[int, ...], ...]
    accepting: FrozenSet[int]
    generators: Tuple[Tuple[str, int], ...]

    def __len__(self) -> int:
        """Renvoie le nombre d'éléments du monoïde."""
        return len(self.elements)

    def multiply(self, first: int, second: int) -> int:
        """Renvoie l'indice du produit des éléments `first` et `second`.

        Complexité
        ----------
        O(1).

        Exemple
        -------
        >>> from automata_extensions.regex import parse
        >>> monoid = parse("(ab)*").to_nfa(alphabet={"a", "b"}).syntactic_monoid()
        >>> monoid.multiply(0, 1) == 1
        True
        """
        return self.table[first][second]

    def index_of(self, word) -> int:
        """Renvoie l'indice de l'élément qui contient le mot.

        Raises
        ------
        ValueError
            Si le mot contient un symbole inconnu.

        Complexité
        ----------
        O(|w|).

        Exemple
        -------
        >>> from automata_extensions.regex import parse
        >>> monoid = parse("(ab)*").to_nfa(alphabet={"a", "b"}).syntactic_monoid()
        >>> monoid.index_of("abab") == monoid.index_of("ab")
        True
        """
        lookup = dict(self.generators)
        current = 0
        for symbol in word:
            if symbol not in lookup:
                raise ValueError(f"symbole inconnu : {symbol!r}")
            current = self.table[current][lookup[symbol]]
        return current

    def is_commutative(self) -> bool:
        """Teste si le produit est commutatif (x·y = y·x pour tous x et y).

        Complexité
        ----------
        O(n^2), où n est le nombre d'éléments.

        Exemple
        -------
        >>> from automata_extensions.regex import parse
        >>> monoid = parse("(ab)*").to_nfa(alphabet={"a", "b"}).syntactic_monoid()
        >>> monoid.is_commutative()
        False
        """
        size = len(self.elements)
        return all(
            self.table[i][j] == self.table[j][i]
            for i in range(size)
            for j in range(i + 1, size)
        )

    def idempotents(self) -> Tuple[int, ...]:
        """Renvoie les indices des éléments idempotents (x·x = x).

        Complexité
        ----------
        O(n).

        Exemple
        -------
        >>> from automata_extensions.regex import parse
        >>> monoid = parse("(ab)*").to_nfa(alphabet={"a", "b"}).syntactic_monoid()
        >>> len(monoid.idempotents())
        4
        """
        return tuple(
            index for index in range(len(self.elements))
            if self.table[index][index] == index
        )

    def is_aperiodic(self) -> bool:
        """Teste si le monoïde est apériodique.

        Il l'est si, pour chaque élément x, la suite des puissances x, x², x³,
        ... finit par devenir constante (x^n = x^(n+1) à partir d'un rang).
        D'après le théorème de Schützenberger, le langage est alors sans étoile.

        Complexité
        ----------
        O(n^2), où n est le nombre d'éléments.

        Exemple
        -------
        >>> from automata_extensions.regex import parse
        >>> monoid = parse("(ab)*").to_nfa(alphabet={"a", "b"}).syntactic_monoid()
        >>> monoid.is_aperiodic()
        True
        """
        for element in range(len(self.elements)):
            powers = [element]
            current = self.table[element][element]
            while current not in powers:
                powers.append(current)
                current = self.table[current][element]
            if len(powers) - powers.index(current) != 1:
                return False
        return True

    def to_text(self) -> str:
        """Écrit la table de multiplication, avec les mots représentants.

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
        >>> print(dfa.syntactic_monoid().to_text())
          | ε a
        ε | ε a
        a | a ε
        <BLANKLINE>
        """
        names = [element.word or "ε" for element in self.elements]
        width = max(len(name) for name in names)
        lines = [
            " " * width + " | " + " ".join(name.ljust(width) for name in names)
        ]
        for i, name in enumerate(names):
            row = " ".join(
                names[self.table[i][j]].ljust(width) for j in range(len(names))
            )
            lines.append(f"{name.ljust(width)} | {row}")
        return "\n".join(lines) + "\n"