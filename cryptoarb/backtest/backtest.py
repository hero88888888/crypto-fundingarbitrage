"""
Backtesting framework for funding arbitrage strategy
"""
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from loguru import logger
import asyncio
from dataclasses import dataclass, field
import json

from config import Config
from strategy import FundingArbitrageStrategy
from risk_management import RiskManager


@dataclass
class BacktestResult:
    """Backtest result container"""
    start_date: datetime
    end_date: datetime
    initial_capital: float
    final_capital: float
    total_return: float
    annualized_return: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    avg_trade_return: float
    best_trade: float
    worst_trade: float
    avg_holding_time: float
    total_fees: float
    total_slippage: float
    profit_factor: float
    calmar_ratio: float
    sortino_ratio: float
    daily_returns: pd.Series
    equity_curve: pd.Series
    trade_history: pd.DataFrame
    

class FundingBacktester:
    """Backtesting engine for funding arbitrage"""
    
    def __init__(self, config: Config = Config()):
        """Initialize backtester"""
        self.config = config
        self.initial_capital = config.backtest.initial_capital
        self.start_date = pd.to_datetime(config.backtest.start_date)
        self.end_date = pd.to_datetime(config.backtest.end_date)
        
        # Backtesting parameters
        self.commission_pct = config.backtest.commission_pct / 100
        self.slippage_pct = config.backtest.slippage_pct / 100
        self.rebalance_frequency = config.backtest.rebalance_frequency
        
        # Data storage
        self.funding_data = {}
        self.price_data = {}
        self.trade_history = []
        self.equity_curve = []
        self.positions = {}
        
    async def load_historical_data(
        self,
        symbols: List[str],
        exchanges: List[str]
    ) -> bool:
        """Load historical funding and price data"""
        try:
            logger.info(f"Loading historical data from {self.start_date} to {self.end_date}")
            
            for symbol in symbols:
                self.funding_data[symbol] = {}
                self.price_data[symbol] = {}
                
                for exchange in exchanges:
                    # Load funding rates
                    funding_df = await self._load_funding_data(symbol, exchange)
                    if not funding_df.empty:
                        self.funding_data[symbol][exchange] = funding_df
                        
                    # Load price data
                    price_df = await self._load_price_data(symbol, exchange)
                    if not price_df.empty:
                        self.price_data[symbol][exchange] = price_df
                        
            logger.info("Historical data loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error loading historical data: {e}")
            return False
            
    async def _load_funding_data(self, symbol: str, exchange: str) -> pd.DataFrame:
        """Load funding rate data for a symbol/exchange pair"""
        # In production, this would load from database or API
        # For now, generate synthetic data for testing
        
        dates = pd.date_range(self.start_date, self.end_date, freq='8H')
        
        # Generate realistic funding rates
        base_rate = np.random.uniform(-0.001, 0.003)
        volatility = 0.0002
        funding_rates = []
        
        current_rate = base_rate
        for _ in dates:
            # Mean-reverting random walk
            change = np.random.normal(0, volatility)
            current_rate = 0.9 * current_rate + 0.1 * base_rate + change
            current_rate = np.clip(current_rate, -0.01, 0.01)  # Cap at ±1%
            funding_rates.append(current_rate)
            
        df = pd.DataFrame({
            'timestamp': dates,
            'funding_rate': funding_rates,
            'annualized_rate': [r * 3 * 365 for r in funding_rates]
        })
        
        df.set_index('timestamp', inplace=True)
        return df
        
    async def _load_price_data(self, symbol: str, exchange: str) -> pd.DataFrame:
        """Load price data for a symbol/exchange pair"""
        # Generate synthetic price data
        dates = pd.date_range(self.start_date, self.end_date, freq='1H')
        
        # Generate realistic prices
        initial_price = 50000 if 'BTC' in symbol else 3000 if 'ETH' in symbol else 100
        returns = np.random.normal(0, 0.02, len(dates))
        prices = initial_price * np.exp(np.cumsum(returns))
        
        # Add bid-ask spread
        spread_bps = np.random.uniform(2, 10, len(dates))
        
        df = pd.DataFrame({
            'timestamp': dates,
            'mid_price': prices,
            'bid': prices * (1 - spread_bps / 20000),
            'ask': prices * (1 + spread_bps / 20000),
            'spread_bps': spread_bps,
            'volume': np.random.uniform(1000000, 10000000, len(dates))
        })
        
        df.set_index('timestamp', inplace=True)
        return df
        
    async def run_backtest(
        self,
        strategy: FundingArbitrageStrategy,
        risk_manager: RiskManager
    ) -> BacktestResult:
        """Run backtest simulation"""
        logger.info("Starting backtest simulation")
        
        # Initialize tracking variables
        current_capital = self.initial_capital
        current_positions = {}
        trade_history = []
        equity_curve = []
        daily_returns = []
        
        # Generate trading dates
        trading_dates = pd.date_range(
            self.start_date,
            self.end_date,
            freq=self.rebalance_frequency
        )
        
        prev_capital = current_capital
        
        for current_date in trading_dates:
            # Get current market data
            market_data = self._get_market_snapshot(current_date)
            
            if not market_data:
                continue
                
            # Update existing positions
            position_pnl = self._update_positions(
                current_positions,
                market_data,
                current_date
            )
            
            # Close positions if needed
            closed_pnl = self._check_exit_conditions(
                current_positions,
                market_data,
                current_date,
                trade_history
            )
            
            # Update capital
            current_capital += position_pnl + closed_pnl
            
            # Find new opportunities
            opportunities = self._find_opportunities(market_data)
            
            # Generate signals
            for opp in opportunities[:3]:  # Limit to top 3 opportunities
                if len(current_positions) >= 10:  # Position limit
                    break
                    
                # Check if we can take position
                if current_capital < 10000:  # Min capital requirement
                    break
                    
                # Create mock signal
                signal = await strategy.analyze_opportunity(opp, market_data)
                
                if signal and signal.recommended_size <= current_capital * 0.1:
                    # Execute trade (simulated)
                    position_id = f"{signal.symbol}_{current_date}"
                    
                    # Apply slippage and commission
                    entry_cost = signal.recommended_size * (self.commission_pct + self.slippage_pct)
                    
                    current_positions[position_id] = {
                        'signal': signal,
                        'entry_date': current_date,
                        'entry_cost': entry_cost,
                        'size': signal.recommended_size,
                        'pnl': 0
                    }
                    
                    current_capital -= entry_cost
                    
                    logger.debug(f"Opened position {position_id} at {current_date}")
                    
            # Track equity
            equity_curve.append({
                'date': current_date,
                'capital': current_capital,
                'positions': len(current_positions),
                'daily_pnl': current_capital - prev_capital
            })
            
            # Calculate daily return
            if prev_capital > 0:
                daily_return = (current_capital - prev_capital) / prev_capital
                daily_returns.append(daily_return)
                
            prev_capital = current_capital
            
        # Close all remaining positions
        for position_id, position in current_positions.items():
            market_data = self._get_market_snapshot(self.end_date)
            final_pnl = self._calculate_position_pnl(position, market_data, self.end_date)
            
            trade_history.append({
                'position_id': position_id,
                'symbol': position['signal'].symbol,
                'entry_date': position['entry_date'],
                'exit_date': self.end_date,
                'pnl': final_pnl,
                'return_pct': final_pnl / position['size'] * 100
            })
            
            current_capital += final_pnl
            
        # Calculate metrics
        result = self._calculate_metrics(
            current_capital,
            equity_curve,
            daily_returns,
            trade_history
        )
        
        logger.info(f"Backtest complete. Total return: {result.total_return:.2%}")
        
        return result
        
    def _get_market_snapshot(self, date: datetime) -> Dict:
        """Get market data snapshot for a specific date"""
        snapshot = {}
        
        for symbol in self.funding_data:
            snapshot[symbol] = {}
            
            for exchange in self.funding_data[symbol]:
                # Get funding rate
                funding_df = self.funding_data[symbol][exchange]
                if date in funding_df.index:
                    funding = funding_df.loc[date]
                else:
                    # Find nearest date
                    nearest_idx = funding_df.index.get_indexer([date], method='nearest')[0]
                    if nearest_idx < len(funding_df):
                        funding = funding_df.iloc[nearest_idx]
                    else:
                        continue
                        
                # Get price
                price_df = self.price_data[symbol][exchange]
                if date in price_df.index:
                    price = price_df.loc[date]
                else:
                    nearest_idx = price_df.index.get_indexer([date], method='nearest')[0]
                    if nearest_idx < len(price_df):
                        price = price_df.iloc[nearest_idx]
                    else:
                        continue
                        
                snapshot[symbol][exchange] = {
                    'funding_rate': funding['funding_rate'],
                    'annualized_rate': funding['annualized_rate'],
                    'mid_price': price['mid_price'],
                    'bid': price['bid'],
                    'ask': price['ask'],
                    'spread_bps': price['spread_bps']
                }
                
        return snapshot
        
    def _find_opportunities(self, market_data: Dict) -> List[Dict]:
        """Find arbitrage opportunities in market data"""
        opportunities = []
        
        for symbol in market_data:
            exchanges = list(market_data[symbol].keys())
            
            if len(exchanges) < 2:
                continue
                
            # Find best and worst funding rates
            for i in range(len(exchanges)):
                for j in range(i + 1, len(exchanges)):
                    ex1, ex2 = exchanges[i], exchanges[j]
                    data1 = market_data[symbol][ex1]
                    data2 = market_data[symbol][ex2]
                    
                    # Calculate spread
                    spread = abs(data1['funding_rate'] - data2['funding_rate'])
                    spread_bps = spread * 10000
                    
                    # Identify long and short sides
                    if data1['funding_rate'] < data2['funding_rate']:
                        long_ex, short_ex = ex1, ex2
                        long_data, short_data = data1, data2
                    else:
                        long_ex, short_ex = ex2, ex1
                        long_data, short_data = data2, data1
                        
                    # Calculate execution cost
                    exec_cost = (long_data['spread_bps'] + short_data['spread_bps']) / 2
                    exec_cost += 5  # Add 5bps for fees
                    
                    net_spread = spread_bps - exec_cost
                    
                    if net_spread > 10:  # Minimum 10bps net spread
                        opportunities.append({
                            'symbol': symbol,
                            'long_exchange': long_ex,
                            'short_exchange': short_ex,
                            'long_funding_rate': long_data['funding_rate'],
                            'short_funding_rate': short_data['funding_rate'],
                            'spread_bps': spread_bps,
                            'net_spread_bps': net_spread,
                            'long_price': long_data['mid_price'],
                            'short_price': short_data['mid_price'],
                            'price_divergence_bps': abs(long_data['mid_price'] - short_data['mid_price']) / 
                                                   long_data['mid_price'] * 10000,
                            'execution_cost_bps': exec_cost,
                            'annualized_spread': spread * 3 * 365
                        })
                        
        # Sort by net spread
        opportunities.sort(key=lambda x: x['net_spread_bps'], reverse=True)
        
        return opportunities
        
    def _update_positions(
        self,
        positions: Dict,
        market_data: Dict,
        current_date: datetime
    ) -> float:
        """Update position P&L"""
        total_pnl = 0
        
        for position_id, position in positions.items():
            pnl = self._calculate_position_pnl(position, market_data, current_date)
            position['pnl'] = pnl
            # Don't add to total here as we'll realize it on close
            
        return total_pnl
        
    def _calculate_position_pnl(
        self,
        position: Dict,
        market_data: Dict,
        current_date: datetime
    ) -> float:
        """Calculate P&L for a position"""
        signal = position['signal']
        
        # Get current market data
        if signal.symbol not in market_data:
            return 0
            
        long_data = market_data[signal.symbol].get(signal.long_exchange, {})
        short_data = market_data[signal.symbol].get(signal.short_exchange, {})
        
        if not long_data or not short_data:
            return 0
            
        # Calculate funding P&L
        hours_held = (current_date - position['entry_date']).total_seconds() / 3600
        funding_periods = hours_held / 8  # 8-hour funding intervals
        
        funding_pnl = position['size'] * funding_periods * (
            short_data['funding_rate'] - long_data['funding_rate']
        )
        
        # Calculate price P&L (if we were to close now)
        long_price_change = (long_data['mid_price'] - signal.entry_prices['long']) / signal.entry_prices['long']
        short_price_change = (signal.entry_prices['short'] - short_data['mid_price']) / signal.entry_prices['short']
        
        price_pnl = position['size'] * (long_price_change + short_price_change) / 2
        
        # Total P&L minus costs
        total_pnl = funding_pnl + price_pnl - position['entry_cost']
        
        return total_pnl
        
    def _check_exit_conditions(
        self,
        positions: Dict,
        market_data: Dict,
        current_date: datetime,
        trade_history: List
    ) -> float:
        """Check and execute position exits"""
        total_realized_pnl = 0
        positions_to_close = []
        
        for position_id, position in positions.items():
            signal = position['signal']
            
            # Time-based exit
            hours_held = (current_date - position['entry_date']).total_seconds() / 3600
            
            should_close = False
            exit_reason = ""
            
            if hours_held >= signal.holding_period_hours:
                should_close = True
                exit_reason = "time_limit"
            elif position['pnl'] < -position['size'] * 0.02:  # 2% stop loss
                should_close = True
                exit_reason = "stop_loss"
            elif position['pnl'] > position['size'] * 0.05:  # 5% take profit
                should_close = True
                exit_reason = "take_profit"
                
            if should_close:
                # Apply exit costs
                exit_cost = position['size'] * (self.commission_pct + self.slippage_pct)
                final_pnl = position['pnl'] - exit_cost
                
                trade_history.append({
                    'position_id': position_id,
                    'symbol': signal.symbol,
                    'entry_date': position['entry_date'],
                    'exit_date': current_date,
                    'holding_hours': hours_held,
                    'pnl': final_pnl,
                    'return_pct': final_pnl / position['size'] * 100,
                    'exit_reason': exit_reason
                })
                
                total_realized_pnl += final_pnl
                positions_to_close.append(position_id)
                
        # Remove closed positions
        for position_id in positions_to_close:
            del positions[position_id]
            
        return total_realized_pnl
        
    def _calculate_metrics(
        self,
        final_capital: float,
        equity_curve: List[Dict],
        daily_returns: List[float],
        trade_history: List[Dict]
    ) -> BacktestResult:
        """Calculate backtest metrics"""
        # Convert to DataFrames
        equity_df = pd.DataFrame(equity_curve)
        equity_df.set_index('date', inplace=True)
        
        trades_df = pd.DataFrame(trade_history) if trade_history else pd.DataFrame()
        
        # Calculate returns
        total_return = (final_capital - self.initial_capital) / self.initial_capital
        
        # Annualized return
        days = (self.end_date - self.start_date).days
        years = days / 365
        annualized_return = (1 + total_return) ** (1 / years) - 1 if years > 0 else 0
        
        # Risk metrics
        if daily_returns:
            daily_returns_array = np.array(daily_returns)
            sharpe_ratio = np.mean(daily_returns_array) / np.std(daily_returns_array) * np.sqrt(252) if np.std(daily_returns_array) > 0 else 0
            
            # Sortino ratio (downside deviation)
            downside_returns = daily_returns_array[daily_returns_array < 0]
            downside_std = np.std(downside_returns) if len(downside_returns) > 0 else 0
            sortino_ratio = np.mean(daily_returns_array) / downside_std * np.sqrt(252) if downside_std > 0 else 0
        else:
            sharpe_ratio = 0
            sortino_ratio = 0
            
        # Drawdown calculation
        equity_series = equity_df['capital']
        rolling_max = equity_series.expanding().max()
        drawdown = (equity_series - rolling_max) / rolling_max
        max_drawdown = abs(drawdown.min()) if not drawdown.empty else 0
        
        # Trade statistics
        if not trades_df.empty:
            winning_trades = len(trades_df[trades_df['pnl'] > 0])
            losing_trades = len(trades_df[trades_df['pnl'] < 0])
            total_trades = len(trades_df)
            win_rate = winning_trades / total_trades if total_trades > 0 else 0
            
            avg_trade_return = trades_df['return_pct'].mean() if 'return_pct' in trades_df else 0
            best_trade = trades_df['pnl'].max()
            worst_trade = trades_df['pnl'].min()
            avg_holding_time = trades_df['holding_hours'].mean() if 'holding_hours' in trades_df else 0
            
            # Profit factor
            gross_profit = trades_df[trades_df['pnl'] > 0]['pnl'].sum()
            gross_loss = abs(trades_df[trades_df['pnl'] < 0]['pnl'].sum())
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else 0
        else:
            winning_trades = losing_trades = total_trades = 0
            win_rate = avg_trade_return = best_trade = worst_trade = avg_holding_time = profit_factor = 0
            
        # Calmar ratio
        calmar_ratio = annualized_return / max_drawdown if max_drawdown > 0 else 0
        
        # Calculate total costs
        total_fees = sum(t.get('entry_cost', 0) for t in trade_history)
        total_slippage = total_fees * 0.5  # Assume half of costs are slippage
        
        return BacktestResult(
            start_date=self.start_date,
            end_date=self.end_date,
            initial_capital=self.initial_capital,
            final_capital=final_capital,
            total_return=total_return,
            annualized_return=annualized_return,
            sharpe_ratio=sharpe_ratio,
            max_drawdown=max_drawdown,
            win_rate=win_rate,
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            avg_trade_return=avg_trade_return,
            best_trade=best_trade,
            worst_trade=worst_trade,
            avg_holding_time=avg_holding_time,
            total_fees=total_fees,
            total_slippage=total_slippage,
            profit_factor=profit_factor,
            calmar_ratio=calmar_ratio,
            sortino_ratio=sortino_ratio,
            daily_returns=pd.Series(daily_returns) if daily_returns else pd.Series(),
            equity_curve=equity_series if not equity_df.empty else pd.Series(),
            trade_history=trades_df
        )
        
    def generate_report(self, result: BacktestResult) -> str:
        """Generate backtest report"""
        report = f"""
        ===== Funding Arbitrage Backtest Report =====
        
        Period: {result.start_date.strftime('%Y-%m-%d')} to {result.end_date.strftime('%Y-%m-%d')}
        
        === Returns ===
        Initial Capital: ${result.initial_capital:,.2f}
        Final Capital: ${result.final_capital:,.2f}
        Total Return: {result.total_return:.2%}
        Annualized Return: {result.annualized_return:.2%}
        
        === Risk Metrics ===
        Sharpe Ratio: {result.sharpe_ratio:.2f}
        Sortino Ratio: {result.sortino_ratio:.2f}
        Max Drawdown: {result.max_drawdown:.2%}
        Calmar Ratio: {result.calmar_ratio:.2f}
        Profit Factor: {result.profit_factor:.2f}
        
        === Trade Statistics ===
        Total Trades: {result.total_trades}
        Winning Trades: {result.winning_trades}
        Losing Trades: {result.losing_trades}
        Win Rate: {result.win_rate:.2%}
        Avg Trade Return: {result.avg_trade_return:.2f}%
        Best Trade: ${result.best_trade:,.2f}
        Worst Trade: ${result.worst_trade:,.2f}
        Avg Holding Time: {result.avg_holding_time:.1f} hours
        
        === Costs ===
        Total Fees: ${result.total_fees:,.2f}
        Total Slippage: ${result.total_slippage:,.2f}
        
        """
        
        return report
