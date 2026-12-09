# automata-extensions

Extension pédagogique de la bibliothèque Python [automata-lib](https://github.com/caleb531/automata) (version 9.2.0) : **62 algorithmes** de théorie des automates et des langages, accessibles par de simples méthodes sur les automates finis.

Projet de L2 Informatique (2026), réalisé par GUERFI Ahmed Chakib avec l'aide d'une IA (Claude), comme le prévoit le sujet.

## Présentation

`automata-lib` permet de manipuler des automates finis, mais il lui manque la plupart des algorithmes classiques d'un cours de théorie des langages. Ce projet les ajoute **sans jamais modifier la bibliothèque d'origine** : les classes `ExtendedDFA`, `ExtendedNFA` et `ExtendedGNFA` héritent de celles d'automata-lib et reçoivent, par héritage multiple (mixins), les nouvelles méthodes.

Principes de conception :

- **immuabilité** : aucune méthode ne modifie l'automate ; une transformation renvoie un nouvel automate (`dfa.trim().minimize()`) ;
- **algorithmes pédagogiques**, proches des définitions du cours, sans optimisation prématurée ;
- chaque méthode a une **docstring** avec sa complexité ;
- **322 tests unitaires** (pytest).

![Automate des mots ayant un nombre pair de a](docs/images/pair_a.png)

## Fonctionnalités

| Thème | Principales méthodes |
|---|---|
| Parcours et graphe | `bfs`, `dfs_iterative`, `dfs_recursive`, `strongly_connected_components`, `has_cycle`, `reachable_from`, `predecessors` |
| États utiles | `accessible_states`, `coaccessible_states`, `useful_states`, `trim`, `is_trim`, `induced_subautomaton` |
| Langage | `is_empty`, `is_finite`, `is_universal`, `is_prefix_closed`, `largest_prefix_closed_sublanguage` |
| Simulation | `accepts`, `trace`, `epsilon_closure`, `determinize`, `remove_epsilon` |
| Transformations | `complete`, `complement`, `reverse`, `is_complete`, `is_deterministic` |
| Opérations | `language_union`, `language_intersection`, `language_difference`, `concatenation`, `star`, `quotient_left`, `quotient_right`, `product` |
| Comparaison | `language_subset`, `language_equals`, `language_disjoint`, `is_isomorphic` |
| Minimisation | `distinguishable_pairs`, `equivalence_classes`, `is_minimal`, `minimize`, `brzozowski_minimize` |
| Expressions rationnelles | `parse`, `Regex.derivative`, `Regex.matches`, `Regex.to_nfa` (Thompson), `Regex.to_dfa`, `to_regex`, `to_regex_arden`, `eliminate_states` |
| Équations | `arden`, `SystemOfEquations` |
| Grammaires | `RegularGrammar`, `to_grammar`, `derivation_tree`, `derivation`, `ParseTree` |
| Algèbre | `nerode_classes`, `residual_automaton`, `is_morphism`, `find_morphism`, `quotient_automaton`, `syntactic_monoid`, `transition_monoid` |
| Visualisation | `dot`, `svg`, `png`, `pdf`, `tikz`, `latex` |

La correspondance complète avec les 62 algorithmes du sujet est donnée en fin de document. La documentation détaillée de chaque classe et méthode, avec un exemple, est dans [`docs/documentation.pdf`](docs/documentation.pdf).

## Installation

Prérequis :

- **Python 3.10 ou plus récent** (développé et testé avec Python 3.14.7) ;
- **automata-lib 9.2.0** (version imposée par `requirements.txt`) ;
- [Graphviz](https://graphviz.org/) (commande `dot` dans le PATH) uniquement pour les exports `svg()`, `png()` et `pdf()`. Les méthodes `dot()`, `tikz()` et `latex()` n'en ont pas besoin. Sous Windows : `winget install Graphviz.Graphviz`.

```bash
git clone https://github.com/xchakib07/automata-extensions.git
cd automata-extensions
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows (PowerShell) ; sous Linux/macOS : source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e .
python -m pytest                  # 322 tests
```

## Exemples d'usage

### Minimiser et comparer des automates

```python
from automata_extensions.fa import ExtendedDFA

dfa = ExtendedDFA(
    states={"e1", "e2", "o"},
    input_symbols={"a", "b"},
    transitions={
        "e1": {"a": "o", "b": "e2"},
        "e2": {"a": "o", "b": "e1"},
        "o": {"a": "e1", "b": "o"},
    },
    initial_state="e1",
    final_states={"e1", "e2"},
)
minimal = dfa.minimize()
print(len(dfa.states), "->", len(minimal.states))   # 3 -> 2
print(dfa.language_equals(minimal))                  # True
print(minimal.is_minimal())                          # True
```

### De l'automate à l'expression rationnelle

```python
from automata_extensions.fa import ExtendedDFA

pair_a = ExtendedDFA(
    states={"e", "o"},
    input_symbols={"a", "b"},
    transitions={"e": {"a": "o", "b": "e"}, "o": {"a": "e", "b": "o"}},
    initial_state="e",
    final_states={"e"},
)
print(pair_a.to_regex())          # (ab*a|b)*   (élimination d'états)
print(pair_a.to_regex_arden())    # (ab*a|b)*   (lemme d'Arden)
```

### Dérivées de Brzozowski et automate d'une expression

```python
from automata_extensions.regex import parse

regex = parse("(a|b)*abb")
print(regex.matches("aabb"))      # True
print(regex.derivative("a"))      # (a|b)*abb|bb
dfa = regex.to_dfa()              # automate des dérivées
dfa.png("abb.png")                # nécessite Graphviz
```

![Automate minimal de (a|b)*abb](docs/images/abb_minimal.png)

### Grammaires et arbres de dérivation

```python
from automata_extensions.grammar import RegularGrammar

grammar = RegularGrammar.parse("S -> a A | b S | ε\nA -> a S")
print(grammar.accepts("baab"))        # True
print(grammar.derivation("baa"))      # ('S', 'b S', 'b a A', 'b a a S', 'b a a')
print(grammar.derivation_tree("baa").to_text())
```

### Monoïde syntaxique

```python
from automata_extensions.regex import parse

monoid = parse("(ab)*").to_nfa(alphabet={"a", "b"}).syntactic_monoid()
print(len(monoid), monoid.is_aperiodic())   # 6 True
print(monoid.to_text())                     # table de multiplication
```

## Architecture

```
automata_extensions/
    fa/
        base.py          ExtendedFA : regroupe tous les mixins
        dfa.py nfa.py gnfa.py    ExtendedDFA, ExtendedNFA, ExtendedGNFA
        mixins/          analyse, conversions, graphes, simulation, langages,
                         relations, minimisation, operations, representations,
                         rationnelles, residuels, algebre, grammaire, visualisation
    regex/               expressions rationnelles (arbre, dérivées, Thompson), équations
    grammar/             grammaires régulières et arbres de dérivation
    algebra/             monoïde syntaxique
tests/                   322 tests pytest
```

Les algorithmes qui ne dépendent que des états, des transitions et des états initial et final sont écrits une seule fois dans `ExtendedFA` et fonctionnent donc sur les DFA et les NFA. Les `ExtendedGNFA` héritent de la classe mais la plupart des méthodes lèvent une `TypeError` claire : un GNFA ne fait pas partie du périmètre.

## Limites connues

- Les symboles des expressions rationnelles et des grammaires sont supposés tenir sur un seul caractère.
- Les méthodes ne s'appliquent pas aux GNFA, ni aux automates à pile ou aux machines de Turing.
- Les algorithmes privilégient la clarté sur la performance ; certains sont exponentiels dans le pire cas (déterminisation).

## Correspondance avec les 62 algorithmes du sujet

| N° | Méthode | N° | Méthode |
|---|---|---|---|
| 1 | `dfs_iterative`, `dfs_recursive` | 32 | `minimize` |
| 2 | `bfs` | 33 | `is_deterministic` |
| 3 | `accessible_states` | 34 | `epsilon_closure` |
| 4 | `is_accessible` | 35 | `determinize` |
| 5 | `coaccessible_states` | 36 | `reverse` |
| 6 | `is_coaccessible` | 37 | `remove_epsilon` |
| 7 | `useful_states` | 38 | `is_universal` |
| 8 | `trim` | 39 | `eliminate_states` |
| 9 | `is_trim` | 40 | `dot` |
| 10 | `strongly_connected_components` | 41 | `svg`, `png`, `pdf`, `tikz`, `latex` |
| 11 | `has_cycle` | 42 | `language_union` |
| 12 | `has_cycle_from` | 43 | `language_intersection` |
| 13 | `is_empty` | 44 | `language_difference` |
| 14 | `is_finite` | 45 | `concatenation` |
| 15 | `accepts` | 46 | `star` |
| 16 | `trace` | 47 | `quotient_left` |
| 17 | `reachable_from` | 48 | `quotient_right` |
| 18 | `predecessors` | 49 | `Regex.derivative`, `Regex.matches` |
| 19 | `induced_subautomaton` | 50 | `brzozowski_minimize` |
| 20 | `is_complete` | 51 | `Regex.to_nfa` |
| 21 | `complete` | 52 | `to_nfa`, `to_dfa` |
| 22 | `complement` | 53 | `to_regex` |
| 23 | `product` | 54 | `to_regex_arden` |
| 24 | `language_subset` | 55 | `to_grammar`, `RegularGrammar.to_nfa` |
| 25 | `language_equals` | 56 | `derivation_tree`, `derivation` |
| 26 | `is_isomorphic` | 57 | `arden` |
| 27 | `is_prefix_closed` | 58 | `SystemOfEquations` |
| 28 | `largest_prefix_closed_sublanguage` | 59 | `nerode_classes`, `nerode_class_of` |
| 29 | `distinguishable_pairs` | 60 | `residual_automaton` |
| 30 | `equivalence_classes` | 61 | `is_morphism`, `find_morphism`, `quotient_automaton` |
| 31 | `is_minimal` | 62 | `syntactic_monoid`, `transition_monoid` |

## Auteur original et licence

Ce projet **étend** [automata-lib](https://github.com/caleb531/automata) de **Caleb Evans** et de ses contributeurs, publié sous licence MIT. Le texte de la licence est conservé dans le fichier [`LICENSE`](LICENSE). Merci à eux : sans leur bibliothèque, ce travail n'existerait pas.