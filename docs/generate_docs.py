"""Génère la documentation de automata-extensions (HTML, puis PDF).

Pour chaque classe, méthode et fonction documentée, le script :

1. lit la docstring (description, paramètres, complexité) ;
2. construit un exemple autonome (copier-coller-exécuter) à partir des
   exemples de la docstring ;
3. exécute vraiment cet exemple et affiche la sortie obtenue ;
4. signale dans le terminal les exemples qui échouent ou dont la sortie
   diffère de celle annoncée dans la docstring.

Le PDF est produit avec Chrome ou Edge (mode sans fenêtre) s'ils sont
installés ; sinon, ouvrir le fichier HTML dans un navigateur et l'imprimer
en PDF.

Usage, depuis la racine du projet :

    python docs/generate_docs.py
"""

import ast
import contextlib
import datetime
import doctest
import html
import importlib
import importlib.metadata
import inspect
import io
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

DOCS_DIR = Path(__file__).resolve().parent
FLAGS = doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE
PARSER = doctest.DocTestParser()
CHECKER = doctest.OutputChecker()
DUNDER_DOCUMENTED = {"__str__", "__len__"}
SECTION_TITLES = {
    "Parameters": "Paramètres",
    "Returns": "Valeur renvoyée",
    "Raises": "Exceptions",
    "Attributes": "Attributs",
    "Complexité": "Complexité",
}


# ----------------------------------------------------------------------
# Lecture des docstrings
# ----------------------------------------------------------------------

def esc(text):
    """Protège les caractères spéciaux du HTML."""
    return html.escape(text, quote=False)


def slug(text):
    """Transforme un texte en identifiant d'ancre HTML."""
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-")


def own_doc(obj):
    """Renvoie la docstring propre à l'objet (sans celle d'une classe parente)."""
    return inspect.cleandoc(obj.__doc__) if obj.__doc__ else ""


def clean_signature(text):
    """Retire les préfixes de modules et le « -> None » des dataclasses."""
    text = re.sub(r"automata_extensions(?:\.\w+)*\.(\w+)", r"\1", text)
    text = text.replace("typing.", "").replace("collections.abc.", "")
    return re.sub(r" -> None$", "", text)


def load(path):
    """Importe un objet à partir de son chemin pointé."""
    module_name, attribute = path.rsplit(".", 1)
    return getattr(importlib.import_module(module_name), attribute)


def split_examples(doc):
    """Sépare le texte d'une docstring et ses exemples doctest."""
    try:
        parts = PARSER.parse(doc)
    except ValueError:
        return doc, []
    text = "".join(part for part in parts if isinstance(part, str))
    examples = [part for part in parts if isinstance(part, doctest.Example)]
    return text, examples


def split_sections(text):
    """Découpe le texte en description et sections soulignées par des tirets."""
    lines = text.splitlines()
    description = []
    sections = []
    current = description
    index = 0
    while index < len(lines):
        line = lines[index]
        following = lines[index + 1].strip() if index + 1 < len(lines) else ""
        if line.strip() and len(following) >= 3 and set(following) == {"-"}:
            current = []
            sections.append((line.strip(), current))
            index += 2
            continue
        current.append(line)
        index += 1
    return (
        "\n".join(description),
        [(title, "\n".join(body)) for title, body in sections],
    )


def render_paragraphs(text):
    """Met en forme la description : paragraphes, ou blocs si listes."""
    out = []
    for block in re.split(r"\n\s*\n", text.strip()):
        if not block.strip():
            continue
        lines = block.splitlines()
        if any(
            re.match(r"\s*(\d+\.|-|\*)\s", line) or line.startswith(" ")
            for line in lines
        ):
            out.append(f'<pre class="doc">{esc(block)}</pre>')
        else:
            joined = " ".join(line.strip() for line in lines)
            out.append(f"<p>{esc(joined)}</p>")
    return "".join(out)


def render_doc(doc):
    """Renvoie le HTML d'une docstring (sans exemples) et ses exemples."""
    text, examples = split_examples(doc)
    text = re.sub(r"[ \t]*::[ \t]*$", ":", text, flags=re.M)
    description, sections = split_sections(text)
    out = [render_paragraphs(description)]
    for title, body in sections:
        body = body.strip()
        if title == "Exemple" or not body:
            continue
        name = SECTION_TITLES.get(title, title)
        out.append(f'<h5>{esc(name)}</h5><pre class="doc">{esc(body)}</pre>')
    return "".join(out), examples


