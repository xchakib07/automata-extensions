"""Expressions rationnelles : arbre syntaxique, dérivées de Brzozowski, Thompson."""

from collections import deque
from dataclasses import dataclass
from itertools import count
from typing import FrozenSet, Iterable, Optional, Tuple

_SPECIAL = frozenset("|*+?()\\")
_NAMED = ("ε", "∅")


class Regex:
    """Expression rationnelle immuable : classe de base de l'arbre syntaxique.

    Les sous-classes sont `Empty` (∅), `Epsilon` (ε), `Symbol`, `Union`,
    `Concat` et `Star`. On construit une expression avec `parse(...)` ou avec
    `make_union`, `make_concat` et `make_star`, qui la mettent toujours sous
    forme normale : l'union est aplatie, triée et sans doublon, la
    concaténation est aplatie, ∅ absorbe, ε disparaît et l'étoile d'une étoile
    est simplifiée. Deux expressions équivalentes par ces règles sont donc
    égales (==), ce qui garantit que l'ensemble des dérivées est fini.
    """

    def nullable(self) -> bool:
        """Teste si le mot vide appartient au langage de l'expression."""
        raise NotImplementedError

    def derivative(self, symbol: str) -> "Regex":
        """Calcule la dérivée de Brzozowski par un symbole."""
        raise NotImplementedError

    def symbols(self) -> FrozenSet[str]:
        """Renvoie l'ensemble des symboles qui apparaissent dans l'expression."""
        raise NotImplementedError

    def __repr__(self) -> str:
        return f"Regex({str(self)!r})"

    @staticmethod
    def parse(text: str) -> "Regex":
        """Lit une expression rationnelle (voir la fonction `parse`)."""
        return parse(text)

    # ------------------------------------------------------------------
    # Dérivées et reconnaissance (n° 49)
    # ------------------------------------------------------------------

    def derivative_word(self, word: Iterable[str]) -> "Regex":
        """Calcule la dérivée par un mot : on dérive lettre après lettre.

        Exemple
        -------
        >>> from automata_extensions.regex import parse
        >>> str(parse("abc").derivative_word("ab"))
        'c'
        """
        result = self
        for symbol in word:
            result = result.derivative(symbol)
        return result

    def matches(self, word: Iterable[str]) -> bool:
        """Teste si un mot appartient au langage de l'expression.

        Un mot est reconnu si sa dérivée est nullable.

        Complexité
        ----------
        Proportionnelle à la longueur du mot (et à la taille des dérivées).

        Exemple
        -------
        >>> from automata_extensions.regex import parse
        >>> parse("(a|b)*abb").matches("aabb")
        True
        >>> parse("(a|b)*abb").matches("abab")
        False
        """
        return self.derivative_word(word).nullable()

    # ------------------------------------------------------------------
    # Construction de Thompson (n° 51)
    # ------------------------------------------------------------------

    def _chosen_alphabet(self, alphabet) -> FrozenSet[str]:
        """Choisit l'alphabet : celui de l'expression, ou celui demandé."""
        own = self.symbols()
        if alphabet is None:
            return own
        chosen = frozenset(alphabet)
        missing = own - chosen
        if missing:
            raise ValueError(
                f"symboles absents de l'alphabet : {sorted(missing)}"
            )
        return chosen

    def to_nfa(self, alphabet: Optional[Iterable[str]] = None):
        """Construit un NFA avec ε-transitions par la méthode de Thompson.

        Chaque nœud de l'arbre devient un petit automate à un état de départ
        et un état d'arrivée ; l'union, la concaténation et l'étoile les
        relient par des ε-transitions. Les états sont des entiers.

        Parameters
        ----------
        alphabet : alphabet de l'automate (par défaut, les symboles de
            l'expression). Il doit contenir tous ces symboles.

        Returns
        -------
        ExtendedNFA reconnaissant le langage de l'expression.

        Raises
        ------
        ValueError
            Si un symbole de l'expression n'est pas dans l'alphabet.

        Complexité
        ----------
        O(n) états et transitions, où n est la taille de l'expression.

        Exemple
        -------
        >>> from automata_extensions.regex import parse
        >>> nfa = parse("(ab)*").to_nfa()
        >>> nfa.accepts_input("abab")
        True
        >>> nfa.accepts_input("aba")
        False
        """
        from ..fa.nfa import ExtendedNFA

        symbols = self._chosen_alphabet(alphabet)
        counter = count()
        edges = []

        def build(node):
            start, end = next(counter), next(counter)
            if isinstance(node, Epsilon):
                edges.append((start, "", end))
            elif isinstance(node, Symbol):
                edges.append((start, node.char, end))
            elif isinstance(node, Union):
                for item in node.items:
                    item_start, item_end = build(item)
                    edges.append((start, "", item_start))
                    edges.append((item_end, "", end))
            elif isinstance(node, Concat):
                previous = start
                for item in node.items:
                    item_start, item_end = build(item)
                    edges.append((previous, "", item_start))
                    previous = item_end
                edges.append((previous, "", end))
            elif isinstance(node, Star):
                inner_start, inner_end = build(node.inner)
                edges.append((start, "", inner_start))
                edges.append((inner_end, "", end))
                edges.append((start, "", end))
                edges.append((inner_end, "", inner_start))
            return start, end

        start, end = build(self)
        states = set(range(next(counter)))
        return ExtendedNFA(
            states=states,
            input_symbols=symbols,
            transitions=ExtendedNFA._ext_pack(states, edges, False),
            initial_state=start,
            final_states={end},
        )

    # ------------------------------------------------------------------
    # Automate des dérivées
    # ------------------------------------------------------------------

    def to_dfa(
        self,
        alphabet: Optional[Iterable[str]] = None,
        max_states: int = 5000,
    ):
        """Construit directement un DFA complet, avec les dérivées.

        Les états sont les expressions dérivées de l'expression de départ
        (celles qui sont égales après normalisation ne comptent qu'une fois).
        Un état est final s'il est nullable ; ∅ joue le rôle de puits.

        Parameters
        ----------
        alphabet : alphabet de l'automate (par défaut, les symboles de
            l'expression).
        max_states : garde-fou contre un nombre trop grand d'états.

        Returns
        -------
        ExtendedDFA complet dont les états sont des expressions.

        Raises
        ------
        ValueError
            Si un symbole de l'expression n'est pas dans l'alphabet.
        RuntimeError
            Si le nombre d'états dépasse `max_states`.

        Complexité
        ----------
        O(d · |Σ|) dérivées, où d est le nombre de dérivées distinctes.

        Exemple
        -------
        >>> from automata_extensions.regex import parse
        >>> dfa = parse("ab").to_dfa()
        >>> len(dfa.states)
        4
        >>> dfa.accepts_input("ab")
        True
        """
        from ..fa.dfa import ExtendedDFA

        symbols = self._chosen_alphabet(alphabet)
        ordered = sorted(symbols)
        states = {self}
        transitions = {}
        queue = deque([self])
        while queue:
            current = queue.popleft()
            transitions[current] = {}
            for symbol in ordered:
                target = current.derivative(symbol)
                transitions[current][symbol] = target
                if target not in states:
                    states.add(target)
                    queue.append(target)
                    if len(states) > max_states:
                        raise RuntimeError(
                            f"plus de {max_states} états dérivés"
                        )
        return ExtendedDFA(
            states=states,
            input_symbols=symbols,
            transitions=transitions,
            initial_state=self,
            final_states={state for state in states if state.nullable()},
        )


