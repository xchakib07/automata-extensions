"""Export et affichage des automates : DOT, SVG, PNG, PDF et TikZ."""

import shutil
import subprocess
from pathlib import Path
from typing import Optional, Union

from automata.fa.dfa import DFA
from automata.fa.nfa import NFA

PathLike = Union[str, Path]

_LATEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "_": r"\_",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "ε": r"$\varepsilon$",
}


def _label(state) -> str:
    """Texte affiché pour un état (ensembles et couples bien lisibles)."""
    if isinstance(state, (frozenset, set)):
        return "{" + ",".join(sorted(_label(item) for item in state)) + "}"
    if isinstance(state, tuple):
        return "(" + ",".join(_label(item) for item in state) + ")"
    return str(state)


def _sort_key(state) -> tuple:
    """Clé de tri qui donne toujours le même ordre d'états."""
    return (_label(state), repr(state))


def _dot_escape(text: str) -> str:
    """Protège les caractères spéciaux d'une étiquette DOT."""
    return text.replace("\\", "\\\\").replace('"', '\\"')


def _latex_escape(text: str) -> str:
    """Protège les caractères spéciaux d'un texte LaTeX."""
    return "".join(_LATEX_ESCAPES.get(char, char) for char in text)


class VisualisationMixin:
    """Mixin regroupant l'export et l'affichage des automates.

    Le moteur de dessin est Graphviz : `dot()` produit la description de
    l'automate, et `svg()`, `png()` et `pdf()` appellent la commande `dot`
    de Graphviz (elle doit être installée et accessible dans le PATH).
    `tikz()` et `latex()` produisent du code LaTeX directement, sans Graphviz.
    Les méthodes fonctionnent pour les DFA, les NFA et les GNFA.

    Exemple commun aux méthodes de cette classe ::

        >>> from automata_extensions.fa import ExtendedDFA
        >>> dfa = ExtendedDFA(
        ...     states={"q0", "q1"},
        ...     input_symbols={"a", "b"},
        ...     transitions={
        ...         "q0": {"a": "q1", "b": "q0"},
        ...         "q1": {"a": "q1", "b": "q0"},
        ...     },
        ...     initial_state="q0",
        ...     final_states={"q1"},
        ... )

    Ce DFA reconnaît les mots qui finissent par « a ».
    """

    __slots__ = ()

    # ------------------------------------------------------------------
    # Outils internes
    # ------------------------------------------------------------------

    def _ext_ordered_states(self) -> list:
        """Renvoie les états dans un ordre stable (tri par étiquette)."""
        return sorted(self.states, key=_sort_key)

    def _ext_labeled_edges(self) -> dict:
        """Renvoie {(source, cible): étiquette}, transitions parallèles fusionnées.

        Pour un NFA, l'ε-transition s'affiche « ε » ; pour un GNFA,
        l'étiquette est l'expression régulière de la transition.
        """
        labels = {}
        for source in self.states:
            for key, value in self.transitions.get(source, {}).items():
                if isinstance(self, DFA):
                    pairs = [(key, value)]
                elif isinstance(self, NFA):
                    pairs = [(key, target) for target in value]
                elif value is not None:  # GNFA : key est la cible
                    pairs = [(value, key)]
                else:
                    pairs = []
                for symbol, target in pairs:
                    text = "ε" if symbol == "" else str(symbol)
                    labels.setdefault((source, target), set()).add(text)
        return {
            edge: ",".join(sorted(texts)) for edge, texts in labels.items()
        }

    def _ext_render(self, output_format: str) -> bytes:
        """Appelle la commande Graphviz `dot` et renvoie le fichier produit."""
        executable = shutil.which("dot")
        if executable is None:
            raise RuntimeError(
                "Graphviz est introuvable : installer Graphviz et vérifier "
                "que la commande « dot » est dans le PATH"
            )
        result = subprocess.run(
            [executable, f"-T{output_format}"],
            input=self.dot().encode("utf-8"),
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(
                "Graphviz a échoué : "
                + result.stderr.decode("utf-8", errors="replace")
            )
        return result.stdout

    # ------------------------------------------------------------------
    # Export DOT (n° 40)
    # ------------------------------------------------------------------

    def dot(self) -> str:
        """Produit la description Graphviz (langage DOT) de l'automate.

        L'état initial est désigné par une flèche entrante, les états finaux
        sont dessinés en double cercle, et les transitions qui relient les
        deux mêmes états sont fusionnées (étiquette « a,b »). L'ordre des
        états est stable : deux appels donnent le même texte.

        Returns
        -------
        str
            Le texte DOT, prêt à être donné à Graphviz.

        Complexité
        ----------
        O(|Q| log |Q| + |E|).

        Exemple
        -------
        >>> dfa.dot().splitlines()[0]
        'digraph automaton {'
        """
        states = self._ext_ordered_states()
        index = {state: number for number, state in enumerate(states)}
        finals = self._accepting_states()
        lines = [
            "digraph automaton {",
            "    rankdir=LR;",
            "    node [shape=circle];",
            '    __start [shape=point, label=""];',
            f"    __start -> s{index[self.initial_state]};",
        ]
        for state in states:
            shape = "doublecircle" if state in finals else "circle"
            name = _dot_escape(_label(state))
            lines.append(f'    s{index[state]} [label="{name}", shape={shape}];')
        edges = self._ext_labeled_edges()
        for source, target in sorted(
            edges, key=lambda edge: (index[edge[0]], index[edge[1]])
        ):
            name = _dot_escape(edges[(source, target)])
            lines.append(
                f'    s{index[source]} -> s{index[target]} [label="{name}"];'
            )
        lines.append("}")
        return "\n".join(lines) + "\n"

    # ------------------------------------------------------------------
    # Export SVG, PNG, PDF (n° 41)
    # ------------------------------------------------------------------

    def svg(self, path: Optional[PathLike] = None) -> str:
        """Dessine l'automate au format SVG, avec Graphviz.

        Parameters
        ----------
        path : fichier dans lequel écrire le dessin (facultatif).

        Returns
        -------
        str
            Le texte du fichier SVG.

        Raises
        ------
        RuntimeError
            Si Graphviz est introuvable ou échoue.

        Complexité
        ----------
        Celle de Graphviz (le calcul du dessin domine).

        Exemple
        -------
        >>> "<svg" in dfa.svg()
        True
        """
        data = self._ext_render("svg")
        if path is not None:
            Path(path).write_bytes(data)
        return data.decode("utf-8")

    def png(self, path: Optional[PathLike] = None) -> bytes:
        """Dessine l'automate au format PNG, avec Graphviz.

        Parameters
        ----------
        path : fichier dans lequel écrire l'image (facultatif).

        Returns
        -------
        bytes
            Le contenu du fichier PNG.

        Raises
        ------
        RuntimeError
            Si Graphviz est introuvable ou échoue.

        Complexité
        ----------
        Celle de Graphviz.

        Exemple
        -------
        >>> dfa.png()[:4]
        b'\\x89PNG'
        """
        data = self._ext_render("png")
        if path is not None:
            Path(path).write_bytes(data)
        return data

    def pdf(self, path: Optional[PathLike] = None) -> bytes:
        """Dessine l'automate au format PDF, avec Graphviz.

        Parameters
        ----------
        path : fichier dans lequel écrire le PDF (facultatif).

        Returns
        -------
        bytes
            Le contenu du fichier PDF.

        Raises
        ------
        RuntimeError
            Si Graphviz est introuvable ou échoue.

        Complexité
        ----------
        Celle de Graphviz.

        Exemple
        -------
        >>> dfa.pdf()[:4]
        b'%PDF'
        """
        data = self._ext_render("pdf")
        if path is not None:
            Path(path).write_bytes(data)
        return data

    # ------------------------------------------------------------------
    # Export TikZ (n° 41)
    # ------------------------------------------------------------------

    def tikz(self) -> str:
        r"""Produit le code TikZ (LaTeX) de l'automate.

        Les états sont placés sur un cercle. Le code obtenu s'insère dans un
        document qui charge `\usetikzlibrary{automata}` ; `latex()` produit
        directement un document complet. Les caractères spéciaux de LaTeX
        sont protégés, et ε s'écrit `$\varepsilon$`.

        Returns
        -------
        str
            Un environnement `tikzpicture`.

        Complexité
        ----------
        O(|Q| log |Q| + |E|).

        Exemple
        -------
        >>> "accepting" in dfa.tikz()
        True
        """
        states = self._ext_ordered_states()
        index = {state: number for number, state in enumerate(states)}
        finals = self._accepting_states()
        count = len(states)
        radius = 0 if count == 1 else round(max(2.0, 0.7 * count), 1)
        lines = [
            r"\begin{tikzpicture}"
            r"[->, >=stealth, shorten >=1pt, auto, semithick]"
        ]
        for number, state in enumerate(states):
            options = ["state"]
            if state == self.initial_state:
                options.append("initial")
            if state in finals:
                options.append("accepting")
            angle = 90 - round(360 * number / count)
            text = _latex_escape(_label(state))
            lines.append(
                f"  \\node[{', '.join(options)}] (s{number}) "
                f"at ({angle}:{radius}cm) {{{text}}};"
            )
        edges = self._ext_labeled_edges()
        if edges:
            lines.append("  \\path")
            for source, target in sorted(
                edges, key=lambda edge: (index[edge[0]], index[edge[1]])
            ):
                if source == target:
                    option = "[loop above]"
                elif (target, source) in edges:
                    option = "[bend left]"
                else:
                    option = ""
                text = _latex_escape(edges[(source, target)])
                lines.append(
                    f"    (s{index[source]}) edge{option} "
                    f"node {{{text}}} (s{index[target]})"
                )
            lines.append("  ;")
        lines.append(r"\end{tikzpicture}")
        return "\n".join(lines) + "\n"

    def latex(self) -> str:
        """Produit un document LaTeX complet qui dessine l'automate.

        Le document utilise la classe `standalone` : on le compile avec
        pdflatex et on obtient un PDF qui ne contient que le dessin.

        Complexité
        ----------
        O(|Q| log |Q| + |E|).

        Exemple
        -------
        >>> dfa.latex().startswith("\\\\documentclass")
        True
        """
        return (
            "\\documentclass[tikz,border=5pt]{standalone}\n"
            "\\usepackage[T1]{fontenc}\n"
            "\\usetikzlibrary{automata,positioning}\n"
            "\\begin{document}\n"
            + self.tikz()
            + "\\end{document}\n"
        )