# ----------------------------------------------------------------------
# Exécution et vérification des exemples
# ----------------------------------------------------------------------

def convert(examples):
    """Transforme des exemples doctest en script exécutable.

    Une expression dont la docstring annonce un résultat devient
    `print(repr(expression))`, pour que le script affiche ce résultat
    quand on l'exécute dans un fichier.
    """
    lines = []
    for example in examples:
        source = example.source.rstrip("\n")
        if example.want.strip():
            tree = ast.parse(source)
            if len(tree.body) == 1 and isinstance(tree.body[0], ast.Expr):
                call = tree.body[0].value
                is_print = (
                    isinstance(call, ast.Call)
                    and isinstance(call.func, ast.Name)
                    and call.func.id == "print"
                )
                if not is_print:
                    expression = ast.get_source_segment(source, call)
                    if expression:
                        source = f"print(repr({expression}))"
        lines.append(source)
    return "\n".join(lines) + "\n"


def run_script(script):
    """Exécute un script dans un espace de noms neuf ; renvoie (sortie, erreur)."""
    buffer = io.StringIO()
    try:
        with contextlib.redirect_stdout(buffer):
            exec(compile(script, "<exemple>", "exec"), {"__name__": "__exemple__"})
    except Exception as exc:  # noqa: BLE001 - on veut tout signaler
        return buffer.getvalue(), f"{type(exc).__name__}: {exc}"
    return buffer.getvalue(), None


def verify(setup, examples):
    """Construit un exemple autonome et vérifie qu'il s'exécute correctement.

    On essaie d'abord les exemples seuls ; s'ils échouent (ils utilisent des
    variables définies dans la docstring de la classe), on les fait précéder
    des exemples de la classe.
    """
    attempts = [list(examples)]
    if setup:
        attempts.append(list(setup) + list(examples))
    result = None
    for items in attempts:
        script = convert(items)
        output, error = run_script(script)
        expected = "".join(example.want for example in items)
        ok = error is None and CHECKER.check_output(expected, output, FLAGS)
        result = {
            "script": script,
            "output": output,
            "expected": expected,
            "error": error,
            "ok": ok,
        }
        if ok:
            break
    return result


# ----------------------------------------------------------------------
# Construction du document
# ----------------------------------------------------------------------

def signature_text(func):
    """Écrit la signature d'une fonction, sans self ni cls."""
    try:
        signature = inspect.signature(func)
    except (TypeError, ValueError):
        return "()"
    params = list(signature.parameters.values())
    if params and params[0].name in ("self", "cls"):
        params = params[1:]
    return clean_signature(str(signature.replace(parameters=params)))


def public_members(cls):
    """Liste les méthodes à documenter : (nom, genre, fonction)."""
    members = []
    for name, value in vars(cls).items():
        if name.startswith("_") and name not in DUNDER_DOCUMENTED:
            continue
        if isinstance(value, staticmethod):
            members.append((name, "méthode statique", value.__func__))
        elif isinstance(value, classmethod):
            members.append((name, "méthode de classe", value.__func__))
        elif isinstance(value, property):
            members.append((name, "propriété", value.fget))
        elif inspect.isfunction(value):
            members.append((name, "méthode", value))
    return members


def example_html(result):
    """Met en forme un exemple vérifié : code, puis résultat."""
    parts = [
        "<h5>Exemple (copier-coller-exécuter)</h5>",
        f'<pre class="code">{esc(result["script"])}</pre>',
    ]
    if result["output"].strip():
        parts.append("<h5>Résultat</h5>")
        parts.append(f'<pre class="out">{esc(result["output"])}</pre>')
    return "".join(parts)


def check_result(label, result, stats):
    """Compte l'exemple et note les échecs."""
    if result["ok"]:
        stats["verified"] += 1
    elif result["error"]:
        stats["failures"].append((label, f"erreur : {result['error']}"))
    else:
        stats["failures"].append(
            (label, f"sortie différente.\n  annoncée : {result['expected']!r}"
                    f"\n  obtenue  : {result['output']!r}")
        )