@dataclass(frozen=True, repr=False)
class Empty(Regex):
    """∅ : l'expression du langage vide."""

    def nullable(self) -> bool:
        return False

    def derivative(self, symbol: str) -> Regex:
        return self

    def symbols(self) -> FrozenSet[str]:
        return frozenset()

    def __str__(self) -> str:
        return "∅"


@dataclass(frozen=True, repr=False)
class Epsilon(Regex):
    """ε : l'expression du langage réduit au mot vide."""

    def nullable(self) -> bool:
        return True

    def derivative(self, symbol: str) -> Regex:
        return EMPTY

    def symbols(self) -> FrozenSet[str]:
        return frozenset()

    def __str__(self) -> str:
        return "ε"


@dataclass(frozen=True, repr=False)
class Symbol(Regex):
    """Une lettre de l'alphabet."""

    char: str

    def nullable(self) -> bool:
        return False

    def derivative(self, symbol: str) -> Regex:
        return EPSILON if self.char == symbol else EMPTY

    def symbols(self) -> FrozenSet[str]:
        return frozenset({self.char})

    def __str__(self) -> str:
        if self.char in _SPECIAL or self.char in _NAMED:
            return "\\" + self.char
        return self.char


@dataclass(frozen=True, repr=False)
class Union(Regex):
    """Union de plusieurs expressions (à construire avec `make_union`)."""

    items: Tuple[Regex, ...]

    def nullable(self) -> bool:
        return any(item.nullable() for item in self.items)

    def derivative(self, symbol: str) -> Regex:
        return make_union(*(item.derivative(symbol) for item in self.items))

    def symbols(self) -> FrozenSet[str]:
        return frozenset().union(*(item.symbols() for item in self.items))

    def __str__(self) -> str:
        return "|".join(str(item) for item in self.items)


