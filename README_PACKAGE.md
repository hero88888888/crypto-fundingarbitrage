# CryptoArb - Professional Crypto Funding Arbitrage System

[![Python Version](https://img.shields.io/pypi/pyversions/cryptoarb)](https://pypi.org/project/cryptoarb/)
[![License](https://img.shields.io/pypi/l/cryptoarb)](https://github.com/yourusername/cryptoarb/blob/main/LICENSE)
[![Downloads](https://img.shields.io/pypi/dm/cryptoarb)](https://pypi.org/project/cryptoarb/)
[![Documentation Status](https://readthedocs.org/projects/cryptoarb/badge/?version=latest)](https://cryptoarb.readthedocs.io/en/latest/?badge=latest)

A professional-grade Python package for cryptocurrency funding rate arbitrage with backtesting, risk management, and live trading capabilities.

## 🚀 Quick Start

### Installation

```bash
# Basic installation
pip install cryptoarb

# With all features
pip install cryptoarb[all]

# For development
pip install cryptoarb[dev]
```

### Basic Usage

```python
from cryptoarb import FundingArbitrageStrategy, RiskManager, Config

# Initialize configuration
config = Config()

# Setup risk manager
risk_manager = RiskManager(initial_capital=100000)

# Create strategy
strategy = FundingArbitrageStrategy(
    exchanges={},  # Will be populated from config
    risk_manager=risk_manager
)

# Run backtest
from cryptoarb import FundingBacktester

backtester = FundingBacktester(config)
result = await backtester.run_backtest(strategy, risk_manager)
print(f"Total Return: {result.total_return:.2%}")
print(f"Sharpe Ratio: {result.sharpe_ratio:.2f}")
```

## 📋 Features

- **Multi-Exchange Support**: Binance, Bybit, OKX, dYdX, and more via CCXT
- **Real-Time Data**: WebSocket streaming for funding rates and orderbooks
- **Advanced Arbitrage**: Sophisticated signal generation and execution
- **Risk Management**: Position sizing, leverage limits, drawdown controls
- **Backtesting**: Historical simulation with realistic costs
- **Live Trading**: Fully automated execution with safety controls
- **Monitoring**: Real-time dashboard and alerts

## 🎯 Command Line Interface

CryptoArb comes with a comprehensive CLI for easy operation:

### Generate Configuration

```bash
# Create default configuration file
cryptoarb config --create

# Validate configuration
cryptoarb config --validate my_config.yaml
```

### Run Backtesting

```bash
# Basic backtest
cryptoarb backtest --start 2023-01-01 --end 2023-12-31 --capital 100000

# With custom output
cryptoarb backtest --start 2023-01-01 --end 2023-12-31 --output results.json
```

### Paper Trading

```bash
# Start paper trading
cryptoarb paper --config my_config.yaml

# With dashboard
cryptoarb paper --config my_config.yaml --dashboard
```

### Live Trading

```bash
# Dry run (validation only)
cryptoarb live --config my_config.yaml --dry-run

# Live trading (CAUTION: Real money)
cryptoarb live --config my_config.yaml --risk-limit 50000 --max-leverage 2
```

### Market Analysis

```bash
# Analyze current opportunities
cryptoarb analyze

# Analyze specific symbol
cryptoarb analyze --symbol BTC/USDT:USDT --exchanges binance bybit okx

# Analyze all configured symbols
cryptoarb analyze --exchanges binance bybit okx dydx
```

## 📊 Dashboard

Launch the monitoring dashboard:

```bash
# Standalone dashboard
cryptoarb-dashboard

# Or with paper/live trading
cryptoarb paper --dashboard
```

Access at `http://localhost:8501`

## ⚙️ Configuration

### Environment Variables

Create a `.env` file:

```env
# Exchange API Keys
BINANCE_API_KEY=your_key
BINANCE_API_SECRET=your_secret

BYBIT_API_KEY=your_key
BYBIT_API_SECRET=your_secret

# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=crypto_funding

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379

# Risk Limits
MAX_POSITION_SIZE_USD=100000
MAX_LEVERAGE=3
MIN_FUNDING_SPREAD_BPS=10
```

### YAML Configuration

```yaml
# cryptoarb_config.yaml
exchanges:
  binance:
    api_key: "your_key"
    api_secret: "your_secret"
    
risk:
  max_position_size_usd: 100000
  max_leverage: 3.0
  min_funding_spread_bps: 10
  
symbols:
  - "BTC/USDT:USDT"
  - "ETH/USDT:USDT"
  - "SOL/USDT:USDT"
```

## 🔧 Advanced Usage

### Custom Strategy

```python
from cryptoarb import FundingArbitrageStrategy

class MyCustomStrategy(FundingArbitrageStrategy):
    def __init__(self, exchanges, risk_manager):
        super().__init__(exchanges, risk_manager)
        self.custom_param = 0.5
    
    async def analyze_opportunity(self, opportunity, market_data):
        # Custom analysis logic
        signal = await super().analyze_opportunity(opportunity, market_data)
        
        # Apply custom filters
        if signal and self.custom_filter(signal):
            return signal
        return None
    
    def custom_filter(self, signal):
        # Your custom logic here
        return signal.confidence > self.custom_param
```

### Risk Management

```python
from cryptoarb import RiskManager

# Initialize with custom parameters
risk_manager = RiskManager(initial_capital=100000)
risk_manager.max_leverage = 2.0
risk_manager.max_drawdown_pct = 5.0

# Calculate position size
position_size = risk_manager.calculate_position_size(
    expected_return_bps=30,
    volatility=0.02,
    confidence=0.7
)

# Check risk limits
if risk_manager.check_risk_limits(signal):
    # Execute trade
    pass

# Get risk report
report = risk_manager.get_risk_report()
print(f"Current Leverage: {report['positions']['leverage']:.2f}x")
print(f"VaR (95%): ${report['risk_metrics']['var_95']:,.0f}")
```

### Data Collection

```python
from cryptoarb import DataCollector

# Initialize collector
collector = DataCollector(exchanges)

# Collect funding rates
funding_data = await collector.collect_funding_rates()

# Find opportunities
opportunities = await collector.identify_arbitrage_opportunities(funding_data)

# Get historical data
historical = collector.get_historical_funding(
    symbol="BTC/USDT:USDT",
    exchange="binance",
    days=30
)

# Stream real-time data
async def handle_update(data):
    print(f"New funding rate: {data}")

await collector.stream_funding_updates(handle_update)
```

### Backtesting

```python
from cryptoarb import FundingBacktester, BacktestResult
import pandas as pd

# Configure backtest
backtester = FundingBacktester(config)

# Load custom data
backtester.funding_data = your_funding_data
backtester.price_data = your_price_data

# Run backtest
result = await backtester.run_backtest(strategy, risk_manager)

# Analyze results
print(f"Total Return: {result.total_return:.2%}")
print(f"Annualized Return: {result.annualized_return:.2%}")
print(f"Sharpe Ratio: {result.sharpe_ratio:.2f}")
print(f"Max Drawdown: {result.max_drawdown:.2%}")
print(f"Win Rate: {result.win_rate:.2%}")

# Export results
result.trade_history.to_csv("trades.csv")
result.equity_curve.to_csv("equity.csv")
```

## 📈 Performance Metrics

The system tracks comprehensive metrics:

- **Returns**: Total, Annualized, Risk-adjusted
- **Risk**: VaR, Expected Shortfall, Maximum Drawdown
- **Efficiency**: Sharpe Ratio, Sortino Ratio, Calmar Ratio
- **Execution**: Slippage, Fees, Implementation Shortfall
- **Strategy**: Win Rate, Profit Factor, Average Holding Time

## 🛡️ Risk Management

Multiple layers of protection:

1. **Position Limits**
   - Maximum position size
   - Maximum leverage
   - Position count limits

2. **Risk Metrics**
   - Real-time VaR calculation
   - Drawdown monitoring
   - Correlation tracking

3. **Safety Features**
   - Pre-trade validation
   - Kill switches
   - Automatic rebalancing

## 🔌 API Reference

### Main Classes

- `FundingArbitrageStrategy`: Core strategy implementation
- `RiskManager`: Risk management and position sizing
- `DataCollector`: Data collection and opportunity identification
- `FundingBacktester`: Backtesting engine
- `BaseExchange`: Exchange connector base class

### Key Methods

```python
# Strategy
await strategy.analyze_opportunity(opportunity, market_data)
await strategy.execute_signal(signal)
await strategy.monitor_positions()

# Risk Manager
risk_manager.calculate_position_size(expected_return, volatility)
risk_manager.check_risk_limits(signal)
risk_manager.get_risk_report()

# Data Collector
await collector.collect_funding_rates()
await collector.identify_arbitrage_opportunities(funding_data)
collector.get_historical_funding(symbol, exchange, days)

# Backtester
await backtester.load_historical_data(symbols, exchanges)
await backtester.run_backtest(strategy, risk_manager)
backtester.generate_report(result)
```

## 🧪 Testing

Run the test suite:

```bash
# Install dev dependencies
pip install cryptoarb[dev]

# Run tests
pytest tests/

# With coverage
pytest --cov=cryptoarb tests/

# Run specific test
pytest tests/test_strategy.py::test_signal_generation
```

## 📚 Documentation

Full documentation available at [https://cryptoarb.readthedocs.io](https://cryptoarb.readthedocs.io)

### Building Documentation Locally

```bash
# Install documentation dependencies
pip install sphinx sphinx-rtd-theme

# Build documentation
cd docs
make html

# Open in browser
open _build/html/index.html
```

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md).

```bash
# Fork the repository
# Create your feature branch
git checkout -b feature/amazing-feature

# Make your changes
# Run tests
pytest tests/

# Commit your changes
git commit -m 'Add amazing feature'

# Push to the branch
git push origin feature/amazing-feature

# Open a Pull Request
```

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

**IMPORTANT**: This software is for educational and research purposes only. Cryptocurrency trading carries substantial risk of loss. The authors are not responsible for any financial losses incurred through the use of this software. Always test thoroughly in paper trading mode before risking real capital.

## 🙏 Acknowledgments

- CCXT for exchange connectivity
- The Python community for amazing tools
- All contributors and users

## 📧 Contact

- Issues: [GitHub Issues](https://github.com/yourusername/cryptoarb/issues)
- Email: contact@cryptoarb.io
- Documentation: [https://cryptoarb.readthedocs.io](https://cryptoarb.readthedocs.io)

## 🌟 Star History

If you find this project useful, please consider giving it a star!

[![Star History Chart](https://api.star-history.com/svg?repos=yourusername/cryptoarb&type=Date)](https://star-history.com/#yourusername/cryptoarb&Date)