def member_html(owner, name, kind, func, setup, extras, stats):
    """Documente une méthode : renvoie (html, entrée de sommaire) ou ("", None)."""
    doc = own_doc(func)
    doc_html, examples = render_doc(doc)
    label = f"{owner}.{name}"
    if not examples and label in extras:
        examples = PARSER.get_examples(extras[label])
    if not doc and not examples:
        return "", None
    stats["entries"] += 1
    anchor = slug(label)
    signature = "" if kind == "propriété" else signature_text(func)
    parts = [
        f'<div class="member"><h4 id="{anchor}">{esc(name)}'
        f'<span class="sig">{esc(signature)}</span>'
        f'<span class="kind">{kind}</span></h4>',
        doc_html,
    ]
    if examples:
        result = verify(setup, examples)
        check_result(label, result, stats)
        parts.append(example_html(result))
    else:
        stats["missing"].append(label)
    parts.append("</div>")
    return "".join(parts), (name, anchor)


def class_html(cls, extras, stats):
    """Documente une classe et ses méthodes : renvoie (html, sommaire)."""
    label = cls.__name__
    doc = own_doc(cls)
    doc_html, examples = render_doc(doc)
    setup = list(examples)
    anchor = slug(label)
    stats["entries"] += 1
    is_mixin = label.endswith("Mixin")
    parts = [
        f'<div class="entry"><h3 id="{anchor}">{esc(label)}'
        f'<span class="kind">{"mixin" if is_mixin else "classe"}</span></h3>'
    ]
    if not is_mixin:
        try:
            constructor = str(inspect.signature(cls))
        except (TypeError, ValueError):
            constructor = "()"
        constructor = clean_signature(constructor)
        if constructor != "()":
            parts.append(
                '<p class="ctor">Constructeur : '
                f"<code>{esc(label + constructor)}</code></p>"
            )
    parts.append(doc_html)
    class_examples = examples or (
        PARSER.get_examples(extras[label]) if label in extras else []
    )
    if class_examples:
        result = verify([], class_examples)
        check_result(label, result, stats)
        parts.append(example_html(result))
    toc_items = []
    for name, kind, func in public_members(cls):
        text, item = member_html(label, name, kind, func, setup, extras, stats)
        if item:
            parts.append(text)
            toc_items.append(item)
    parts.append("</div>")
    return "".join(parts), (label, anchor, toc_items)


def function_html(func, extras, stats):
    """Documente une fonction du module : renvoie (html, sommaire)."""
    label = func.__name__
    doc = own_doc(func)
    doc_html, examples = render_doc(doc)
    if not examples and label in extras:
        examples = PARSER.get_examples(extras[label])
    stats["entries"] += 1
    anchor = slug(label)
    parts = [
        f'<div class="entry"><h3 id="{anchor}">{esc(label)}'
        f'<span class="sig">{esc(signature_text(func))}</span>'
        '<span class="kind">fonction</span></h3>',
        doc_html,
    ]
    if examples:
        result = verify([], examples)
        check_result(label, result, stats)
        parts.append(example_html(result))
    else:
        stats["missing"].append(label)
    parts.append("</div>")
    return "".join(parts), (label, anchor, [])