@dataclass(frozen=True, repr=False)
class Concat(Regex):
    """Concaténation de plusieurs expressions (à construire avec `make_concat`)."""

    items: Tuple[Regex, ...]

    def nullable(self) -> bool:
        return all(item.nullable() for item in self.items)

    def derivative(self, symbol: str) -> Regex:
        first = self.items[0]
        rest = make_concat(*self.items[1:])
        result = make_concat(first.derivative(symbol), rest)
        if first.nullable():
            result = make_union(result, rest.derivative(symbol))
        return result

    def symbols(self) -> FrozenSet[str]:
        return frozenset().union(*(item.symbols() for item in self.items))

    def __str__(self) -> str:
        return "".join(
            f"({item})" if isinstance(item, Union) else str(item)
            for item in self.items
        )


@dataclass(frozen=True, repr=False)
class Star(Regex):
    """Étoile de Kleene (à construire avec `make_star`)."""

    inner: Regex

    def nullable(self) -> bool:
        return True

    def derivative(self, symbol: str) -> Regex:
        return make_concat(self.inner.derivative(symbol), self)

    def symbols(self) -> FrozenSet[str]:
        return self.inner.symbols()

    def __str__(self) -> str:
        text = str(self.inner)
        if not isinstance(self.inner, Symbol):
            text = f"({text})"
        return text + "*"


EMPTY = Empty()
EPSILON = Epsilon()


# ----------------------------------------------------------------------
# Constructeurs qui simplifient (forme normale)
# ----------------------------------------------------------------------

def make_union(*parts: Regex) -> Regex:
    """Construit l'union de plusieurs expressions, sous forme normale.

    L'union est aplatie, triée, sans doublon, et ∅ disparaît.

    Exemple
    -------
    >>> from automata_extensions.regex import Symbol, make_union
    >>> str(make_union(Symbol("b"), Symbol("a"), Symbol("b")))
    'a|b'
    """
    items = set()
    for part in parts:
        if isinstance(part, Union):
            items.update(part.items)
        elif not isinstance(part, Empty):
            items.add(part)
    if not items:
        return EMPTY
    if len(items) == 1:
        return next(iter(items))
    return Union(tuple(sorted(items, key=str)))


def make_concat(*parts: Regex) -> Regex:
    """Construit la concaténation de plusieurs expressions, sous forme normale.

    La concaténation est aplatie, ε disparaît, et ∅ absorbe tout.

    Exemple
    -------
    >>> from automata_extensions.regex import EPSILON, Symbol, make_concat
    >>> str(make_concat(Symbol("a"), EPSILON, Symbol("b")))
    'ab'
    """
    items = []
    for part in parts:
        if isinstance(part, Empty):
            return EMPTY
        if isinstance(part, Epsilon):
            continue
        if isinstance(part, Concat):
            items.extend(part.items)
        else:
            items.append(part)
    if not items:
        return EPSILON
    if len(items) == 1:
        return items[0]
    return Concat(tuple(items))


def make_star(inner: Regex) -> Regex:
    """Construit l'étoile d'une expression, sous forme normale.

    Exemple
    -------
    >>> from automata_extensions.regex import Symbol, make_star
    >>> str(make_star(make_star(Symbol("a"))))
    'a*'
    """
    if isinstance(inner, (Empty, Epsilon)):
        return EPSILON
    if isinstance(inner, Star):
        return inner
    return Star(inner)


# ----------------------------------------------------------------------
# Lecture d'une expression écrite en texte
# ----------------------------------------------------------------------

