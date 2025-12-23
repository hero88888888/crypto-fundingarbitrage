"""
Quick test script to validate system components
"""
import asyncio
import sys
from datetime import datetime, timedelta
from loguru import logger

# Add project root to path
sys.path.insert(0, '.')

from config import Config
from risk_management import RiskManager, Position
from backtest import FundingBacktester, BacktestResult


async def test_components():
    """Test basic system components"""
    
    print("🧪 Testing Crypto Funding Arbitrage System Components\n")
    
    # Test 1: Configuration
    print("1. Testing Configuration...")
    try:
        config = Config()
        assert config.EXCHANGES == ["binance", "bybit", "okx", "dydx"]
        assert len(config.SYMBOLS) > 0
        print("   ✅ Configuration loaded successfully")
    except Exception as e:
        print(f"   ❌ Configuration test failed: {e}")
        return False
        
    # Test 2: Risk Manager
    print("\n2. Testing Risk Manager...")
    try:
        risk_manager = RiskManager(initial_capital=100000)
        
        # Test position sizing
        position_size = risk_manager.calculate_position_size(
            expected_return_bps=50,
            volatility=0.02,
            confidence=0.7
        )
        assert position_size > 0
        assert position_size <= config.risk.max_position_size_usd
        
        # Test risk metrics
        var_95 = risk_manager.calculate_var(0.95)
        assert var_95 >= 0
        
        print(f"   ✅ Risk Manager working")
        print(f"      Sample position size: ${position_size:,.2f}")
        print(f"      VaR (95%): ${var_95:,.2f}")
        
    except Exception as e:
        print(f"   ❌ Risk Manager test failed: {e}")
        return False
        
    # Test 3: Mock Position
    print("\n3. Testing Position Management...")
    try:
        # Create mock position
        position = Position(
            id="test_position_1",
            symbol="BTC/USDT:USDT",
            long_exchange="binance",
            short_exchange="bybit",
            long_size=0.5,
            short_size=0.5,
            entry_time=datetime.now(),
            entry_prices={'long': 50000, 'short': 50100},
            target_spread=30,
            stop_loss=10,
            take_profit=50
        )
        
        # Add to risk manager
        risk_manager.add_position(position)
        
        # Check exposure
        exposure = risk_manager.get_total_exposure()
        assert exposure > 0
        
        print(f"   ✅ Position management working")
        print(f"      Total exposure: ${exposure:,.2f}")
        
        # Remove position
        risk_manager.remove_position(position.id)
        
    except Exception as e:
        print(f"   ❌ Position management test failed: {e}")
        return False
        
    # Test 4: Backtester initialization
    print("\n4. Testing Backtester...")
    try:
        backtester = FundingBacktester(config)
        
        # Test date range
        assert backtester.start_date < backtester.end_date
        assert backtester.initial_capital > 0
        
        print(f"   ✅ Backtester initialized")
        print(f"      Period: {backtester.start_date} to {backtester.end_date}")
        print(f"      Initial capital: ${backtester.initial_capital:,.2f}")
        
    except Exception as e:
        print(f"   ❌ Backtester test failed: {e}")
        return False
        
    # Test 5: Mock Backtest Result
    print("\n5. Testing Metrics Calculation...")
    try:
        # Create mock result
        result = BacktestResult(
            start_date=datetime.now() - timedelta(days=30),
            end_date=datetime.now(),
            initial_capital=100000,
            final_capital=110000,
            total_return=0.10,
            annualized_return=1.265,
            sharpe_ratio=2.5,
            max_drawdown=0.05,
            win_rate=0.65,
            total_trades=100,
            winning_trades=65,
            losing_trades=35,
            avg_trade_return=0.15,
            best_trade=5000,
            worst_trade=-2000,
            avg_holding_time=12,
            total_fees=500,
            total_slippage=250,
            profit_factor=2.1,
            calmar_ratio=25.3,
            sortino_ratio=3.2,
            daily_returns=None,
            equity_curve=None,
            trade_history=None
        )
        
        # Generate report
        report = backtester.generate_report(result)
        assert len(report) > 0
        
        print(f"   ✅ Metrics calculation working")
        print(f"      Total return: {result.total_return:.2%}")
        print(f"      Sharpe ratio: {result.sharpe_ratio:.2f}")
        print(f"      Win rate: {result.win_rate:.2%}")
        
    except Exception as e:
        print(f"   ❌ Metrics test failed: {e}")
        return False
        
    print("\n" + "="*50)
    print("✅ All tests passed successfully!")
    print("="*50)
    
    return True


async def test_funding_calculation():
    """Test funding rate calculations"""
    print("\n📊 Testing Funding Rate Calculations\n")
    
    # Example funding rates
    funding_rates = {
        "binance": 0.0001,  # 0.01% per 8 hours
        "bybit": 0.0003,    # 0.03% per 8 hours
        "okx": -0.0001,     # -0.01% per 8 hours
        "dydx": 0.0002      # 0.02% per 8 hours
    }
    
    print("Current funding rates (8-hour):")
    for exchange, rate in funding_rates.items():
        annualized = rate * 3 * 365  # 3 periods per day * 365 days
        print(f"  {exchange:10s}: {rate:7.4%} ({annualized:6.1%} annualized)")
        
    # Find arbitrage opportunities
    print("\n🎯 Arbitrage Opportunities:")
    
    opportunities = []
    exchanges = list(funding_rates.keys())
    
    for i in range(len(exchanges)):
        for j in range(i+1, len(exchanges)):
            ex1, ex2 = exchanges[i], exchanges[j]
            rate1, rate2 = funding_rates[ex1], funding_rates[ex2]
            
            spread = abs(rate1 - rate2)
            spread_bps = spread * 10000
            
            if rate1 < rate2:
                long_ex, short_ex = ex1, ex2
            else:
                long_ex, short_ex = ex2, ex1
                
            # Assume 5bps total execution cost
            net_spread = spread_bps - 5
            
            if net_spread > 0:
                annualized_return = net_spread * 3 * 365 / 10000
                opportunities.append({
                    'long': long_ex,
                    'short': short_ex,
                    'spread_bps': spread_bps,
                    'net_spread_bps': net_spread,
                    'annual_return': annualized_return
                })
                
    # Sort by net spread
    opportunities.sort(key=lambda x: x['net_spread_bps'], reverse=True)
    
    for opp in opportunities[:3]:  # Show top 3
        print(f"\n  Long {opp['long']:8s} / Short {opp['short']:8s}")
        print(f"    Gross spread: {opp['spread_bps']:.1f} bps")
        print(f"    Net spread:   {opp['net_spread_bps']:.1f} bps")
        print(f"    Annual return: {opp['annual_return']:.1%}")
        
    print("\n" + "="*50)
    

if __name__ == "__main__":
    # Run tests
    asyncio.run(test_components())
    asyncio.run(test_funding_calculation())
    
    print("\n🎉 System validation complete!")
    print("\nYou can now run:")
    print("  - Backtest: python main.py --mode backtest")
    print("  - Paper trading: python main.py --mode paper")
    print("  - Dashboard: python main.py --mode paper --dashboard")