STYLE = """
@page { size: A4; margin: 16mm 14mm; }
body { font-family: "Segoe UI", Arial, sans-serif; font-size: 10.5pt;
       line-height: 1.4; color: #1a1a1a; max-width: 900px; margin: auto; }
h1 { font-size: 26pt; margin: 0 0 6px; }
h2 { font-size: 17pt; border-bottom: 2px solid #2b6cb0; padding-bottom: 3px;
     margin-top: 28px; break-after: avoid; }
h3 { font-size: 13.5pt; margin: 22px 0 4px; color: #1a365d;
     break-after: avoid; }
h4 { font-size: 11.5pt; margin: 16px 0 4px; font-family: Consolas, monospace;
     color: #22543d; break-after: avoid; }
h5 { font-size: 9.5pt; margin: 8px 0 2px; text-transform: uppercase;
     letter-spacing: .04em; color: #4a5568; break-after: avoid; }
.sig { font-weight: normal; color: #555; font-size: 9pt; margin-left: 4px; }
.kind { font-family: "Segoe UI", Arial, sans-serif; font-size: 8pt;
        font-weight: normal; background: #edf2f7; color: #4a5568;
        border-radius: 8px; padding: 1px 7px; margin-left: 8px; }
pre { font-family: Consolas, "Courier New", monospace; font-size: 8.8pt;
      white-space: pre-wrap; word-break: break-word; margin: 2px 0 6px;
      padding: 6px 8px; border-radius: 4px; break-inside: avoid; }
pre.code { background: #f4f6f8; border-left: 3px solid #2b6cb0; }
pre.out { background: #fffdf2; border-left: 3px solid #d69e2e; }
pre.doc { background: #fafafa; border-left: 3px solid #cbd5e0; }
code { font-family: Consolas, monospace; font-size: 9pt; }
.cover { text-align: center; padding: 80px 0 40px; break-after: page; }
.cover .sub { font-size: 14pt; color: #4a5568; margin: 8px 0 24px; }
.cover .meta { color: #4a5568; line-height: 1.8; }
.toc { break-after: page; }
.toc ul { list-style: none; padding-left: 0; margin: 0; }
.toc li { margin: 2px 0; }
.toc .methods { color: #555; font-size: 9pt; margin-left: 14px; }
.toc a { color: #1a365d; text-decoration: none; }
table { border-collapse: collapse; width: 100%; font-size: 9pt; }
td, th { border: 1px solid #cbd5e0; padding: 2px 6px; vertical-align: top; }
th { background: #edf2f7; }
.note { background: #ebf8ff; border-left: 3px solid #3182ce;
        padding: 6px 10px; margin: 10px 0; }
"""


def toc_html(toc):
    """Écrit le sommaire."""
    out = ['<div class="toc"><h2>Sommaire</h2><ul>']
    for number, (title, entries) in enumerate(toc, start=1):
        out.append(f'<li><a href="#sec-{number}"><b>{number}. {esc(title)}</b></a></li>')
        for label, anchor, items in entries:
            out.append(
                f'<li style="margin-left:14px"><a href="#{anchor}">{esc(label)}</a>'
            )
            if items:
                links = ", ".join(
                    f'<a href="#{item_anchor}">{esc(item)}</a>'
                    for item, item_anchor in items
                )
                out.append(f'<div class="methods">{links}</div>')
            out.append("</li>")
    out.append("</ul></div>")
    return "".join(out)


def algos_html(algos):
    """Écrit le tableau de correspondance avec les algorithmes du sujet."""
    half = (len(algos) + 1) // 2
    rows = []
    for index in range(half):
        left = algos[index]
        right = algos[index + half] if index + half < len(algos) else ("", "")
        rows.append(
            f"<tr><td>{esc(left[0])}</td><td><code>{esc(left[1])}</code></td>"
            f"<td>{esc(right[0])}</td><td><code>{esc(right[1])}</code></td></tr>"
        )
    return (
        "<h2>Correspondance avec les algorithmes du sujet</h2>"
        "<table><tr><th>N°</th><th>Méthode</th><th>N°</th><th>Méthode</th></tr>"
        + "".join(rows)
        + "</table>"
    )


def generate(sections, extras, algos, output_html, title, author, link):
    """Construit le document HTML et renvoie les statistiques."""
    stats = {"entries": 0, "verified": 0, "failures": [], "missing": []}
    body = []
    toc = []
    for number, (section_title, intro, paths) in enumerate(sections, start=1):
        body.append(f'<h2 id="sec-{number}">{number}. {esc(section_title)}</h2>')
        if intro:
            body.append(f"<p>{esc(intro)}</p>")
        entries = []
        for path in paths:
            obj = load(path)
            if inspect.isclass(obj):
                text, item = class_html(obj, extras, stats)
            else:
                text, item = function_html(obj, extras, stats)
            body.append(text)
            entries.append(item)
        toc.append((section_title, entries))
    try:
        library = importlib.metadata.version("automata-lib")
    except importlib.metadata.PackageNotFoundError:
        library = "?"
    python = sys.version.split()[0]
    today = datetime.date.today().strftime("%d/%m/%Y")
    cover = (
        f'<div class="cover"><h1>{esc(title)}</h1>'
        '<div class="sub">Documentation des classes, méthodes et fonctions</div>'
        f'<div class="meta">{esc(author)}<br>L2 Informatique, {today}<br>'
        f"Python {python} · automata-lib {library}<br>{esc(link)}</div></div>"
    )
    intro = (
        '<div class="note"><b>Comment lire ce document.</b> Chaque exemple est '
        "un script autonome : copiez-le dans un fichier <code>.py</code> (ou dans "
        "un terminal Python) et exécutez-le. Les résultats affichés ont été "
        "obtenus en exécutant réellement ces scripts lors de la génération du "
        "document. Les méthodes des mixins sont disponibles sur "
        "<code>ExtendedDFA</code> et <code>ExtendedNFA</code>.</div>"
    )
    document = (
        '<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">'
        f"<title>{esc(title)}</title><style>{STYLE}</style></head><body>"
        + cover
        + toc_html(toc)
        + intro
        + "".join(body)
        + algos_html(algos)
        + "</body></html>"
    )
    Path(output_html).write_text(document, encoding="utf-8")
    return stats


