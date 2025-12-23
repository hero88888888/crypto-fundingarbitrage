"""
CryptoArb - Professional Cryptocurrency Funding Rate Arbitrage System

A comprehensive Python package for cryptocurrency funding rate arbitrage
with backtesting, risk management, and live trading capabilities.
"""

from cryptoarb.__version__ import __version__, __author__, __email__
from cryptoarb.config import Config
from cryptoarb.strategy import FundingArbitrageStrategy
from cryptoarb.risk_management import RiskManager, Position, RiskMetrics
from cryptoarb.data_collection import DataCollector
from cryptoarb.backtest import FundingBacktester, BacktestResult

# Main classes for public API
__all__ = [
    "Config",
    "FundingArbitrageStrategy",
    "RiskManager",
    "Position",
    "RiskMetrics",
    "DataCollector", 
    "FundingBacktester",
    "BacktestResult",
    "__version__",
    "__author__",
    "__email__",
]

# Package metadata
__doc__ = """
CryptoArb: Professional Crypto Funding Arbitrage System

This package provides a complete solution for cryptocurrency funding rate arbitrage:
- Multi-exchange support (Binance, Bybit, OKX, dYdX)
- Real-time data streaming and collection
- Advanced arbitrage strategy with signal generation
- Professional risk management
- Comprehensive backtesting framework
- Live trading capabilities
- Monitoring and alerting

Quick Start:
    from cryptoarb import FundingArbitrageStrategy, RiskManager, Config
    
    config = Config()
    risk_manager = RiskManager(initial_capital=100000)
    strategy = FundingArbitrageStrategy(exchanges={}, risk_manager=risk_manager)
    
For complete documentation, visit: https://cryptoarb.readthedocs.io
"""
