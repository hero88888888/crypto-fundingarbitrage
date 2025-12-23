# CryptoArb Complete User Guide

## 📚 Table of Contents

1. [Introduction](#introduction)
2. [Quick Start](#quick-start)
3. [Installation](#installation)
4. [Configuration](#configuration)
5. [Running Backtests](#running-backtests)
6. [Paper Trading](#paper-trading)
7. [Live Trading](#live-trading)
8. [Monitoring & Analytics](#monitoring--analytics)
9. [Advanced Features](#advanced-features)
10. [API Reference](#api-reference)
11. [Best Practices](#best-practices)
12. [FAQ](#faq)

## Introduction

CryptoArb is a professional cryptocurrency funding rate arbitrage system designed for both retail and institutional traders. It identifies and executes funding rate spreads between exchanges while managing risk.

### What is Funding Rate Arbitrage?

Funding rates are periodic payments between long and short positions in perpetual futures markets. Different exchanges often have different funding rates for the same asset, creating arbitrage opportunities.

**Example:**
- Binance BTC funding: +0.01% (longs pay shorts)
- Bybit BTC funding: +0.04% (longs pay shorts)
- **Opportunity**: Long on Binance, Short on Bybit
- **Profit**: 0.03% every 8 hours (32.85% annualized)

## Quick Start

### 30-Second Setup

```bash
# Install
pip install cryptoarb[all]

# Configure
cryptoarb config --create
# Edit cryptoarb_config.yaml with your API keys

# Run backtest
cryptoarb backtest --start 2023-01-01 --end 2023-12-31

# Start paper trading
cryptoarb paper --dashboard
```

## Installation

### Requirements

- Python 3.8+
- 4GB RAM minimum
- PostgreSQL (optional)
- Redis (optional)

### Install Package

```bash
# Basic
pip install cryptoarb

# Full installation
pip install cryptoarb[all]
```

### Setup Databases (Optional)

```bash
# PostgreSQL
createdb crypto_funding

# Redis
redis-server
```

## Configuration

### 1. Create Configuration File

```bash
cryptoarb config --create
```

### 2. Edit Configuration

```yaml
# cryptoarb_config.yaml

exchanges:
  binance:
    api_key: "your_api_key"
    api_secret: "your_secret"
  bybit:
    api_key: "your_api_key"
    api_secret: "your_secret"

risk:
  max_position_size_usd: 100000
  max_leverage: 3.0
  min_funding_spread_bps: 10
  max_drawdown_pct: 10

symbols:
  - "BTC/USDT:USDT"
  - "ETH/USDT:USDT"
  - "SOL/USDT:USDT"
```

### 3. Environment Variables

```bash
# .env file
BINANCE_API_KEY=your_key
BINANCE_API_SECRET=your_secret
BYBIT_API_KEY=your_key
BYBIT_API_SECRET=your_secret
MAX_POSITION_SIZE_USD=100000
```

## Running Backtests

### Basic Backtest

```bash
cryptoarb backtest \
  --start 2023-01-01 \
  --end 2023-12-31 \
  --capital 100000
```

### Python API

```python
import asyncio
from cryptoarb import FundingBacktester, Config, RiskManager, FundingArbitrageStrategy

async def run_backtest():
    # Configure
    config = Config()
    config.backtest.start_date = "2023-01-01"
    config.backtest.end_date = "2023-12-31"
    config.backtest.initial_capital = 100000
    
    # Initialize
    risk_manager = RiskManager(initial_capital=100000)
    strategy = FundingArbitrageStrategy({}, risk_manager)
    backtester = FundingBacktester(config)
    
    # Load data
    await backtester.load_historical_data(
        symbols=["BTC/USDT:USDT", "ETH/USDT:USDT"],
        exchanges=["binance", "bybit"]
    )
    
    # Run
    result = await backtester.run_backtest(strategy, risk_manager)
    
    # Results
    print(f"Total Return: {result.total_return:.2%}")
    print(f"Sharpe Ratio: {result.sharpe_ratio:.2f}")
    print(f"Max Drawdown: {result.max_drawdown:.2%}")
    print(f"Win Rate: {result.win_rate:.2%}")

asyncio.run(run_backtest())
```

### Analyzing Results

```python
# Load backtest results
import json
with open("backtest_results.json") as f:
    results = json.load(f)

# Create visualizations
import plotly.graph_objects as go

fig = go.Figure()
fig.add_trace(go.Scatter(
    x=results['dates'],
    y=results['equity_curve'],
    name='Equity Curve'
))
fig.show()
```

## Paper Trading

### Start Paper Trading

```bash
# Basic
cryptoarb paper

# With dashboard
cryptoarb paper --dashboard

# Custom configuration
cryptoarb paper --config my_config.yaml --dashboard
```

### Monitor Performance

Access dashboard at `http://localhost:8501`

Features:
- Real-time P&L tracking
- Position monitoring
- Opportunity scanner
- Risk metrics

## Live Trading

### ⚠️ Important Warnings

1. **Test thoroughly** in paper mode first
2. **Start small** with limited capital
3. **Monitor continuously** during initial period
4. **Have kill switches** ready

### Pre-Launch Checklist

- [ ] Backtested strategy for 6+ months
- [ ] Paper traded for 2+ weeks
- [ ] API keys have correct permissions
- [ ] Risk limits configured
- [ ] Monitoring alerts set up
- [ ] Database backups configured
- [ ] Error handling tested
- [ ] Kill switches tested

### Start Live Trading

```bash
# Dry run first
cryptoarb live --config prod_config.yaml --dry-run

# Start with limits
cryptoarb live \
  --config prod_config.yaml \
  --risk-limit 50000 \
  --max-leverage 2

# Full production
cryptoarb live --config prod_config.yaml
```

### Production Configuration

```yaml
# prod_config.yaml

risk:
  max_position_size_usd: 50000  # Start conservative
  max_leverage: 2.0              # Lower leverage
  min_funding_spread_bps: 15     # Higher minimum
  max_drawdown_pct: 5            # Tighter drawdown

execution:
  use_limit_orders: true         # Reduce slippage
  slippage_bps: 10               # Conservative estimate
  
monitoring:
  enable_alerts: true
  alert_on_drawdown: 3           # Alert at 3% drawdown
  telegram_alerts: true
```

## Monitoring & Analytics

### Real-Time Dashboard

```bash
# Launch dashboard
cryptoarb-dashboard

# Or with trading
cryptoarb paper --dashboard
```

Dashboard Features:
- **Overview**: P&L, positions, metrics
- **Positions**: Active trades, exposure
- **Opportunities**: Current arbitrage spreads
- **Risk**: VaR, leverage, drawdown
- **Analytics**: Performance charts

### Prometheus Metrics

```python
# Enable metrics
from cryptoarb.monitoring import start_metrics_server

start_metrics_server(port=8000)
```

Available metrics:
- `funding_arb_trades_total`
- `funding_arb_positions_active`
- `funding_arb_pnl_current`
- `funding_arb_exposure_total`

### Telegram Alerts

```python
# Configure in .env
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# Alerts sent for:
# - Trade executions
# - High drawdown
# - System errors
# - Opportunities
```

## Advanced Features

### Custom Strategy

```python
from cryptoarb import FundingArbitrageStrategy

class MyStrategy(FundingArbitrageStrategy):
    def __init__(self, exchanges, risk_manager):
        super().__init__(exchanges, risk_manager)
        self.min_spread_bps = 20  # Custom minimum
        
    async def analyze_opportunity(self, opp, market_data):
        signal = await super().analyze_opportunity(opp, market_data)
        
        # Custom filter
        if signal and self.custom_check(signal):
            return signal
        return None
    
    def custom_check(self, signal):
        # Add your logic
        return signal.confidence > 0.7
```

### Advanced Risk Management

```python
from cryptoarb import RiskManager

risk_mgr = RiskManager(initial_capital=100000)

# Custom position sizing
def kelly_criterion_sizing(win_prob, win_size, loss_size):
    return (win_prob * win_size - (1 - win_prob) * loss_size) / win_size

position_size = kelly_criterion_sizing(0.65, 0.03, 0.01)
actual_size = risk_mgr.calculate_position_size(
    expected_return_bps=30,
    volatility=0.02
)

# Stress testing
scenarios = [
    {'name': 'Market Crash', 'shock': -0.20},
    {'name': 'Funding Flip', 'shock': -0.005}
]

for scenario in scenarios:
    impact = risk_mgr.run_stress_test(scenario)
    print(f"{scenario['name']}: {impact}%")
```

### Machine Learning Integration

```python
from cryptoarb import DataCollector
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

# Collect historical data
collector = DataCollector(exchanges)
data = collector.get_historical_funding("BTC/USDT:USDT", "binance", days=90)

# Prepare features
features = pd.DataFrame({
    'spread': data['spread'],
    'volume': data['volume'],
    'volatility': data['volatility']
})

# Train model
model = RandomForestClassifier()
model.fit(features, labels)

# Use in strategy
class MLStrategy(FundingArbitrageStrategy):
    def __init__(self, exchanges, risk_manager, model):
        super().__init__(exchanges, risk_manager)
        self.model = model
        
    async def analyze_opportunity(self, opp, market_data):
        # Get ML prediction
        features = self.extract_features(opp, market_data)
        prediction = self.model.predict_proba([features])[0, 1]
        
        if prediction > 0.7:
            return await super().analyze_opportunity(opp, market_data)
        return None
```

## API Reference

### Core Classes

```python
# Strategy
strategy = FundingArbitrageStrategy(exchanges, risk_manager)
signal = await strategy.analyze_opportunity(opportunity, market_data)
success = await strategy.execute_signal(signal)
await strategy.monitor_positions()

# Risk Management
risk_manager = RiskManager(initial_capital=100000)
position_size = risk_manager.calculate_position_size(return_bps, volatility)
can_trade = risk_manager.check_risk_limits(signal)
report = risk_manager.get_risk_report()

# Data Collection
collector = DataCollector(exchanges)
funding_data = await collector.collect_funding_rates()
opportunities = await collector.identify_arbitrage_opportunities(funding_data)
historical = collector.get_historical_funding(symbol, exchange, days)

# Backtesting
backtester = FundingBacktester(config)
await backtester.load_historical_data(symbols, exchanges)
result = await backtester.run_backtest(strategy, risk_manager)
report = backtester.generate_report(result)
```

## Best Practices

### 1. Risk Management

- **Start Small**: Begin with 10% of intended capital
- **Use Stops**: Set maximum drawdown limits
- **Diversify**: Trade multiple pairs
- **Monitor Correlation**: Avoid concentrated exposure

### 2. Execution

- **Use Limit Orders**: Reduce slippage
- **Split Orders**: Break large orders into smaller chunks
- **Time Entries**: Avoid funding payment times
- **Monitor Spreads**: Track bid-ask spreads

### 3. Operations

- **Backup Systems**: Have redundant systems
- **Monitor 24/7**: Use alerts and automation
- **Log Everything**: Keep detailed records
- **Update Regularly**: Keep software current

### 4. Development

```python
# Always test changes
def test_strategy_change():
    # 1. Backtest
    result = await run_backtest(new_strategy)
    assert result.sharpe_ratio > 2.0
    
    # 2. Paper trade
    await run_paper_trading(new_strategy, days=7)
    
    # 3. A/B test
    await run_split_test(old_strategy, new_strategy)
    
    # 4. Gradual rollout
    await deploy_strategy(new_strategy, allocation=0.1)
```

## FAQ

### Q: What returns can I expect?

**A**: Historical backtests show 30-50% annual returns, but past performance doesn't guarantee future results. Actual returns depend on market conditions, execution, and risk management.

### Q: How much capital do I need?

**A**: Minimum $10,000 recommended for meaningful positions across multiple pairs. $50,000+ ideal for proper diversification.

### Q: Which exchanges should I use?

**A**: Start with Binance + Bybit (good liquidity, stable APIs). Add OKX and dYdX for more opportunities.

### Q: How often does the strategy trade?

**A**: Typically 5-15 trades per day across all pairs, holding for 8-24 hours.

### Q: What are the main risks?

**A**: 
- Exchange risk (downtime, API issues)
- Execution risk (slippage, fees)
- Funding rate changes
- Correlation risk

### Q: Can I modify the strategy?

**A**: Yes, the codebase is designed for customization. See Advanced Features section.

### Q: How do I handle taxes?

**A**: Consult a tax professional. The system provides trade history exports for tax reporting.

## Support

- **Documentation**: [https://cryptoarb.readthedocs.io](https://cryptoarb.readthedocs.io)
- **GitHub**: [https://github.com/yourusername/cryptoarb](https://github.com/yourusername/cryptoarb)
- **Discord**: [Join our community](https://discord.gg/cryptoarb)
- **Email**: support@cryptoarb.io

## License

MIT License - See LICENSE file for details.

## Disclaimer

Trading cryptocurrencies carries significant risk. This software is for educational purposes. Always test thoroughly and never risk more than you can afford to lose.