# ----------------------------------------------------------------------
# PDF
# ----------------------------------------------------------------------

BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def make_pdf(html_path, pdf_path):
    """Imprime le HTML en PDF avec Chrome ou Edge ; renvoie True si réussi."""
    candidates = BROWSERS + [
        shutil.which(name) or ""
        for name in ("chrome", "google-chrome", "chromium", "msedge")
    ]
    pdf_path = Path(pdf_path)
    if pdf_path.exists():
        pdf_path.unlink()
    for candidate in candidates:
        if not candidate or not Path(candidate).exists():
            continue
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
            try:
                subprocess.run(
                    [
                        candidate,
                        "--headless",
                        "--disable-gpu",
                        "--no-pdf-header-footer",
                        "--print-to-pdf-no-header",
                        f"--user-data-dir={profile}",
                        f"--print-to-pdf={pdf_path}",
                        Path(html_path).resolve().as_uri(),
                    ],
                    capture_output=True,
                    timeout=180,
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired):
                continue
        if pdf_path.exists() and pdf_path.stat().st_size > 0:
            return True
    return False


# ----------------------------------------------------------------------
# Configuration du document
# ----------------------------------------------------------------------

M = "automata_extensions.fa.mixins."
R = "automata_extensions.regex."

SECTIONS = [
    (
        "Automates finis étendus",
        "Ces classes héritent de DFA, NFA et GNFA d'automata-lib et reçoivent "
        "toutes les méthodes des mixins décrits dans les sections suivantes.",
        [
            "automata_extensions.fa.ExtendedFA",
            "automata_extensions.fa.ExtendedDFA",
            "automata_extensions.fa.ExtendedNFA",
            "automata_extensions.fa.ExtendedGNFA",
        ],
    ),
    (
        "Parcours, accessibilité et graphe",
        "Parcours en largeur et en profondeur, états accessibles, "
        "coaccessibles et utiles, cycles et composantes fortement connexes.",
        [M + "analyse.AnalyseMixin", M + "graphes.GrapheMixin"],
    ),
    (
        "Simulation, ε-transitions et déterminisation",
        "Reconnaissance d'un mot, trace d'exécution, ε-fermeture, "
        "déterminisation et suppression des ε-transitions.",
        [M + "simulation.SimulationMixin"],
    ),
    (
        "Transformations et propriétés du langage",
        "Émondage, complétion, complément, miroir, langage préfixe-clos.",
        [M + "conversions.ConversionMixin", M + "langages.LangageMixin"],
    ),
    (
        "Opérations et comparaison de langages",
        "Union, intersection, différence, concaténation, étoile, quotients, "
        "produit cartésien, inclusion, égalité et isomorphisme.",
        [M + "operations.OperationsMixin", M + "relations.RelationsMixin"],
    ),
    (
        "Minimisation et changements de représentation",
        "États distinguables, classes d'équivalence, minimisation de Moore "
        "et de Brzozowski, conversions NFA et DFA.",
        [M + "minimisation.MinimisationMixin", M + "representations.RepresentationMixin"],
    ),
    (
        "Expressions rationnelles",
        "Arbre syntaxique, lecture d'une expression, dérivées de Brzozowski, "
        "construction de Thompson et automate des dérivées.",
        [
            R + "Regex",
            R + "Empty",
            R + "Epsilon",
            R + "Symbol",
            R + "Union",
            R + "Concat",
            R + "Star",
            R + "parse",
            R + "make_union",
            R + "make_concat",
            R + "make_star",
            R + "regex_to_nfa",
            R + "regex_to_dfa",
        ],
    ),
    (
        "De l'automate à l'expression rationnelle, équations",
        "Élimination d'états, lemme d'Arden et systèmes d'équations.",
        [
            M + "rationnelles.RationnelMixin",
            M + "rationnelles.EliminationStep",
            R + "arden",
            R + "SystemOfEquations",
        ],
    ),
    (
        "Grammaires et arbres de dérivation",
        "Grammaires régulières linéaires à droite, conversion avec les "
        "automates et arbres de dérivation.",
        [
            M + "grammaire.GrammaireMixin",
            "automata_extensions.grammar.RegularGrammar",
            "automata_extensions.grammar.ParseTree",
        ],
    ),
    (
        "Classes de Myhill-Nerode et automate résiduel",
        "Quotients à gauche d'un langage et automate des quotients.",
        [M + "residuels.ResidualMixin", M + "residuels.NerodeClass"],
    ),
    (
        "Morphismes et monoïde syntaxique",
        "Morphismes d'automates, automate quotient et monoïde syntaxique.",
        [
            M + "algebre.AlgebreMixin",
            "automata_extensions.algebra.SyntacticMonoid",
            "automata_extensions.algebra.MonoidElement",
        ],
    ),
    (
        "Visualisation",
        "Export DOT, SVG, PNG, PDF, TikZ et LaTeX (Graphviz est nécessaire "
        "pour SVG, PNG et PDF).",
        [M + "visualisation.VisualisationMixin"],
    ),
]

