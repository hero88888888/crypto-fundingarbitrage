"""
Funding arbitrage strategy implementation
"""
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from loguru import logger
from dataclasses import dataclass
import asyncio

from config import Config
from exchanges.base import BaseExchange
from risk_management import RiskManager, Position


@dataclass
class Signal:
    """Trading signal"""
    timestamp: datetime
    symbol: str
    long_exchange: str
    short_exchange: str
    long_funding_rate: float
    short_funding_rate: float
    spread_bps: float
    net_spread_bps: float
    signal_strength: float
    recommended_size: float
    entry_prices: Dict[str, float]
    stop_loss: float
    take_profit: float
    holding_period_hours: int
    confidence: float


class FundingArbitrageStrategy:
    """Main funding arbitrage strategy"""
    
    def __init__(
        self,
        exchanges: Dict[str, BaseExchange],
        risk_manager: RiskManager
    ):
        """Initialize strategy"""
        self.exchanges = exchanges
        self.risk_manager = risk_manager
        self.active_positions = {}
        self.pending_signals = []
        self.historical_performance = []
        
        # Strategy parameters
        self.min_spread_bps = Config.risk.min_funding_spread_bps
        self.min_confidence = 0.6
        self.max_price_divergence_bps = 50
        self.rebalance_threshold_bps = 30
        self.funding_interval_hours = 8
        
    async def analyze_opportunity(
        self,
        opportunity: Dict,
        market_data: Dict
    ) -> Optional[Signal]:
        """Analyze arbitrage opportunity and generate signal"""
        try:
            # Validate opportunity
            if not self._validate_opportunity(opportunity):
                return None
                
            # Calculate signal metrics
            signal_strength = self._calculate_signal_strength(opportunity)
            confidence = self._calculate_confidence(opportunity, market_data)
            
            # Check if meets minimum requirements
            if signal_strength < 0.5 or confidence < self.min_confidence:
                return None
                
            # Calculate position sizing
            position_size = self.risk_manager.calculate_position_size(
                opportunity['net_spread_bps'],
                opportunity.get('volatility', 0.02)
            )
            
            # Determine entry and exit levels
            entry_prices = {
                'long': opportunity['long_price'],
                'short': opportunity['short_price']
            }
            
            # Calculate stop loss based on funding spread
            stop_loss_spread = opportunity['spread_bps'] * 0.5
            take_profit_spread = opportunity['spread_bps'] * 1.5
            
            # Estimate holding period
            holding_period = self._estimate_holding_period(opportunity)
            
            # Create signal
            signal = Signal(
                timestamp=datetime.now(),
                symbol=opportunity['symbol'],
                long_exchange=opportunity['long_exchange'],
                short_exchange=opportunity['short_exchange'],
                long_funding_rate=opportunity['long_funding_rate'],
                short_funding_rate=opportunity['short_funding_rate'],
                spread_bps=opportunity['spread_bps'],
                net_spread_bps=opportunity['net_spread_bps'],
                signal_strength=signal_strength,
                recommended_size=position_size,
                entry_prices=entry_prices,
                stop_loss=stop_loss_spread,
                take_profit=take_profit_spread,
                holding_period_hours=holding_period,
                confidence=confidence
            )
            
            logger.info(f"Generated signal for {signal.symbol}: spread={signal.spread_bps:.2f}bps, confidence={signal.confidence:.2f}")
            
            return signal
            
        except Exception as e:
            logger.error(f"Error analyzing opportunity: {e}")
            return None
            
    def _validate_opportunity(self, opportunity: Dict) -> bool:
        """Validate if opportunity meets criteria"""
        # Check minimum spread
        if opportunity['net_spread_bps'] < self.min_spread_bps:
            return False
            
        # Check price divergence
        if opportunity['price_divergence_bps'] > self.max_price_divergence_bps:
            return False
            
        # Check if exchanges are available
        if opportunity['long_exchange'] not in self.exchanges:
            return False
        if opportunity['short_exchange'] not in self.exchanges:
            return False
            
        return True
        
    def _calculate_signal_strength(self, opportunity: Dict) -> float:
        """Calculate signal strength (0-1)"""
        # Base strength from spread
        spread_strength = min(opportunity['net_spread_bps'] / 100, 1.0)
        
        # Adjust for price divergence
        price_div_penalty = min(opportunity['price_divergence_bps'] / 50, 1.0)
        price_adjusted = spread_strength * (1 - price_div_penalty * 0.5)
        
        # Adjust for annualized return
        annual_return = opportunity['annualized_spread']
        return_strength = min(annual_return / 0.5, 1.0)  # 50% annual as max
        
        # Combine factors
        signal_strength = (price_adjusted * 0.6 + return_strength * 0.4)
        
        return signal_strength
        
    def _calculate_confidence(self, opportunity: Dict, market_data: Dict) -> float:
        """Calculate confidence level for the signal"""
        confidence_factors = []
        
        # Factor 1: Spread consistency
        if 'spread_history' in market_data:
            spread_std = np.std(market_data['spread_history'])
            spread_mean = np.mean(market_data['spread_history'])
            if spread_std > 0:
                consistency = min(spread_mean / (spread_std * 2), 1.0)
                confidence_factors.append(consistency)
            else:
                confidence_factors.append(0.8)
        else:
            confidence_factors.append(0.6)
            
        # Factor 2: Liquidity
        long_liquidity = market_data.get(f"{opportunity['long_exchange']}_liquidity", 0.5)
        short_liquidity = market_data.get(f"{opportunity['short_exchange']}_liquidity", 0.5)
        liquidity_score = min(long_liquidity, short_liquidity)
        confidence_factors.append(liquidity_score)
        
        # Factor 3: Historical success rate
        historical_success = self._get_historical_success_rate(
            opportunity['symbol'],
            opportunity['long_exchange'],
            opportunity['short_exchange']
        )
        confidence_factors.append(historical_success)
        
        # Weight average
        weights = [0.4, 0.3, 0.3]
        confidence = sum(f * w for f, w in zip(confidence_factors, weights))
        
        return confidence
        
    def _estimate_holding_period(self, opportunity: Dict) -> int:
        """Estimate optimal holding period in hours"""
        # Base holding period is one funding interval
        base_period = self.funding_interval_hours
        
        # Adjust based on spread size
        if opportunity['spread_bps'] > 50:
            # Large spread, may close quickly
            return base_period
        elif opportunity['spread_bps'] > 25:
            # Medium spread, hold for 2 intervals
            return base_period * 2
        else:
            # Small spread, may need 3 intervals
            return base_period * 3
            
    def _get_historical_success_rate(
        self,
        symbol: str,
        long_exchange: str,
        short_exchange: str
    ) -> float:
        """Get historical success rate for this pair"""
        relevant_trades = [
            t for t in self.historical_performance
            if t['symbol'] == symbol
            and t['long_exchange'] == long_exchange
            and t['short_exchange'] == short_exchange
        ]
        
        if len(relevant_trades) < 5:
            return 0.5  # Default if not enough history
            
        successful = sum(1 for t in relevant_trades if t['pnl'] > 0)
        return successful / len(relevant_trades)
        
    async def execute_signal(self, signal: Signal) -> bool:
        """Execute trading signal"""
        try:
            logger.info(f"Executing signal for {signal.symbol}")
            
            # Check risk limits
            if not self.risk_manager.check_risk_limits(signal):
                logger.warning(f"Signal rejected by risk manager")
                return False
                
            # Prepare orders
            long_exchange = self.exchanges[signal.long_exchange]
            short_exchange = self.exchanges[signal.short_exchange]
            
            # Calculate actual position sizes
            position_value = signal.recommended_size
            long_size = position_value / signal.entry_prices['long']
            short_size = position_value / signal.entry_prices['short']
            
            # Place orders simultaneously
            long_order_task = long_exchange.place_order(
                signal.symbol,
                'buy',
                long_size,
                signal.entry_prices['long'] * 1.001,  # Slightly above mid for limit
                'limit'
            )
            
            short_order_task = short_exchange.place_order(
                signal.symbol,
                'sell',
                short_size,
                signal.entry_prices['short'] * 0.999,  # Slightly below mid for limit
                'limit'
            )
            
            # Execute both orders
            long_order, short_order = await asyncio.gather(
                long_order_task,
                short_order_task,
                return_exceptions=True
            )
            
            # Check if both orders succeeded
            if isinstance(long_order, Exception) or isinstance(short_order, Exception):
                logger.error(f"Failed to execute orders: long={long_order}, short={short_order}")
                # Cancel any successful order
                if not isinstance(long_order, Exception):
                    await long_exchange.cancel_order(long_order['id'], signal.symbol)
                if not isinstance(short_order, Exception):
                    await short_exchange.cancel_order(short_order['id'], signal.symbol)
                return False
                
            # Create position record
            position = Position(
                id=f"{signal.symbol}_{signal.timestamp.timestamp()}",
                symbol=signal.symbol,
                long_exchange=signal.long_exchange,
                short_exchange=signal.short_exchange,
                long_size=long_size,
                short_size=short_size,
                entry_time=datetime.now(),
                entry_prices={
                    'long': long_order['price'],
                    'short': short_order['price']
                },
                target_spread=signal.spread_bps,
                stop_loss=signal.stop_loss,
                take_profit=signal.take_profit
            )
            
            # Register with risk manager
            self.risk_manager.add_position(position)
            
            # Store in active positions
            self.active_positions[position.id] = {
                'position': position,
                'signal': signal,
                'long_order': long_order,
                'short_order': short_order
            }
            
            logger.info(f"Successfully executed arbitrage position: {position.id}")
            return True
            
        except Exception as e:
            logger.error(f"Error executing signal: {e}")
            return False
            
    async def monitor_positions(self):
        """Monitor and manage active positions"""
        while True:
            try:
                for position_id, position_data in list(self.active_positions.items()):
                    position = position_data['position']
                    signal = position_data['signal']
                    
                    # Fetch current market data
                    long_exchange = self.exchanges[position.long_exchange]
                    short_exchange = self.exchanges[position.short_exchange]
                    
                    long_funding = await long_exchange.fetch_funding_rate(position.symbol)
                    short_funding = await short_exchange.fetch_funding_rate(position.symbol)
                    
                    long_orderbook = await long_exchange.fetch_orderbook(position.symbol)
                    short_orderbook = await short_exchange.fetch_orderbook(position.symbol)
                    
                    if not all([long_funding, short_funding, long_orderbook, short_orderbook]):
                        continue
                        
                    # Calculate current spread
                    current_spread = (short_funding['rate'] - long_funding['rate']) * 10000
                    
                    # Calculate P&L
                    long_pnl = (long_orderbook['mid'] - position.entry_prices['long']) * position.long_size
                    short_pnl = (position.entry_prices['short'] - short_orderbook['mid']) * position.short_size
                    total_pnl = long_pnl + short_pnl
                    
                    # Check exit conditions
                    should_exit = False
                    exit_reason = ""
                    
                    # Stop loss
                    if current_spread < signal.stop_loss:
                        should_exit = True
                        exit_reason = "stop_loss"
                        
                    # Take profit
                    elif current_spread > signal.take_profit:
                        should_exit = True
                        exit_reason = "take_profit"
                        
                    # Time limit
                    elif (datetime.now() - position.entry_time).hours > signal.holding_period_hours:
                        should_exit = True
                        exit_reason = "time_limit"
                        
                    # Funding flip
                    elif current_spread < 0:
                        should_exit = True
                        exit_reason = "funding_flip"
                        
                    if should_exit:
                        await self.close_position(position_id, exit_reason)
                        
                # Sleep for monitoring interval
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error monitoring positions: {e}")
                await asyncio.sleep(10)
                
    async def close_position(self, position_id: str, reason: str):
        """Close an active position"""
        try:
            if position_id not in self.active_positions:
                logger.warning(f"Position {position_id} not found")
                return
                
            position_data = self.active_positions[position_id]
            position = position_data['position']
            
            logger.info(f"Closing position {position_id} due to {reason}")
            
            # Get exchanges
            long_exchange = self.exchanges[position.long_exchange]
            short_exchange = self.exchanges[position.short_exchange]
            
            # Place closing orders
            close_long_task = long_exchange.place_order(
                position.symbol,
                'sell',
                position.long_size,
                None,  # Market order for closing
                'market'
            )
            
            close_short_task = short_exchange.place_order(
                position.symbol,
                'buy',
                position.short_size,
                None,  # Market order for closing
                'market'
            )
            
            # Execute closing orders
            close_long, close_short = await asyncio.gather(
                close_long_task,
                close_short_task,
                return_exceptions=True
            )
            
            # Calculate final P&L
            if not isinstance(close_long, Exception) and not isinstance(close_short, Exception):
                long_pnl = (close_long['price'] - position.entry_prices['long']) * position.long_size
                short_pnl = (position.entry_prices['short'] - close_short['price']) * position.short_size
                total_pnl = long_pnl + short_pnl
                
                # Store performance
                self.historical_performance.append({
                    'position_id': position_id,
                    'symbol': position.symbol,
                    'long_exchange': position.long_exchange,
                    'short_exchange': position.short_exchange,
                    'entry_time': position.entry_time,
                    'exit_time': datetime.now(),
                    'pnl': total_pnl,
                    'exit_reason': reason
                })
                
                logger.info(f"Closed position {position_id} with P&L: ${total_pnl:.2f}")
                
            # Remove from active positions
            del self.active_positions[position_id]
            
            # Remove from risk manager
            self.risk_manager.remove_position(position_id)
            
        except Exception as e:
            logger.error(f"Error closing position {position_id}: {e}")
            
    async def rebalance_positions(self):
        """Rebalance active positions if needed"""
        for position_id, position_data in self.active_positions.items():
            position = position_data['position']
            
            try:
                # Get current prices
                long_exchange = self.exchanges[position.long_exchange]
                short_exchange = self.exchanges[position.short_exchange]
                
                long_orderbook = await long_exchange.fetch_orderbook(position.symbol)
                short_orderbook = await short_exchange.fetch_orderbook(position.symbol)
                
                if not long_orderbook or not short_orderbook:
                    continue
                    
                # Calculate current values
                long_value = position.long_size * long_orderbook['mid']
                short_value = position.short_size * short_orderbook['mid']
                
                # Check if rebalancing needed
                imbalance = abs(long_value - short_value) / min(long_value, short_value)
                
                if imbalance > self.rebalance_threshold_bps / 10000:
                    logger.info(f"Rebalancing position {position_id}, imbalance: {imbalance:.2%}")
                    
                    # Calculate rebalance amounts
                    target_value = (long_value + short_value) / 2
                    
                    if long_value > target_value:
                        # Reduce long position
                        reduce_size = (long_value - target_value) / long_orderbook['mid']
                        await long_exchange.place_order(
                            position.symbol,
                            'sell',
                            reduce_size,
                            None,
                            'market'
                        )
                    else:
                        # Reduce short position
                        reduce_size = (short_value - target_value) / short_orderbook['mid']
                        await short_exchange.place_order(
                            position.symbol,
                            'buy',
                            reduce_size,
                            None,
                            'market'
                        )
                        
            except Exception as e:
                logger.error(f"Error rebalancing position {position_id}: {e}")
                
    def get_performance_metrics(self) -> Dict:
        """Calculate performance metrics"""
        if not self.historical_performance:
            return {}
            
        df = pd.DataFrame(self.historical_performance)
        
        metrics = {
            'total_trades': len(df),
            'winning_trades': len(df[df['pnl'] > 0]),
            'losing_trades': len(df[df['pnl'] < 0]),
            'win_rate': len(df[df['pnl'] > 0]) / len(df) if len(df) > 0 else 0,
            'total_pnl': df['pnl'].sum(),
            'avg_pnl': df['pnl'].mean(),
            'max_pnl': df['pnl'].max(),
            'min_pnl': df['pnl'].min(),
            'sharpe_ratio': df['pnl'].mean() / df['pnl'].std() if df['pnl'].std() > 0 else 0,
            'avg_holding_time': (df['exit_time'] - df['entry_time']).mean().total_seconds() / 3600
        }
        
        # Exit reason breakdown
        exit_reasons = df['exit_reason'].value_counts().to_dict()
        metrics['exit_reasons'] = exit_reasons
        
        return metrics
