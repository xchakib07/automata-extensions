"""Automate fini déterministe étendu."""

from automata.fa.dfa import DFA

from .base import ExtendedFA


class ExtendedDFA(ExtendedFA, DFA):
    """DFA de automata-lib enrichi des algorithmes de ExtendedFA."""

    __slots__ = ()