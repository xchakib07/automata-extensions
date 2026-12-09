"""Automate fini généralisé (GNFA) étendu."""

from automata.fa.gnfa import GNFA

from .base import ExtendedFA


class ExtendedGNFA(ExtendedFA, GNFA):
    """GNFA de automata-lib enrichi des algorithmes de ExtendedFA."""

    __slots__ = ()