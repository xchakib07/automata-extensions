"""Automate fini non déterministe étendu."""

from automata.fa.nfa import NFA

from .base import ExtendedFA


class ExtendedNFA(ExtendedFA, NFA):
    """NFA de automata-lib enrichi des algorithmes de ExtendedFA."""

    __slots__ = ()