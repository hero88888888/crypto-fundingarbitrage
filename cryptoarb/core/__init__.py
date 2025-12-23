"""Core modules for CryptoArb"""

from cryptoarb.core.strategy import FundingArbitrageStrategy, Signal
from cryptoarb.core.risk_management import RiskManager, Position, RiskMetrics
from cryptoarb.core.data_collection import DataCollector, FundingRate, OrderbookSnapshot, ArbitrageOpportunity

__all__ = [
    "FundingArbitrageStrategy",
    "Signal",
    "RiskManager",
    "Position",
    "RiskMetrics",
    "DataCollector",
    "FundingRate",
    "OrderbookSnapshot",
    "ArbitrageOpportunity",
]
