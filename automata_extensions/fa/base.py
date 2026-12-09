"""Classe de base commune à tous les automates finis étendus."""

from automata.fa.fa import FA

from .mixins.algebre import AlgebreMixin
from .mixins.analyse import AnalyseMixin
from .mixins.conversions import ConversionMixin
from .mixins.grammaire import GrammaireMixin
from .mixins.graphes import GrapheMixin
from .mixins.langages import LangageMixin
from .mixins.minimisation import MinimisationMixin
from .mixins.operations import OperationsMixin
from .mixins.rationnelles import RationnelMixin
from .mixins.relations import RelationsMixin
from .mixins.representations import RepresentationMixin
from .mixins.residuels import ResidualMixin
from .mixins.simulation import SimulationMixin
from .mixins.visualisation import VisualisationMixin


class ExtendedFA(
    AlgebreMixin,
    AnalyseMixin,
    ConversionMixin,
    GrammaireMixin,
    GrapheMixin,
    LangageMixin,
    MinimisationMixin,
    OperationsMixin,
    RationnelMixin,
    RelationsMixin,
    RepresentationMixin,
    ResidualMixin,
    SimulationMixin,
    VisualisationMixin,
    FA,
):
    """Automate fini étendu : regroupe tous les mixins avec la classe FA."""

    __slots__ = ()