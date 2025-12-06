"""
Trading strategies module.
"""

from .base import BaseStrategy
from .sma_crossover import SMACrossoverStrategy

__all__ = ["BaseStrategy", "SMACrossoverStrategy"]