EXTRAS = {
    "ExtendedFA": """\
>>> from automata_extensions.fa import ExtendedDFA, ExtendedFA
>>> issubclass(ExtendedDFA, ExtendedFA)
True
""",
    "ExtendedDFA": """\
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
>>> dfa.accepts("aa")
True
>>> dfa.is_minimal()
True
""",
    "ExtendedNFA": """\
>>> from automata_extensions.fa import ExtendedNFA
>>> nfa = ExtendedNFA(
...     states={"q0", "q1"},
...     input_symbols={"a", "b"},
...     transitions={"q0": {"a": {"q0", "q1"}, "b": {"q0"}}},
...     initial_state="q0",
...     final_states={"q1"},
... )
>>> nfa.accepts("ba")
True
>>> nfa.accepts("ab")
False
""",
    "ExtendedGNFA": """\
>>> from automata_extensions.fa import ExtendedNFA, ExtendedGNFA
>>> nfa = ExtendedNFA(
...     states={"q0", "q1", "q2"},
...     input_symbols={"a", "b"},
...     transitions={"q0": {"a": {"q1"}}, "q1": {"b": {"q2"}}},
...     initial_state="q0",
...     final_states={"q2"},
... )
>>> gnfa = ExtendedGNFA.from_nfa(nfa)
>>> type(gnfa).__name__
'ExtendedGNFA'
""",
    "Regex": """\
>>> from automata_extensions.regex import parse
>>> regex = parse("(a|b)*abb")
>>> regex.matches("aabb")
True
>>> str(regex.derivative("a"))
'(a|b)*abb|bb'
""",
    "Regex.nullable": """\
>>> from automata_extensions.regex import parse
>>> parse("a*").nullable()
True
>>> parse("ab").nullable()
False
""",
    "Regex.derivative": """\
>>> from automata_extensions.regex import parse
>>> str(parse("ab").derivative("a"))
'b'
>>> str(parse("ab").derivative("b"))
'∅'
""",
    "Regex.symbols": """\
>>> from automata_extensions.regex import parse
>>> sorted(parse("(a|b)c*").symbols())
['a', 'b', 'c']
""",
    "Regex.parse": """\
>>> from automata_extensions.regex import Regex
>>> str(Regex.parse("a|b"))
'a|b'
""",
    "Empty": """\
>>> from automata_extensions.regex import EMPTY
>>> str(EMPTY)
'∅'
>>> EMPTY.nullable()
False
""",
    "Epsilon": """\
>>> from automata_extensions.regex import EPSILON
>>> str(EPSILON)
'ε'
>>> EPSILON.nullable()
True
""",
    "Symbol": """\
>>> from automata_extensions.regex import EPSILON, Symbol
>>> str(Symbol("a"))
'a'
>>> Symbol("a").derivative("a") == EPSILON
True
""",
    "Union": """\
>>> from automata_extensions.regex import Symbol, make_union
>>> union = make_union(Symbol("b"), Symbol("a"))
>>> type(union).__name__
'Union'
>>> str(union)
'a|b'
""",
    "Concat": """\
>>> from automata_extensions.regex import Symbol, make_concat
>>> concat = make_concat(Symbol("a"), Symbol("b"))
>>> type(concat).__name__
'Concat'
>>> str(concat)
'ab'
""",
    "Star": """\
>>> from automata_extensions.regex import Symbol, make_star
>>> star = make_star(Symbol("a"))
>>> type(star).__name__
'Star'
>>> str(star)
'a*'
""",
    "EliminationStep": """\
>>> from automata_extensions.fa import ExtendedDFA
>>> from automata_extensions.fa.mixins.rationnelles import START, END
>>> dfa = ExtendedDFA(
...     states={"q0", "q1", "q2"},
...     input_symbols={"a", "b"},
...     transitions={"q0": {"a": "q1"}, "q1": {"b": "q2"}, "q2": {}},
...     initial_state="q0",
...     final_states={"q2"},
...     allow_partial=True,
... )
>>> step = dfa.eliminate_states()[-1]
>>> step.eliminated in {"q0", "q1", "q2"}
True
>>> str(step.edges[(START, END)])
'ab'
""",
    "SystemOfEquations.variables": """\
>>> from automata_extensions.regex import SystemOfEquations, parse
>>> system = SystemOfEquations(
...     ["X", "Y"], {("X", "Y"): parse("a")}, {"Y": parse("ε")}
... )
>>> system.variables
('X', 'Y')
""",
    "SystemOfEquations.coefficient": """\
>>> from automata_extensions.regex import SystemOfEquations, parse
>>> system = SystemOfEquations(
...     ["X", "Y"], {("X", "Y"): parse("a")}, {"Y": parse("ε")}
... )
>>> str(system.coefficient("X", "Y"))
'a'
>>> str(system.coefficient("Y", "X"))
'∅'
""",
    "SystemOfEquations.constant": """\
>>> from automata_extensions.regex import SystemOfEquations, parse
>>> system = SystemOfEquations(
...     ["X", "Y"], {("X", "Y"): parse("a")}, {"Y": parse("ε")}
... )
>>> str(system.constant("Y"))
'ε'
>>> str(system.constant("X"))
'∅'
""",
    "SystemOfEquations.__str__": """\
>>> from automata_extensions.regex import SystemOfEquations, parse
>>> system = SystemOfEquations(
...     ["X", "Y"], {("X", "Y"): parse("a")}, {"Y": parse("ε")}
... )
>>> print(system)
X_X = a X_Y
X_Y = ε
""",
    "RegularGrammar.__str__": """\
>>> from automata_extensions.grammar import RegularGrammar
>>> print(RegularGrammar.parse("S -> a S | ε"))
S -> ε | a S
""",
    "ParseTree.is_leaf": """\
>>> from automata_extensions.grammar import RegularGrammar
>>> tree = RegularGrammar.parse("S -> a S | ε").derivation_tree("aa")
>>> tree.is_leaf()
False
>>> tree.children[0].is_leaf()
True
""",
    "ParseTree.word": """\
>>> from automata_extensions.grammar import RegularGrammar
>>> tree = RegularGrammar.parse("S -> a S | ε").derivation_tree("aa")
>>> tree.word()
'aa'
""",
    "ParseTree.depth": """\
>>> from automata_extensions.grammar import RegularGrammar
>>> tree = RegularGrammar.parse("S -> a S | ε").derivation_tree("aa")
>>> tree.depth()
3
""",
    "ParseTree.size": """\
>>> from automata_extensions.grammar import RegularGrammar
>>> tree = RegularGrammar.parse("S -> a S | ε").derivation_tree("aa")
>>> tree.size()
6
""",
    "NerodeClass": """\
>>> from automata_extensions.fa.mixins.residuels import NerodeClass
>>> NerodeClass("ab", True).representative
'ab'
>>> NerodeClass("ab", True).is_final
True
""",
    "MonoidElement": """\
>>> from automata_extensions.regex import parse
>>> monoid = parse("(ab)*").to_nfa(alphabet={"a", "b"}).syntactic_monoid()
>>> element = monoid.elements[1]
>>> element.word
'a'
>>> element.transformation
(1, 2, 2)
""",
    "SyntacticMonoid.__len__": """\
>>> from automata_extensions.regex import parse
>>> monoid = parse("(ab)*").to_nfa(alphabet={"a", "b"}).syntactic_monoid()
>>> len(monoid)
6
""",
}

