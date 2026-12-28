from qgis.core import QgsProcessingProvider
from .declividade_embrapa_algorithm import DeclividadeClassificadaEmbrapa1995


class DeclividadeClassificadaProvider(QgsProcessingProvider):
    def loadAlgorithms(self):
        self.addAlgorithm(DeclividadeClassificadaEmbrapa1995())

    def id(self) -> str:
        return 'declividade_classificada'

    def name(self) -> str:
        return 'Declividade Classificada (EMBRAPA 1995)'

    def longName(self) -> str:
        return self.name()