"""Grammaires régulières, arbres de dérivation et passage vers les automates."""

from dataclasses import dataclass
from typing import FrozenSet, Optional, Tuple

EPSILON_SYMBOL = "ε"

Body = Tuple[str, ...]


def _dot_escape(text: str) -> str:
    """Protège les caractères spéciaux d'une étiquette DOT."""
    return text.replace("\\", "\\\\").replace('"', '\\"')


@dataclass(frozen=True)
class ParseTree:
    """Arbre de dérivation : un nœud porte une étiquette et des fils.

    Les nœuds internes sont des non-terminaux ; les feuilles sont des
    terminaux, ou « ε » pour le mot vide. L'arbre est immuable.

    Exemple
    -------
    >>> from automata_extensions.grammar import RegularGrammar
    >>> grammar = RegularGrammar.parse("S -> a S | ε")
    >>> tree = grammar.derivation_tree("aa")
    >>> tree.word()
    'aa'
    >>> tree.depth()
    3
    """

    label: str
    children: Tuple["ParseTree", ...] = ()

    def is_leaf(self) -> bool:
        """Teste si le nœud est une feuille (il n'a pas de fils)."""
        return not self.children

    def word(self) -> str:
        """Renvoie le mot lu sur les feuilles, de gauche à droite.

        Complexité
        ----------
        O(taille de l'arbre).
        """
        if self.is_leaf():
            return "" if self.label == EPSILON_SYMBOL else self.label
        return "".join(child.word() for child in self.children)

    def depth(self) -> int:
        """Renvoie la profondeur : le nombre d'arêtes du plus long chemin.

        Complexité
        ----------
        O(taille de l'arbre).
        """
        if self.is_leaf():
            return 0
        return 1 + max(child.depth() for child in self.children)

    def size(self) -> int:
        """Renvoie le nombre de nœuds de l'arbre.

        Complexité
        ----------
        O(taille de l'arbre).
        """
        return 1 + sum(child.size() for child in self.children)

    def to_text(self) -> str:
        """Dessine l'arbre en texte, un nœud par ligne, avec une indentation.

        Complexité
        ----------
        O(taille de l'arbre).

        Exemple
        -------
        >>> from automata_extensions.grammar import RegularGrammar
        >>> tree = RegularGrammar.parse("S -> a S | ε").derivation_tree("a")
        >>> print(tree.to_text())
        S
          a
          S
            ε
        <BLANKLINE>
        """
        lines = []

        def walk(node, level):
            lines.append("  " * level + node.label)
            for child in node.children:
                walk(child, level + 1)

        walk(self, 0)
        return "\n".join(lines) + "\n"

    def to_dot(self) -> str:
        """Produit la description Graphviz (DOT) de l'arbre.

        Les nœuds sont numérotés dans l'ordre du parcours préfixe. On peut
        dessiner le texte obtenu avec la commande `dot -Tsvg` de Graphviz.

        Complexité
        ----------
        O(taille de l'arbre).

        Exemple
        -------
        >>> from automata_extensions.grammar import RegularGrammar
        >>> tree = RegularGrammar.parse("S -> a S | ε").derivation_tree("a")
        >>> tree.to_dot().splitlines()[0]
        'digraph tree {'
        """
        lines = ["digraph tree {"]
        counter = [0]

        def walk(node) -> int:
            number = counter[0]
            counter[0] += 1
            shape = "plaintext" if node.is_leaf() else "ellipse"
            name = _dot_escape(node.label)
            lines.append(f'    n{number} [label="{name}", shape={shape}];')
            for child in node.children:
                child_number = walk(child)
                lines.append(f"    n{number} -> n{child_number};")
            return number

        walk(self)
        lines.append("}")
        return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class RegularGrammar:
    """Grammaire régulière linéaire à droite.

    Les règles ont l'une de ces trois formes (A, B : non-terminaux ; a :
    terminal) : `A -> ε`, `A -> a` ou `A -> a B`. Une règle est un couple
    (tête, corps), où le corps est un tuple de symboles (vide pour ε). La
    grammaire est immuable.

    Attributes
    ----------
    variables : ensemble des non-terminaux.
    terminals : ensemble des terminaux (l'alphabet).
    rules : ensemble de couples (tête, corps).
    start : l'axiome (un non-terminal).

    Raises
    ------
    ValueError
        Si l'axiome n'est pas un non-terminal, si un symbole est à la fois
        terminal et non-terminal, si « ε » est utilisé comme symbole, ou si
        une règle n'a pas l'une des trois formes.

    Exemple
    -------
    >>> from automata_extensions.grammar import RegularGrammar
    >>> grammar = RegularGrammar.parse("S -> a A | b S | ε\\nA -> a S")
    >>> grammar.accepts("baab")
    True
    >>> grammar.accepts("aba")
    False
    """

    variables: FrozenSet[str]
    terminals: FrozenSet[str]
    rules: FrozenSet[Tuple[str, Body]]
    start: str

    def __post_init__(self):
        variables = frozenset(self.variables)
        terminals = frozenset(self.terminals)
        rules = frozenset((head, tuple(body)) for head, body in self.rules)
        object.__setattr__(self, "variables", variables)
        object.__setattr__(self, "terminals", terminals)
        object.__setattr__(self, "rules", rules)
        if self.start not in variables:
            raise ValueError("l'axiome doit être un non-terminal")
        if variables & terminals:
            raise ValueError("un symbole ne peut pas être terminal et non-terminal")
        if EPSILON_SYMBOL in variables | terminals:
            raise ValueError("« ε » est réservé au mot vide")
        for head, body in rules:
            if head not in variables:
                raise ValueError(f"tête de règle inconnue : {head!r}")
            if not body:
                continue
            if len(body) == 1 and body[0] in terminals:
                continue
            if len(body) == 2 and body[0] in terminals and body[1] in variables:
                continue
            raise ValueError(
                f"règle {head} -> {' '.join(body)} : formes admises "
                "ε, a ou a B (a terminal, B non-terminal)"
            )

    # ------------------------------------------------------------------
    # Lecture et affichage
    # ------------------------------------------------------------------

    @classmethod
    def parse(cls, text: str) -> "RegularGrammar":
        """Lit une grammaire écrite en texte, une ligne par non-terminal.

        Chaque ligne a la forme `S -> a A | b S | ε` : les alternatives sont
        séparées par `|`, les symboles par des espaces, et `ε` désigne le mot
        vide. L'axiome est la tête de la première ligne. Un symbole est un
        non-terminal s'il est la tête d'une ligne, sinon c'est un terminal :
        chaque non-terminal doit donc avoir sa ligne.

        Raises
        ------
        ValueError
            Si le texte est vide, mal formé, ou si une règle n'a pas l'une des
            formes ε, a ou a B.

        Complexité
        ----------
        O(longueur du texte).

        Exemple
        -------
        >>> from automata_extensions.grammar import RegularGrammar
        >>> grammar = RegularGrammar.parse("S -> a S | ε")
        >>> sorted(grammar.terminals)
        ['a']
        """
        heads = []
        rules = []
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            if "->" not in line:
                raise ValueError(f"ligne sans « -> » : {line!r}")
            head, _, tail = line.partition("->")
            head = head.strip()
            if len(head.split()) != 1:
                raise ValueError(f"tête de règle invalide : {head!r}")
            heads.append(head)
            for alternative in tail.split("|"):
                tokens = alternative.split()
                if not tokens:
                    raise ValueError(
                        "alternative vide : écrire ε pour le mot vide"
                    )
                body = () if tokens == [EPSILON_SYMBOL] else tuple(tokens)
                rules.append((head, body))
        if not heads:
            raise ValueError("grammaire vide")
        variables = frozenset(heads)
        terminals = frozenset(
            token for _, body in rules for token in body
            if token not in variables
        )
        return cls(variables, terminals, frozenset(rules), heads[0])

    def rules_of(self, variable: str) -> Tuple[Body, ...]:
        """Renvoie les corps des règles de `variable`, dans un ordre stable.

        Exemple
        -------
        >>> from automata_extensions.grammar import RegularGrammar
        >>> RegularGrammar.parse("S -> a S | ε").rules_of("S")
        ((), ('a', 'S'))
        """
        return tuple(
            sorted(body for head, body in self.rules if head == variable)
        )

    def __str__(self) -> str:
        """Écrit la grammaire en texte (l'axiome en premier).

        Les non-terminaux sans règle ne sont pas écrits.
        """
        order = [self.start] + sorted(
            variable for variable in self.variables if variable != self.start
        )
        lines = []
        for variable in order:
            bodies = [
                " ".join(body) if body else EPSILON_SYMBOL
                for body in self.rules_of(variable)
            ]
            if bodies:
                lines.append(f"{variable} -> {' | '.join(bodies)}")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Arbres de dérivation (n° 56)
    # ------------------------------------------------------------------

    def derivation_tree(self, word) -> Optional[ParseTree]:
        """Construit un arbre de dérivation du mot, ou None s'il n'en a pas.

        On cherche, en partant de l'axiome, une règle dont le terminal est la
        prochaine lettre du mot, avec retour en arrière et mémorisation des
        essais déjà faits. Si la grammaire est ambiguë, on renvoie le premier
        arbre trouvé dans l'ordre de `rules_of`. Un symbole inconnu donne None.

        Parameters
        ----------
        word : le mot (une chaîne, ou un tuple de symboles).

        Complexité
        ----------
        O(|w| · |règles|).

        Exemple
        -------
        >>> from automata_extensions.grammar import RegularGrammar
        >>> grammar = RegularGrammar.parse("S -> a S | ε")
        >>> grammar.derivation_tree("aa").word()
        'aa'
        >>> grammar.derivation_tree("b") is None
        True
        """
        symbols = tuple(word)
        length = len(symbols)
        memo = {}

        def build(variable, index):
            key = (variable, index)
            if key in memo:
                return memo[key]
            result = None
            for body in self.rules_of(variable):
                if not body:
                    if index == length:
                        result = ParseTree(
                            variable, (ParseTree(EPSILON_SYMBOL),)
                        )
                elif len(body) == 1:
                    if index == length - 1 and symbols[index] == body[0]:
                        result = ParseTree(variable, (ParseTree(body[0]),))
                elif index < length and symbols[index] == body[0]:
                    sub = build(body[1], index + 1)
                    if sub is not None:
                        result = ParseTree(variable, (ParseTree(body[0]), sub))
                if result is not None:
                    break
            memo[key] = result
            return result

        return build(self.start, 0)

    def derivation(self, word) -> Optional[Tuple[str, ...]]:
        """Renvoie la suite des formes intermédiaires de la dérivation du mot.

        Comme chaque forme contient un seul non-terminal (à droite), la
        dérivation gauche et la dérivation droite sont les mêmes. Les symboles
        d'une forme sont séparés par des espaces. Renvoie None si le mot n'est
        pas engendré.

        Complexité
        ----------
        O(|w| · |règles|).

        Exemple
        -------
        >>> from automata_extensions.grammar import RegularGrammar
        >>> RegularGrammar.parse("S -> a S | ε").derivation("aa")
        ('S', 'a S', 'a a S', 'a a')
        """
        tree = self.derivation_tree(word)
        if tree is None:
            return None
        prefix = []
        forms = [tree.label]
        node = tree
        while True:
            if len(node.children) == 2:
                prefix.append(node.children[0].label)
                node = node.children[1]
                forms.append(" ".join(prefix + [node.label]))
            else:
                leaf = node.children[0].label
                if leaf != EPSILON_SYMBOL:
                    prefix.append(leaf)
                forms.append(" ".join(prefix) or EPSILON_SYMBOL)
                return tuple(forms)

    def accepts(self, word) -> bool:
        """Teste si la grammaire engendre le mot.

        Complexité
        ----------
        O(|w| · |règles|).

        Exemple
        -------
        >>> from automata_extensions.grammar import RegularGrammar
        >>> RegularGrammar.parse("S -> a S | ε").accepts("aaa")
        True
        """
        return self.derivation_tree(word) is not None

    # ------------------------------------------------------------------
    # Grammaire vers automate (n° 55)
    # ------------------------------------------------------------------

    def to_nfa(self):
        """Convertit la grammaire en NFA (n° 55).

        Chaque non-terminal devient un état. La règle `A -> a B` devient la
        transition A --a--> B ; la règle `A -> a` devient une transition vers
        un état final supplémentaire (nommé « F », ou « F_1 », ... si le nom
        est déjà pris) ; la règle `A -> ε` rend l'état A final. L'état initial
        est l'axiome.

        Returns
        -------
        ExtendedNFA qui reconnaît le langage engendré.

        Complexité
        ----------
        O(|règles|).

        Exemple
        -------
        >>> from automata_extensions.grammar import RegularGrammar
        >>> nfa = RegularGrammar.parse("S -> a S | ε").to_nfa()
        >>> nfa.accepts_input("aaa")
        True
        """
        from ..fa.nfa import ExtendedNFA

        final = "F"
        index = 0
        while final in self.variables:
            index += 1
            final = f"F_{index}"
        edges = []
        finals = set()
        uses_final_state = False
        for head, body in sorted(self.rules):
            if not body:
                finals.add(head)
            elif len(body) == 1:
                edges.append((head, body[0], final))
                uses_final_state = True
            else:
                edges.append((head, body[0], body[1]))
        states = set(self.variables)
        if uses_final_state:
            states.add(final)
            finals.add(final)
        return ExtendedNFA(
            states=states,
            input_symbols=self.terminals,
            transitions=ExtendedNFA._ext_pack(states, edges, False),
            initial_state=self.start,
            final_states=finals,
        )

    def to_dfa(self):
        """Convertit la grammaire en DFA complet (via le NFA).

        Complexité
        ----------
        O(2^|variables|) dans le pire cas.

        Exemple
        -------
        >>> from automata_extensions.grammar import RegularGrammar
        >>> dfa = RegularGrammar.parse("S -> a S | ε").to_dfa()
        >>> dfa.accepts_input("aa")
        True
        """
        return self.to_nfa().to_dfa()