ALGOS = [
    ("1", "dfs_iterative, dfs_recursive"), ("2", "bfs"),
    ("3", "accessible_states"), ("4", "is_accessible"),
    ("5", "coaccessible_states"), ("6", "is_coaccessible"),
    ("7", "useful_states"), ("8", "trim"), ("9", "is_trim"),
    ("10", "strongly_connected_components"), ("11", "has_cycle"),
    ("12", "has_cycle_from"), ("13", "is_empty"), ("14", "is_finite"),
    ("15", "accepts"), ("16", "trace"), ("17", "reachable_from"),
    ("18", "predecessors"), ("19", "induced_subautomaton"),
    ("20", "is_complete"), ("21", "complete"), ("22", "complement"),
    ("23", "product"), ("24", "language_subset"), ("25", "language_equals"),
    ("26", "is_isomorphic"), ("27", "is_prefix_closed"),
    ("28", "largest_prefix_closed_sublanguage"),
    ("29", "distinguishable_pairs"), ("30", "equivalence_classes"),
    ("31", "is_minimal"), ("32", "minimize"), ("33", "is_deterministic"),
    ("34", "epsilon_closure"), ("35", "determinize"), ("36", "reverse"),
    ("37", "remove_epsilon"), ("38", "is_universal"),
    ("39", "eliminate_states"), ("40", "dot"),
    ("41", "svg, png, pdf, tikz, latex"), ("42", "language_union"),
    ("43", "language_intersection"), ("44", "language_difference"),
    ("45", "concatenation"), ("46", "star"), ("47", "quotient_left"),
    ("48", "quotient_right"), ("49", "Regex.derivative, Regex.matches"),
    ("50", "brzozowski_minimize"), ("51", "Regex.to_nfa"),
    ("52", "to_nfa, to_dfa"), ("53", "to_regex"), ("54", "to_regex_arden"),
    ("55", "to_grammar, RegularGrammar.to_nfa"),
    ("56", "derivation_tree, derivation"), ("57", "arden"),
    ("58", "SystemOfEquations"), ("59", "nerode_classes, nerode_class_of"),
    ("60", "residual_automaton"),
    ("61", "is_morphism, find_morphism, quotient_automaton"),
    ("62", "syntactic_monoid, transition_monoid"),
]


