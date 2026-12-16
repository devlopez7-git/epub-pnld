"""Validador de acessibilidade de EPUB 3 para obra digital do PNLD."""

from .livro import EpubInvalido, abrir
from .modelo import AVISO, ERRO, Ocorrencia
from .validador import Relatorio, validar

__all__ = ["abrir", "validar", "Relatorio", "Ocorrencia", "EpubInvalido", "ERRO", "AVISO"]
__version__ = "0.1.0"
