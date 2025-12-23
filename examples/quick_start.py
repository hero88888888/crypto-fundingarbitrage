#!/usr/bin/env python3
"""
Quick Start Example for CryptoArb

This script demonstrates basic usage of the CryptoArb package.
"""
import asyncio
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import CryptoArb components
from cryptoarb import (
    Config,
    FundingArbitrageStrategy,
    RiskManager,
    DataCollector,
    FundingBacktester
)
from cryptoarb.exchanges.base import BaseExchange


async def main():
    """Main example function"""
    
    print("="*60)
    print("CryptoArb Quick Start Example")
    print("="*60)
    
    # 1. Initialize Configuration
    print("\n1. Initializing Configuration...")
    config = Config()
    
    # Override some settings for demo
    config.risk.max_position_size_usd = 50000
    config.risk.max_leverage = 2
    
    print(f"   Max Position Size: ${config.risk.max_position_size_usd:,}")
    print(f"   Max Leverage: {config.risk.max_leverage}x")
    
    # 2. Initialize Risk Manager
    print("\n2. Setting up Risk Manager...")
    risk_manager = RiskManager(initial_capital=100000)
    
    print(f"   Initial Capital: ${risk_manager.initial_capital:,}")
    print(f"   Max Drawdown: {risk_manager.max_drawdown_pct}%")
    
    # 3. Initialize Mock Exchanges (for demo)
    print("\n3. Initializing Exchanges...")
    exchanges = {}
    
    # In production, you would initialize real exchanges:
    # for exchange_id in ["binance", "bybit"]:
    #     exchange_config = config.EXCHANGE_CONFIGS[exchange_id]
    #     exchanges[exchange_id] = BaseExchange(exchange_id, exchange_config)
    
    print("   Using mock exchanges for demo")
    
    # 4. Create Strategy
    print("\n4. Creating Strategy...")
    strategy = FundingArbitrageStrategy(
        exchanges=exchanges,
        risk_manager=risk_manager
    )
    
    print(f"   Min Spread: {strategy.min_spread_bps} bps")
    print(f"   Min Confidence: {strategy.min_confidence}")
    
    # 5. Example: Calculate Position Size
    print("\n5. Example Position Sizing...")
    
    # Mock opportunity
    expected_return_bps = 30  # 30 basis points
    volatility = 0.02  # 2% volatility
    confidence = 0.7  # 70% confidence
    
    position_size = risk_manager.calculate_position_size(
        expected_return_bps=expected_return_bps,
        volatility=volatility,
        confidence=confidence
    )
    
    print(f"   Expected Return: {expected_return_bps} bps")
    print(f"   Volatility: {volatility:.1%}")
    print(f"   Confidence: {confidence:.1%}")
    print(f"   Recommended Position Size: ${position_size:,.2f}")
    
    # 6. Example: Analyze Mock Opportunity
    print("\n6. Analyzing Mock Opportunity...")
    
    mock_opportunity = {
        'symbol': 'BTC/USDT:USDT',
        'long_exchange': 'binance',
        'short_exchange': 'bybit',
        'long_funding_rate': 0.0001,  # 0.01%
        'short_funding_rate': 0.0004,  # 0.04%
        'spread_bps': 30,
        'net_spread_bps': 25,  # After costs
        'long_price': 50000,
        'short_price': 50050,
        'price_divergence_bps': 10,
        'execution_cost_bps': 5,
        'annualized_spread': 0.273  # 27.3% annualized
    }
    
    print(f"   Symbol: {mock_opportunity['symbol']}")
    print(f"   Long Exchange: {mock_opportunity['long_exchange']}")
    print(f"   Short Exchange: {mock_opportunity['short_exchange']}")
    print(f"   Spread: {mock_opportunity['spread_bps']} bps")
    print(f"   Net Spread: {mock_opportunity['net_spread_bps']} bps")
    print(f"   Annualized: {mock_opportunity['annualized_spread']:.1%}")
    
    # Check if opportunity passes risk limits
    mock_signal = type('Signal', (), {
        'symbol': mock_opportunity['symbol'],
        'long_exchange': mock_opportunity['long_exchange'],
        'short_exchange': mock_opportunity['short_exchange'],
        'recommended_size': position_size
    })()
    
    can_trade = risk_manager.check_risk_limits(mock_signal)
    print(f"   Can Execute: {'✅ Yes' if can_trade else '❌ No'}")
    
    # 7. Example: Risk Report
    print("\n7. Risk Report...")
    risk_report = risk_manager.get_risk_report()
    
    print(f"   Current Capital: ${risk_report['capital']['current']:,.2f}")
    print(f"   Active Positions: {risk_report['positions']['count']}")
    print(f"   Total Exposure: ${risk_report['positions']['total_exposure']:,.2f}")
    print(f"   Current Leverage: {risk_report['positions']['leverage']:.2f}x")
    print(f"   Current Drawdown: {risk_report['risk_metrics']['current_drawdown']:.1f}%")
    
    # 8. Backtest Example (Simplified)
    print("\n8. Running Mini Backtest...")
    
    # Create backtester with shorter period
    config.backtest.start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
    config.backtest.end_date = datetime.now().strftime('%Y-%m-%d')
    config.backtest.initial_capital = 100000
    
    backtester = FundingBacktester(config)
    
    print(f"   Period: {config.backtest.start_date} to {config.backtest.end_date}")
    print(f"   Initial Capital: ${config.backtest.initial_capital:,}")
    
    # Load mock data
    await backtester.load_historical_data(
        symbols=['BTC/USDT:USDT'],
        exchanges=['binance', 'bybit']
    )
    
    # Run backtest
    result = await backtester.run_backtest(strategy, risk_manager)
    
    # Display results
    print("\n   Backtest Results:")
    print(f"   Final Capital: ${result.final_capital:,.2f}")
    print(f"   Total Return: {result.total_return:.2%}")
    print(f"   Sharpe Ratio: {result.sharpe_ratio:.2f}")
    print(f"   Max Drawdown: {result.max_drawdown:.2%}")
    print(f"   Total Trades: {result.total_trades}")
    print(f"   Win Rate: {result.win_rate:.1%}")
    
    print("\n" + "="*60)
    print("Example Complete!")
    print("="*60)
    print("\nNext Steps:")
    print("1. Configure your API keys in .env file")
    print("2. Run a full backtest: cryptoarb backtest")
    print("3. Start paper trading: cryptoarb paper")
    print("4. Read the documentation for advanced usage")
    

if __name__ == "__main__":
    # Run the example
    asyncio.run(main())
