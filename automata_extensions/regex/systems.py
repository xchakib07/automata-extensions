"""Lemme d'Arden et systèmes d'équations rationnelles."""

from typing import Dict, Iterable, Mapping, Optional, Tuple

from .expressions import (
    EMPTY,
    EPSILON,
    Regex,
    Symbol,
    Union,
    make_concat,
    make_star,
    make_union,
)


def arden(coefficient: Regex, constant: Regex) -> Regex:
    """Résout l'équation X = A·X + B avec le lemme d'Arden (n° 57).

    Le lemme d'Arden dit que X = A*·B est solution. C'est le plus petit
    langage solution ; si le mot vide n'appartient pas à A, c'est la seule
    solution.

    Parameters
    ----------
    coefficient : l'expression A.
    constant : l'expression B.

    Returns
    -------
    Regex
        L'expression A*·B, sous forme normale.

    Complexité
    ----------
    O(taille de A + taille de B).

    Exemple
    -------
    >>> from automata_extensions.regex import arden, parse
    >>> str(arden(parse("a"), parse("b")))
    'a*b'
    """
    return make_concat(make_star(coefficient), constant)


class SystemOfEquations:
    """Système d'équations rationnelles linéaires à droite (n° 58).

    À chaque variable X_i correspond une équation
    X_i = A_i1·X_1 + ... + A_in·X_n + B_i,
    où les A_ij et B_i sont des expressions rationnelles (∅ si absentes).
    L'objet est immuable : `variables`, `coefficient` et `constant` renvoient
    des copies ou des valeurs.

    Parameters
    ----------
    variables : les noms des variables (hashables, tous différents).
    coefficients : dictionnaire {(i, j): expression} pour les A_ij.
    constants : dictionnaire {i: expression} pour les B_i.

    Raises
    ------
    ValueError
        Si une variable est en double ou si un coefficient ou une constante
        parle d'une variable inconnue.

    Exemple
    -------
    >>> from automata_extensions.regex import SystemOfEquations, parse
    >>> system = SystemOfEquations(
    ...     ["X"], {("X", "X"): parse("a")}, {"X": parse("b")}
    ... )
    >>> str(system.solve()["X"])
    'a*b'
    """

    def __init__(
        self,
        variables: Iterable,
        coefficients: Optional[Mapping] = None,
        constants: Optional[Mapping] = None,
    ):
        self._variables = tuple(variables)
        if len(set(self._variables)) != len(self._variables):
            raise ValueError("variables en double")
        known = set(self._variables)
        self._coefficients = dict(coefficients or {})
        self._constants = dict(constants or {})
        for source, target in self._coefficients:
            if source not in known or target not in known:
                raise ValueError(
                    f"coefficient sur une variable inconnue : {(source, target)!r}"
                )
        for variable in self._constants:
            if variable not in known:
                raise ValueError(f"constante sur une variable inconnue : {variable!r}")

    @property
    def variables(self) -> tuple:
        """Les variables du système, dans l'ordre donné."""
        return self._variables

    def coefficient(self, source, target) -> Regex:
        """Renvoie le coefficient de X_target dans l'équation de X_source."""
        return self._coefficients.get((source, target), EMPTY)

    def constant(self, variable) -> Regex:
        """Renvoie le terme constant de l'équation de `variable`."""
        return self._constants.get(variable, EMPTY)

    @classmethod
    def from_automaton(cls, automaton) -> "SystemOfEquations":
        """Construit le système associé à un automate (DFA ou NFA étendu).

        La variable de l'état q désigne le langage des mots qui mènent de q à
        un état final. Chaque transition q --a--> r ajoute le terme a·X_r à
        l'équation de q, et un état final ajoute le terme constant ε. Les
        variables sont les états eux-mêmes, dans un ordre stable.

        Raises
        ------
        TypeError
            Pour un GNFA.

        Complexité
        ----------
        O(|Q| log |Q| + |E|).

        Exemple
        -------
        >>> from automata_extensions.fa import ExtendedDFA
        >>> from automata_extensions.regex import SystemOfEquations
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
        >>> print(SystemOfEquations.from_automaton(dfa))
        X_e = b X_e + a X_o + ε
        X_o = a X_e + b X_o
        """
        from ..fa.mixins.visualisation import _sort_key

        automaton._ext_require_dfa_or_nfa("SystemOfEquations.from_automaton")
        variables = sorted(automaton.states, key=_sort_key)
        coefficients = {}
        for source, symbol, target in automaton._ext_edges():
            label = EPSILON if symbol == "" else Symbol(symbol)
            key = (source, target)
            coefficients[key] = make_union(coefficients.get(key, EMPTY), label)
        constants = {state: EPSILON for state in automaton.final_states}
        return cls(variables, coefficients, constants)

    def solve(self, order: Optional[Iterable] = None) -> Dict:
        """Résout le système avec le lemme d'Arden.

        Pour chaque variable X de la liste `order`, le lemme d'Arden donne
        X = A*·(reste de l'équation) ; on remplace ensuite X dans toutes les
        autres équations. À la fin, chaque équation ne contient plus que sa
        constante : c'est la solution (le plus petit langage solution).

        Parameters
        ----------
        order : ordre d'élimination (chaque variable exactement une fois).
            Il change la forme des expressions, pas leur langage.

        Returns
        -------
        dict
            Dictionnaire {variable: expression}.

        Raises
        ------
        ValueError
            Si `order` ne contient pas exactement les variables.

        Complexité
        ----------
        O(n^3) opérations sur les expressions, où n est le nombre de variables.

        Exemple
        -------
        >>> from automata_extensions.regex import SystemOfEquations, parse
        >>> system = SystemOfEquations(
        ...     ["X", "Y"],
        ...     {("X", "Y"): parse("a")},
        ...     {"Y": parse("ε")},
        ... )
        >>> {name: str(expr) for name, expr in system.solve().items()}
        {'X': 'a', 'Y': 'ε'}
        """
        sequence = list(self._variables if order is None else order)
        if len(sequence) != len(set(sequence)) or set(sequence) != set(
            self._variables
        ):
            raise ValueError("l'ordre doit contenir chaque variable une fois")
        rows = {variable: {} for variable in self._variables}
        for (source, target), expr in self._coefficients.items():
            rows[source][target] = make_union(
                rows[source].get(target, EMPTY), expr
            )
        constant = {
            variable: self._constants.get(variable, EMPTY)
            for variable in self._variables
        }
        for variable in sequence:
            # Lemme d'Arden : X = A.X + B  donne  X = A*.B
            star = make_star(rows[variable].pop(variable, EMPTY))
            rows[variable] = {
                target: make_concat(star, expr)
                for target, expr in rows[variable].items()
            }
            constant[variable] = make_concat(star, constant[variable])
            # On remplace X dans toutes les autres équations.
            for other in sequence:
                if other == variable:
                    continue
                link = rows[other].pop(variable, None)
                if link is None:
                    continue
                for target, expr in rows[variable].items():
                    rows[other][target] = make_union(
                        rows[other].get(target, EMPTY),
                        make_concat(link, expr),
                    )
                constant[other] = make_union(
                    constant[other], make_concat(link, constant[variable])
                )
        return dict(constant)

    def __str__(self) -> str:
        """Écrit le système, une équation par ligne (X_q = a X_r + ... + ε)."""
        from ..fa.mixins.visualisation import _label

        def wrap(expr: Regex) -> str:
            return f"({expr})" if isinstance(expr, Union) else str(expr)

        lines = []
        for variable in self._variables:
            terms = []
            for target in self._variables:
                expr = self._coefficients.get((variable, target))
                if expr is None:
                    continue
                name = f"X_{_label(target)}"
                terms.append(name if expr == EPSILON else f"{wrap(expr)} {name}")
            constant = self._constants.get(variable, EMPTY)
            if constant != EMPTY:
                terms.append(wrap(constant))
            lines.append(
                f"X_{_label(variable)} = " + (" + ".join(terms) or "∅")
            )
        return "\n".join(lines)