def _tokenize(text: str) -> list:
    """Découpe le texte en éléments (symbole, opérateur, ε, ∅)."""
    tokens = []
    index = 0
    while index < len(text):
        char = text[index]
        index += 1
        if char.isspace():
            continue
        if char == "\\":
            if index >= len(text):
                raise ValueError("« \\ » à la fin de l'expression")
            tokens.append(("sym", text[index]))
            index += 1
        elif char in "|*+?()":
            tokens.append(("op", char))
        elif char == "ε":
            tokens.append(("eps", char))
        elif char == "∅":
            tokens.append(("empty", char))
        else:
            tokens.append(("sym", char))
    return tokens


class _Parser:
    """Analyseur récursif : expression > terme > facteur > atome."""

    def __init__(self, tokens: list):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        """Renvoie l'élément courant, ou None à la fin."""
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def expression(self) -> Regex:
        """expression := terme ('|' terme)*"""
        parts = [self.term()]
        while self.peek() == ("op", "|"):
            self.pos += 1
            parts.append(self.term())
        return make_union(*parts)

    def term(self) -> Regex:
        """terme := facteur*   (un terme vide vaut ε)"""
        parts = []
        while True:
            token = self.peek()
            if token is None or token in (("op", "|"), ("op", ")")):
                break
            parts.append(self.factor())
        return make_concat(*parts)

    def factor(self) -> Regex:
        """facteur := atome ('*' | '+' | '?')*"""
        node = self.atom()
        while self.peek() in (("op", "*"), ("op", "+"), ("op", "?")):
            operator = self.tokens[self.pos][1]
            self.pos += 1
            if operator == "*":
                node = make_star(node)
            elif operator == "+":
                node = make_concat(node, make_star(node))
            else:
                node = make_union(node, EPSILON)
        return node

    def atom(self) -> Regex:
        """atome := '(' expression ')' | ε | ∅ | symbole"""
        token = self.peek()
        if token is None:
            raise ValueError("expression incomplète")
        self.pos += 1
        kind, value = token
        if kind == "sym":
            return Symbol(value)
        if kind == "eps":
            return EPSILON
        if kind == "empty":
            return EMPTY
        if value == "(":
            node = self.expression()
            if self.peek() != ("op", ")"):
                raise ValueError("parenthèse fermante manquante")
            self.pos += 1
            return node
        raise ValueError(f"symbole inattendu : {value!r}")


def parse(text: str) -> Regex:
    r"""Lit une expression rationnelle écrite en texte.

    Syntaxe : `|` pour l'union, la concaténation par simple juxtaposition,
    `*` (étoile), `+` (une ou plusieurs fois) et `?` (facultatif) en suffixe,
    `ε` pour le mot vide, `∅` pour le langage vide, des parenthèses, et `\`
    devant un caractère spécial pour l'utiliser comme symbole. Les symboles
    font un seul caractère et les espaces sont ignorés. `()` vaut ε. Le
    résultat est sous forme normale (voir `Regex`).

    Raises
    ------
    ValueError
        Si l'expression est mal formée (parenthèse manquante, opérateur sans
        opérande, `\` à la fin).

    Complexité
    ----------
    O(n), où n est la longueur du texte.

    Exemple
    -------
    >>> from automata_extensions.regex import parse
    >>> str(parse("b|a|b"))
    'a|b'
    >>> parse("a+") == parse("aa*")
    True
    """
    parser = _Parser(_tokenize(text))
    result = parser.expression()
    if parser.pos != len(parser.tokens):
        raise ValueError("parenthèse fermante inattendue")
    return result


def regex_to_nfa(expression, alphabet: Optional[Iterable[str]] = None):
    """Construit le NFA de Thompson d'une expression (texte ou objet Regex).

    Exemple
    -------
    >>> from automata_extensions.regex import regex_to_nfa
    >>> regex_to_nfa("ab*").accepts_input("abbb")
    True
    """
    if isinstance(expression, str):
        expression = parse(expression)
    return expression.to_nfa(alphabet)


def regex_to_dfa(expression, alphabet: Optional[Iterable[str]] = None):
    """Construit le DFA des dérivées d'une expression (texte ou objet Regex).

    Exemple
    -------
    >>> from automata_extensions.regex import regex_to_dfa
    >>> regex_to_dfa("a|b").accepts_input("b")
    True
    """
    if isinstance(expression, str):
        expression = parse(expression)
    return expression.to_dfa(alphabet)