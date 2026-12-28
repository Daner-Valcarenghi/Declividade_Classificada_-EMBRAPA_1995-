"""
Model exported as python.
Name : Declividade classificada (EMBRAPA-1995)
Group :
With QGIS : 34410
"""

from pathlib import Path
from typing import Any, Optional

from qgis import processing
from qgis.core import (
    QgsProcessing,
    QgsProcessingAlgorithm,
    QgsProcessingContext,
    QgsProcessingFeedback,
    QgsProcessingLayerPostProcessorInterface,
    QgsProcessingMultiStepFeedback,
    QgsProcessingParameterFileDestination,
    QgsProcessingParameterRasterDestination,
    QgsProcessingParameterRasterLayer,
)


class _ApplyQmlPostProcessor(QgsProcessingLayerPostProcessorInterface):
    def __init__(self, qml_path: str):
        super().__init__()
        self.qml_path = qml_path

    def postProcessLayer(self, layer, context, feedback):
        if layer is not None and layer.isValid() and Path(self.qml_path).exists():
            layer.loadNamedStyle(self.qml_path)
            layer.triggerRepaint()


class DeclividadeClassificadaEmbrapa1995(QgsProcessingAlgorithm):

    def __init__(self):
        super().__init__()
        self._style_pp: Optional[_ApplyQmlPostProcessor] = None

    def initAlgorithm(self, config: Optional[dict[str, Any]] = None):
        self.addParameter(
            QgsProcessingParameterRasterLayer(
                'modelo_digital_de_elevao',
                'Modelo digital de elevação ',
                defaultValue=None,
            )
        )
        self.addParameter(
            QgsProcessingParameterFileDestination(
                'Report',
                'Report',
                optional=True,
                fileFilter='Arquivos HTML (*.html)',
                createByDefault=True,
                defaultValue=None,
            )
        )
        self.addParameter(
            QgsProcessingParameterRasterDestination(
                'DeclividadeClassificada',
                'Declividade classificada',
                createByDefault=True,
                defaultValue=None,
            )
        )

    def processAlgorithm(
        self,
        parameters: dict[str, Any],
        context: QgsProcessingContext,
        model_feedback: QgsProcessingFeedback,
    ) -> dict[str, Any]:
        feedback = QgsProcessingMultiStepFeedback(3, model_feedback)
        results: dict[str, Any] = {}
        outputs: dict[str, Any] = {}

        # 1. Declividade
        alg_params = {
            'AS_PERCENT': True,
            'BAND': 1,
            'COMPUTE_EDGES': True,
            'EXTRA': None,
            'INPUT': parameters['modelo_digital_de_elevao'],
            'OPTIONS': None,
            'SCALE': 1,
            'ZEVENBERGEN': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT,
        }
        outputs['Declividade'] = processing.run(
            'gdal:slope',
            alg_params,
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )

        feedback.setCurrentStep(1)
        if feedback.isCanceled():
            return {}

        # 2. Reclassificar por tabela (EMBRAPA 1995)
        alg_params = {
            'CREATE_OPTIONS': None,
            'DATA_TYPE': 1,  # Int16
            'INPUT_RASTER': outputs['Declividade']['OUTPUT'],
            'NODATA_FOR_MISSING': False,
            'NO_DATA': -9999,
            'RANGE_BOUNDARIES': 1,  # min <= valor < max
            'RASTER_BAND': 1,
            'TABLE': [
                '0', '3', '1',
                '3', '8', '2',
                '8', '13', '3',
                '13', '20', '4',
                '20', '45', '5',
                '45', '100', '6',
                '100', '9999', '7',
            ],
            'OUTPUT': parameters['DeclividadeClassificada'],
        }
        outputs['ReclassificarPorTabela'] = processing.run(
            'native:reclassifybytable',
            alg_params,
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )
        out_raster = outputs['ReclassificarPorTabela']['OUTPUT']
        results['DeclividadeClassificada'] = out_raster

        # Aplica automaticamente o estilo QML quando a camada for carregada no QGIS
        qml_path = str(
            Path(__file__).resolve().parent / 'styles' / 'styles_embrapa_1995.qml'
        )
        if Path(qml_path).exists() and context.willLoadLayerOnCompletion(out_raster):
            self._style_pp = _ApplyQmlPostProcessor(qml_path)
            details = context.layerToLoadOnCompletionDetails(out_raster)
            details.setPostProcessor(self._style_pp)

        feedback.setCurrentStep(2)
        if feedback.isCanceled():
            return {}

        # 3. Relatório de valores únicos do raster
        report_dest = parameters.get('Report')
        if report_dest:
            alg_params = {
                'BAND': 1,
                'INPUT': out_raster,
                'OUTPUT_HTML_FILE': report_dest,
            }
            outputs['ReportaCamadaRasterDeValorUnico'] = processing.run(
                'native:rasterlayeruniquevaluesreport',
                alg_params,
                context=context,
                feedback=feedback,
                is_child_algorithm=True,
            )
            results['Report'] = outputs['ReportaCamadaRasterDeValorUnico']['OUTPUT_HTML_FILE']

        return results

    def name(self) -> str:
        return 'declividade_classificada_embrapa_1995'

    def displayName(self) -> str:
        return 'Declividade classificada (EMBRAPA-1995)'

    def group(self) -> str:
        return ''

    def groupId(self) -> str:
        return ''

    def shortHelpString(self) -> str:
        return """<html><body><p><!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.0//EN" "http://www.w3.org/TR/REC-html40/strict.dtd">
<html><head><meta name="qrichtext" content="1" /><title>Classes de Declividade - EMBRAPA</title><style type="text/css">
p, li { white-space: pre-wrap; }
</style></head><body style=" font-family:'MS Shell Dlg 2'; font-size:8.3pt; font-weight:400; font-style:normal;">
<p style=" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;"><span style=" font-size:10pt; color:#000000;">Esse</span><span style=" font-size:10pt;"> algoritmo reclassifica um raster de valores contínuos de declividade, expressos em porcentagem, em um raster de valores discretos que representem classes únicas de declividade, conforme faixas estabelecidas por </span><span style=" font-family:'Ubuntu','-apple-system','BlinkMacSystemFont','Segoe UI','Roboto','Helvetica Neue','Arial','sans-serif','Apple Color Emoji','Segoe UI Emoji','Segoe UI Symbol'; font-size:10pt; color:#000000;">Filho e Beek (1995).</span></p>
<p style=" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;"><span style=" font-size:10pt;">A entrada do algoritmo é uma imagem raster de modelo digital de elevação (MDE), enquanto a saída é um raster categorizado onde cada célula é atribuída a uma classe única com base no intervalo de declividade ao qual pertence.</span></p>
<p style="-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; font-size:10pt;"><br /></p>
<p style=" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;"><span style=" font-family:'Ubuntu','-apple-system','BlinkMacSystemFont','Segoe UI','Roboto','Helvetica Neue','Arial','sans-serif','Apple Color Emoji','Segoe UI Emoji','Segoe UI Symbol'; font-size:10pt; font-weight:504; color:#000000;">Referência:</span></p>
<p style=" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;"><span style=" font-family:'Ubuntu','-apple-system','BlinkMacSystemFont','Segoe UI','Roboto','Helvetica Neue','Arial','sans-serif','Apple Color Emoji','Segoe UI Emoji','Segoe UI Symbol'; font-size:10pt; color:#000000;">FILHO, A.R; BEEK, K.J. </span><span style=" font-family:'Ubuntu','-apple-system','BlinkMacSystemFont','Segoe UI','Roboto','Helvetica Neue','Arial','sans-serif','Apple Color Emoji','Segoe UI Emoji','Segoe UI Symbol'; font-size:10pt; font-weight:600; color:#000000;">Sistema de avaliação da aptidão agrícola das terras</span><span style=" font-family:'Ubuntu','-apple-system','BlinkMacSystemFont','Segoe UI','Roboto','Helvetica Neue','Arial','sans-serif','Apple Color Emoji','Segoe UI Emoji','Segoe UI Symbol'; font-size:10pt; color:#000000;">. 3. ed. rev. Rio de Janeiro: EMBRAPA, 1995. 65 p. ISBN 85-858664-01-X.</span></p>
<p style="-qt-paragraph-type:empty; margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px; font-size:10pt;"><br /></p></body></html></p>
<br><p align="right">Autor do algoritmo: Daner V. Santos</p></body></html>"""

    def createInstance(self):
        return self.__class__()