def main():
    """Génère le HTML puis le PDF, et affiche le bilan dans le terminal."""
    output_html = DOCS_DIR / "documentation.html"
    output_pdf = DOCS_DIR / "documentation.pdf"
    stats = generate(
        SECTIONS,
        EXTRAS,
        ALGOS,
        output_html,
        title="automata-extensions",
        author="GUERFI Ahmed Chakib",
        link="https://github.com/xchakib07/automata-extensions",
    )
    print(f"Entrées documentées : {stats['entries']}")
    print(f"Exemples vérifiés   : {stats['verified']}")
    if stats["missing"]:
        print("\nSans exemple :")
        for label in stats["missing"]:
            print(f"  - {label}")
    if stats["failures"]:
        print(f"\n{len(stats['failures'])} exemple(s) en échec :")
        for label, reason in stats["failures"]:
            print(f"  - {label} : {reason}")
    else:
        print("Tous les exemples s'exécutent et donnent la sortie annoncée.")
    print(f"\nHTML : {output_html}")
    if make_pdf(output_html, output_pdf):
        print(f"PDF  : {output_pdf}")
    else:
        print(
            "PDF non généré automatiquement : ouvrir le fichier HTML dans "
            "Chrome, Ctrl+P, « Enregistrer au format PDF », décocher "
            "« En-têtes et pieds de page »."
        )


if __name__ == "__main__":
    main()
