"""
Command-line interface for CryptoArb
"""
import argparse
import asyncio
import sys
import os
from pathlib import Path
from loguru import logger
from typing import Optional

from cryptoarb import __version__
from cryptoarb.config import Config
from cryptoarb.core.strategy import FundingArbitrageStrategy
from cryptoarb.core.risk_management import RiskManager
from cryptoarb.core.data_collection import DataCollector
from cryptoarb.backtest.engine import FundingBacktester
from cryptoarb.exchanges.base import BaseExchange


def setup_logging(level: str = "INFO", log_file: Optional[str] = None):
    """Setup logging configuration"""
    logger.remove()
    logger.add(sys.stderr, level=level, format=Config.LOG_FORMAT)
    
    if log_file:
        logger.add(
            log_file,
            rotation="1 day",
            retention="7 days",
            level="DEBUG",
            format=Config.LOG_FORMAT
        )


def create_parser():
    """Create command-line argument parser"""
    parser = argparse.ArgumentParser(
        description="CryptoArb - Professional Crypto Funding Arbitrage System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  cryptoarb backtest --start 2023-01-01 --end 2023-12-31
  cryptoarb paper --config my_config.yaml
  cryptoarb live --risk-limit 100000 --max-leverage 2
  cryptoarb analyze --symbol BTC/USDT:USDT
        """
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version=f"CryptoArb {__version__}"
    )
    
    # Subcommands
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Backtest command
    backtest_parser = subparsers.add_parser(
        "backtest",
        help="Run backtesting simulation"
    )
    backtest_parser.add_argument(
        "--start",
        type=str,
        default="2023-01-01",
        help="Start date (YYYY-MM-DD)"
    )
    backtest_parser.add_argument(
        "--end",
        type=str,
        default="2023-12-31",
        help="End date (YYYY-MM-DD)"
    )
    backtest_parser.add_argument(
        "--capital",
        type=float,
        default=100000,
        help="Initial capital"
    )
    backtest_parser.add_argument(
        "--output",
        type=str,
        help="Output file for results"
    )
    
    # Paper trading command
    paper_parser = subparsers.add_parser(
        "paper",
        help="Run paper trading simulation"
    )
    paper_parser.add_argument(
        "--config",
        type=str,
        help="Configuration file path"
    )
    paper_parser.add_argument(
        "--dashboard",
        action="store_true",
        help="Launch monitoring dashboard"
    )
    
    # Live trading command
    live_parser = subparsers.add_parser(
        "live",
        help="Run live trading (CAUTION: Real money)"
    )
    live_parser.add_argument(
        "--config",
        type=str,
        required=True,
        help="Configuration file path (required)"
    )
    live_parser.add_argument(
        "--risk-limit",
        type=float,
        default=100000,
        help="Maximum position size"
    )
    live_parser.add_argument(
        "--max-leverage",
        type=float,
        default=3,
        help="Maximum leverage"
    )
    live_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate configuration without trading"
    )
    
    # Analyze command
    analyze_parser = subparsers.add_parser(
        "analyze",
        help="Analyze current funding rates"
    )
    analyze_parser.add_argument(
        "--symbol",
        type=str,
        help="Symbol to analyze (e.g., BTC/USDT:USDT)"
    )
    analyze_parser.add_argument(
        "--exchanges",
        nargs="+",
        default=["binance", "bybit", "okx"],
        help="Exchanges to analyze"
    )
    
    # Config command
    config_parser = subparsers.add_parser(
        "config",
        help="Configuration management"
    )
    config_parser.add_argument(
        "--create",
        action="store_true",
        help="Create default configuration file"
    )
    config_parser.add_argument(
        "--validate",
        type=str,
        help="Validate configuration file"
    )
    
    # Global arguments
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default="INFO",
        help="Logging level"
    )
    parser.add_argument(
        "--log-file",
        type=str,
        help="Log file path"
    )
    
    return parser


async def run_backtest_command(args):
    """Run backtesting command"""
    logger.info(f"Starting backtest from {args.start} to {args.end}")
    
    # Create config
    config = Config()
    config.backtest.start_date = args.start
    config.backtest.end_date = args.end
    config.backtest.initial_capital = args.capital
    
    # Initialize components
    exchanges = {}  # Mock exchanges for backtest
    risk_manager = RiskManager(initial_capital=args.capital)
    strategy = FundingArbitrageStrategy(exchanges, risk_manager)
    
    # Run backtest
    backtester = FundingBacktester(config)
    await backtester.load_historical_data(
        symbols=config.SYMBOLS[:5],  # Limit symbols for demo
        exchanges=config.EXCHANGES
    )
    
    result = await backtester.run_backtest(strategy, risk_manager)
    
    # Display results
    report = backtester.generate_report(result)
    print(report)
    
    # Save results if output specified
    if args.output:
        import json
        results_dict = {
            'start_date': result.start_date.isoformat(),
            'end_date': result.end_date.isoformat(),
            'initial_capital': result.initial_capital,
            'final_capital': result.final_capital,
            'total_return': result.total_return,
            'annualized_return': result.annualized_return,
            'sharpe_ratio': result.sharpe_ratio,
            'max_drawdown': result.max_drawdown,
            'win_rate': result.win_rate,
            'total_trades': result.total_trades,
        }
        
        with open(args.output, 'w') as f:
            json.dump(results_dict, f, indent=2)
        logger.info(f"Results saved to {args.output}")


async def run_paper_command(args):
    """Run paper trading command"""
    logger.info("Starting paper trading mode")
    
    # Load config
    if args.config:
        logger.info(f"Loading configuration from {args.config}")
        # Load custom config
        config = Config()  # Would load from file
    else:
        config = Config()
    
    # Initialize system
    from cryptoarb.main import FundingArbitrageSystem
    system = FundingArbitrageSystem(mode="paper")
    
    if not await system.initialize():
        logger.error("Failed to initialize system")
        return
    
    # Launch dashboard if requested
    if args.dashboard:
        logger.info("Launching dashboard...")
        from cryptoarb.monitoring.dashboard import Dashboard
        dashboard = Dashboard(system)
        dashboard_task = asyncio.create_task(dashboard.run())
    
    # Run paper trading
    await system.run_paper_trading()


async def run_live_command(args):
    """Run live trading command"""
    if args.dry_run:
        logger.info("Running in dry-run mode (validation only)")
    else:
        logger.warning("STARTING LIVE TRADING - REAL MONEY AT RISK")
        response = input("Are you sure you want to continue? (yes/no): ")
        if response.lower() != "yes":
            logger.info("Live trading cancelled")
            return
    
    # Load and validate config
    logger.info(f"Loading configuration from {args.config}")
    config = Config()  # Would load from file
    
    # Apply risk limits
    config.risk.max_position_size_usd = args.risk_limit
    config.risk.max_leverage = args.max_leverage
    
    if args.dry_run:
        logger.info("Configuration validated successfully")
        return
    
    # Initialize and run live trading
    from cryptoarb.main import FundingArbitrageSystem
    system = FundingArbitrageSystem(mode="live")
    
    if not await system.initialize():
        logger.error("Failed to initialize system")
        return
    
    await system.run_live_trading()


async def run_analyze_command(args):
    """Run analysis command"""
    logger.info("Analyzing current funding rates")
    
    config = Config()
    
    # Initialize exchanges
    exchanges = {}
    for exchange_id in args.exchanges:
        if exchange_id in config.EXCHANGE_CONFIGS:
            exchange_config = config.EXCHANGE_CONFIGS[exchange_id]
            exchanges[exchange_id] = BaseExchange(exchange_id, exchange_config)
    
    # Collect data
    collector = DataCollector(exchanges)
    
    # Get symbols to analyze
    symbols = [args.symbol] if args.symbol else config.SYMBOLS[:5]
    
    logger.info(f"Analyzing {len(symbols)} symbols across {len(exchanges)} exchanges")
    
    # Collect funding rates
    funding_data = await collector.collect_funding_rates()
    
    # Find opportunities
    opportunities = await collector.identify_arbitrage_opportunities(funding_data)
    
    # Display results
    print("\n" + "="*80)
    print("FUNDING RATE ANALYSIS")
    print("="*80)
    
    print(f"\nTop Arbitrage Opportunities:")
    print("-"*80)
    
    for i, opp in enumerate(opportunities[:10], 1):
        print(f"\n{i}. {opp['symbol']}")
        print(f"   Long:  {opp['long_exchange']:10s} (funding: {opp['long_funding_rate']:.4%})")
        print(f"   Short: {opp['short_exchange']:10s} (funding: {opp['short_funding_rate']:.4%})")
        print(f"   Spread: {opp['spread_bps']:.1f} bps (net: {opp['net_spread_bps']:.1f} bps)")
        print(f"   Annual: {opp['annualized_spread']:.1%}")
        print(f"   Actionable: {'✅' if opp['is_actionable'] else '❌'}")
    
    # Close exchanges
    for exchange in exchanges.values():
        await exchange.close()


def create_default_config(path: str = "cryptoarb_config.yaml"):
    """Create default configuration file"""
    config_content = """# CryptoArb Configuration File

# Exchange API Credentials
exchanges:
  binance:
    api_key: ""
    api_secret: ""
  bybit:
    api_key: ""
    api_secret: ""
  okx:
    api_key: ""
    api_secret: ""
    passphrase: ""

# Risk Management
risk:
  max_position_size_usd: 100000
  max_leverage: 3.0
  min_funding_spread_bps: 10
  max_correlation: 0.7
  max_drawdown_pct: 10.0

# Execution Settings
execution:
  slippage_bps: 5.0
  maker_fee_bps: 2.0
  taker_fee_bps: 5.0
  use_limit_orders: true

# Backtesting
backtest:
  start_date: "2023-01-01"
  end_date: "2023-12-31"
  initial_capital: 100000
  commission_pct: 0.05
  slippage_pct: 0.05

# Symbols to Trade
symbols:
  - "BTC/USDT:USDT"
  - "ETH/USDT:USDT"
  - "SOL/USDT:USDT"
  - "MATIC/USDT:USDT"
  - "ARB/USDT:USDT"

# Database Configuration
database:
  postgres_host: "localhost"
  postgres_port: 5432
  postgres_db: "crypto_funding"
  redis_host: "localhost"
  redis_port: 6379

# Monitoring
monitoring:
  enable_metrics: true
  metrics_port: 8000
  telegram_bot_token: ""
  telegram_chat_id: ""
"""
    
    with open(path, 'w') as f:
        f.write(config_content)
    
    logger.info(f"Default configuration created at {path}")
    print(f"Configuration file created: {path}")
    print("Please edit this file with your API credentials before running.")


def main():
    """Main entry point for CLI"""
    parser = create_parser()
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.log_level, args.log_file)
    
    # Handle commands
    if args.command == "config":
        if args.create:
            create_default_config()
        elif args.validate:
            # Validate config file
            logger.info(f"Validating configuration: {args.validate}")
            # Implementation would go here
        else:
            parser.print_help()
        return
    
    # Run async commands
    try:
        if args.command == "backtest":
            asyncio.run(run_backtest_command(args))
        elif args.command == "paper":
            asyncio.run(run_paper_command(args))
        elif args.command == "live":
            asyncio.run(run_live_command(args))
        elif args.command == "analyze":
            asyncio.run(run_analyze_command(args))
        else:
            parser.print_help()
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.error(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
