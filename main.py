"""
Main entry point for crypto funding arbitrage system
"""
import asyncio
import sys
from datetime import datetime
import argparse
from loguru import logger
from typing import Dict

from config import Config
from exchanges.base import BaseExchange
from data_collection import DataCollector
from strategy import FundingArbitrageStrategy
from risk_management import RiskManager
from backtest import FundingBacktester
from monitoring import Monitor, Dashboard


class FundingArbitrageSystem:
    """Main system orchestrator"""
    
    def __init__(self, mode: str = "live"):
        """Initialize the system"""
        self.mode = mode
        self.config = Config()
        self.exchanges = {}
        self.data_collector = None
        self.strategy = None
        self.risk_manager = None
        self.monitor = None
        self.is_running = False
        
        # Configure logging
        logger.remove()
        logger.add(
            sys.stderr,
            format=Config.LOG_FORMAT,
            level=Config.LOG_LEVEL
        )
        logger.add(
            "logs/funding_arbitrage_{time}.log",
            rotation="1 day",
            retention="7 days",
            level="DEBUG"
        )
        
    async def initialize(self):
        """Initialize all components"""
        logger.info(f"Initializing Funding Arbitrage System in {self.mode} mode")
        
        # Validate configuration
        if not self.config.validate_config():
            logger.error("Invalid configuration")
            return False
            
        # Initialize exchanges
        await self._initialize_exchanges()
        
        # Initialize components
        self.risk_manager = RiskManager(
            initial_capital=self.config.backtest.initial_capital
        )
        
        self.data_collector = DataCollector(self.exchanges)
        
        self.strategy = FundingArbitrageStrategy(
            exchanges=self.exchanges,
            risk_manager=self.risk_manager
        )
        
        self.monitor = Monitor(
            strategy=self.strategy,
            risk_manager=self.risk_manager,
            data_collector=self.data_collector
        )
        
        logger.info("System initialization complete")
        return True
        
    async def _initialize_exchanges(self):
        """Initialize exchange connections"""
        for exchange_id in self.config.EXCHANGES:
            try:
                config = self.config.EXCHANGE_CONFIGS[exchange_id]
                
                # Skip if no credentials
                if not config.get('api_key'):
                    logger.warning(f"Skipping {exchange_id}: No API credentials")
                    continue
                    
                # Create exchange instance
                exchange = BaseExchange(exchange_id, config)
                self.exchanges[exchange_id] = exchange
                
                logger.info(f"Initialized {exchange_id} exchange")
                
            except Exception as e:
                logger.error(f"Failed to initialize {exchange_id}: {e}")
                
    async def run_live_trading(self):
        """Run live trading mode"""
        logger.info("Starting live trading mode")
        self.is_running = True
        
        # Start monitoring
        monitor_task = asyncio.create_task(self.monitor.start())
        
        # Start data collection
        data_task = asyncio.create_task(self._collect_data_loop())
        
        # Start strategy execution
        strategy_task = asyncio.create_task(self._execute_strategy_loop())
        
        # Start position monitoring
        position_task = asyncio.create_task(self.strategy.monitor_positions())
        
        # Start streaming data
        stream_task = asyncio.create_task(self._stream_data())
        
        try:
            # Run until interrupted
            await asyncio.gather(
                monitor_task,
                data_task,
                strategy_task,
                position_task,
                stream_task
            )
            
        except KeyboardInterrupt:
            logger.info("Shutting down...")
            self.is_running = False
            
        finally:
            await self.shutdown()
            
    async def _collect_data_loop(self):
        """Continuous data collection loop"""
        while self.is_running:
            try:
                # Collect funding rates
                funding_data = await self.data_collector.collect_funding_rates()
                
                # Identify opportunities
                opportunities = await self.data_collector.identify_arbitrage_opportunities(funding_data)
                
                # Log top opportunities
                if opportunities:
                    top_opp = opportunities[0]
                    logger.info(
                        f"Top opportunity: {top_opp['symbol']} "
                        f"{top_opp['long_exchange']}/{top_opp['short_exchange']} "
                        f"spread: {top_opp['net_spread_bps']:.2f}bps"
                    )
                    
                # Sleep for collection interval
                await asyncio.sleep(60)  # Collect every minute
                
            except Exception as e:
                logger.error(f"Error in data collection loop: {e}")
                await asyncio.sleep(10)
                
    async def _execute_strategy_loop(self):
        """Strategy execution loop"""
        while self.is_running:
            try:
                # Get latest funding data
                funding_data = await self.data_collector.collect_funding_rates()
                
                # Find opportunities
                opportunities = await self.data_collector.identify_arbitrage_opportunities(funding_data)
                
                # Analyze and execute top opportunities
                for opp in opportunities[:5]:  # Analyze top 5
                    if not opp['is_actionable']:
                        continue
                        
                    # Generate signal
                    market_data = self._prepare_market_data(funding_data)
                    signal = await self.strategy.analyze_opportunity(opp, market_data)
                    
                    if signal:
                        # Execute signal
                        success = await self.strategy.execute_signal(signal)
                        
                        if success:
                            logger.info(f"Executed signal for {signal.symbol}")
                            # Send notification
                            await self.monitor.send_trade_notification(signal)
                            
                # Sleep for execution interval
                await asyncio.sleep(300)  # Execute every 5 minutes
                
            except Exception as e:
                logger.error(f"Error in strategy execution loop: {e}")
                await asyncio.sleep(30)
                
    async def _stream_data(self):
        """Stream real-time data"""
        async def funding_callback(data):
            """Handle funding rate updates"""
            logger.debug(f"Funding update: {data['exchange']} {data['symbol']} {data['rate']}")
            
        async def orderbook_callback(data):
            """Handle orderbook updates"""
            logger.debug(f"Orderbook update: {data['exchange']} {data['symbol']} bid:{data['bid']} ask:{data['ask']}")
            
        # Start streaming from all exchanges
        tasks = []
        for exchange_id, exchange in self.exchanges.items():
            tasks.append(
                exchange.stream_funding_rates(self.config.SYMBOLS, funding_callback)
            )
            tasks.append(
                exchange.stream_orderbooks(self.config.SYMBOLS, orderbook_callback)
            )
            
        await asyncio.gather(*tasks, return_exceptions=True)
        
    def _prepare_market_data(self, funding_data: Dict) -> Dict:
        """Prepare market data for strategy"""
        market_data = {}
        
        # Add historical statistics
        for key, data in funding_data.items():
            if 'error' not in data:
                exchange, symbol = key.split(':')
                stats = self.data_collector.get_funding_statistics(symbol, exchange, days=7)
                market_data[f"{exchange}_stats"] = stats
                
        return market_data
        
    async def run_backtest(self):
        """Run backtesting mode"""
        logger.info("Starting backtest mode")
        
        # Initialize backtester
        backtester = FundingBacktester(self.config)
        
        # Load historical data
        success = await backtester.load_historical_data(
            symbols=self.config.SYMBOLS,
            exchanges=self.config.EXCHANGES
        )
        
        if not success:
            logger.error("Failed to load historical data")
            return
            
        # Run backtest
        result = await backtester.run_backtest(
            strategy=self.strategy,
            risk_manager=self.risk_manager
        )
        
        # Generate and print report
        report = backtester.generate_report(result)
        print(report)
        
        # Save results
        self._save_backtest_results(result)
        
    def _save_backtest_results(self, result):
        """Save backtest results to file"""
        import json
        
        # Prepare results for JSON serialization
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
            'profit_factor': result.profit_factor,
            'calmar_ratio': result.calmar_ratio
        }
        
        # Save to file
        filename = f"backtest_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(f"results/{filename}", 'w') as f:
            json.dump(results_dict, f, indent=2)
            
        logger.info(f"Backtest results saved to {filename}")
        
    async def run_paper_trading(self):
        """Run paper trading mode"""
        logger.info("Starting paper trading mode")
        
        # Use live data but simulated execution
        self.strategy.paper_trading = True
        
        # Run similar to live trading but with simulated orders
        await self.run_live_trading()
        
    async def shutdown(self):
        """Cleanup and shutdown"""
        logger.info("Shutting down system...")
        
        # Close exchange connections
        for exchange in self.exchanges.values():
            await exchange.close()
            
        # Save final state
        risk_report = self.risk_manager.get_risk_report()
        logger.info(f"Final risk report: {risk_report}")
        
        # Stop monitoring
        if self.monitor:
            await self.monitor.stop()
            
        logger.info("System shutdown complete")
        

async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Crypto Funding Arbitrage System")
    parser.add_argument(
        "--mode",
        choices=["live", "paper", "backtest"],
        default="paper",
        help="Trading mode"
    )
    parser.add_argument(
        "--dashboard",
        action="store_true",
        help="Launch monitoring dashboard"
    )
    
    args = parser.parse_args()
    
    # Create system instance
    system = FundingArbitrageSystem(mode=args.mode)
    
    # Initialize system
    if not await system.initialize():
        logger.error("Failed to initialize system")
        return
        
    # Launch dashboard if requested
    if args.dashboard:
        dashboard = Dashboard(system)
        dashboard_task = asyncio.create_task(dashboard.run())
        
    # Run based on mode
    if args.mode == "live":
        await system.run_live_trading()
    elif args.mode == "paper":
        await system.run_paper_trading()
    elif args.mode == "backtest":
        await system.run_backtest()
        
    logger.info("Program completed")
    

if __name__ == "__main__":
    # Create results directory
    import os
    os.makedirs("results", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    
    # Run main
    asyncio.run(main())
