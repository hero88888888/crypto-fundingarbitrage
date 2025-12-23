"""
Risk management module for funding arbitrage
"""
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from loguru import logger
from dataclasses import dataclass, field
from scipy import stats

from config import Config


@dataclass
class Position:
    """Position data structure"""
    id: str
    symbol: str
    long_exchange: str
    short_exchange: str
    long_size: float
    short_size: float
    entry_time: datetime
    entry_prices: Dict[str, float]
    target_spread: float
    stop_loss: float
    take_profit: float
    current_pnl: float = 0
    max_pnl: float = 0
    min_pnl: float = 0
    

@dataclass
class RiskMetrics:
    """Risk metrics"""
    total_exposure: float
    position_count: int
    var_95: float
    var_99: float
    expected_shortfall: float
    max_drawdown: float
    current_drawdown: float
    correlation_risk: float
    concentration_risk: float
    liquidity_risk: float
    leverage: float
    margin_usage: float
    

class RiskManager:
    """Risk management system"""
    
    def __init__(self, initial_capital: float = 1000000):
        """Initialize risk manager"""
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.positions = {}
        self.historical_pnl = []
        self.risk_metrics = None
        self.peak_capital = initial_capital
        
        # Risk parameters from config
        self.max_position_size = Config.risk.max_position_size_usd
        self.max_leverage = Config.risk.max_leverage
        self.min_funding_spread = Config.risk.min_funding_spread_bps
        self.max_correlation = Config.risk.max_correlation
        self.var_confidence = Config.risk.var_confidence
        self.max_drawdown_pct = Config.risk.max_drawdown_pct
        
        # Position limits
        self.max_positions = 20
        self.max_position_pct = 0.1  # Max 10% per position
        self.max_exchange_exposure_pct = 0.3  # Max 30% per exchange
        self.max_symbol_exposure_pct = 0.2  # Max 20% per symbol
        
    def calculate_position_size(
        self,
        expected_return_bps: float,
        volatility: float,
        confidence: float = 0.7
    ) -> float:
        """Calculate optimal position size using Kelly Criterion"""
        # Convert basis points to decimal
        expected_return = expected_return_bps / 10000
        
        # Kelly fraction
        if volatility > 0:
            kelly_fraction = (expected_return * confidence) / (volatility ** 2)
        else:
            kelly_fraction = 0.1  # Default for zero volatility
            
        # Apply Kelly fraction cap (max 25% of capital)
        kelly_fraction = min(kelly_fraction, 0.25)
        
        # Calculate position size
        position_size = self.current_capital * kelly_fraction
        
        # Apply position limits
        position_size = min(position_size, self.max_position_size)
        position_size = min(position_size, self.current_capital * self.max_position_pct)
        
        # Check leverage constraint
        total_exposure = self.get_total_exposure() + position_size
        if total_exposure > self.current_capital * self.max_leverage:
            position_size = max(0, self.current_capital * self.max_leverage - self.get_total_exposure())
            
        return position_size
        
    def check_risk_limits(self, signal) -> bool:
        """Check if signal passes risk limits"""
        # Check drawdown limit
        if self.get_current_drawdown() > self.max_drawdown_pct:
            logger.warning(f"Drawdown limit exceeded: {self.get_current_drawdown():.1f}%")
            return False
            
        # Check position count
        if len(self.positions) >= self.max_positions:
            logger.warning(f"Max position count reached: {len(self.positions)}")
            return False
            
        # Check leverage
        total_exposure = self.get_total_exposure() + signal.recommended_size
        current_leverage = total_exposure / self.current_capital
        if current_leverage > self.max_leverage:
            logger.warning(f"Leverage limit exceeded: {current_leverage:.1f}x")
            return False
            
        # Check exchange concentration
        exchange_exposure = self.get_exchange_exposure(signal.long_exchange)
        exchange_exposure += self.get_exchange_exposure(signal.short_exchange)
        if exchange_exposure + signal.recommended_size > self.current_capital * self.max_exchange_exposure_pct * 2:
            logger.warning(f"Exchange concentration limit exceeded")
            return False
            
        # Check symbol concentration
        symbol_exposure = self.get_symbol_exposure(signal.symbol)
        if symbol_exposure + signal.recommended_size > self.current_capital * self.max_symbol_exposure_pct:
            logger.warning(f"Symbol concentration limit exceeded for {signal.symbol}")
            return False
            
        # Check correlation risk
        correlation_risk = self.calculate_correlation_risk(signal)
        if correlation_risk > self.max_correlation:
            logger.warning(f"Correlation risk too high: {correlation_risk:.2f}")
            return False
            
        return True
        
    def add_position(self, position: Position):
        """Add a new position"""
        self.positions[position.id] = position
        logger.info(f"Added position {position.id} to risk manager")
        self.update_risk_metrics()
        
    def remove_position(self, position_id: str):
        """Remove a position"""
        if position_id in self.positions:
            position = self.positions[position_id]
            # Update capital with realized PnL
            self.current_capital += position.current_pnl
            self.historical_pnl.append({
                'timestamp': datetime.now(),
                'pnl': position.current_pnl,
                'position_id': position_id
            })
            del self.positions[position_id]
            logger.info(f"Removed position {position_id} from risk manager")
            self.update_risk_metrics()
            
    def update_position_pnl(self, position_id: str, current_pnl: float):
        """Update position P&L"""
        if position_id in self.positions:
            position = self.positions[position_id]
            position.current_pnl = current_pnl
            position.max_pnl = max(position.max_pnl, current_pnl)
            position.min_pnl = min(position.min_pnl, current_pnl)
            
    def get_total_exposure(self) -> float:
        """Get total exposure across all positions"""
        total = 0
        for position in self.positions.values():
            # Use average of long and short sizes
            avg_size = (position.long_size * position.entry_prices['long'] + 
                       position.short_size * position.entry_prices['short']) / 2
            total += avg_size
        return total
        
    def get_exchange_exposure(self, exchange: str) -> float:
        """Get exposure for a specific exchange"""
        exposure = 0
        for position in self.positions.values():
            if position.long_exchange == exchange:
                exposure += position.long_size * position.entry_prices['long']
            if position.short_exchange == exchange:
                exposure += position.short_size * position.entry_prices['short']
        return exposure
        
    def get_symbol_exposure(self, symbol: str) -> float:
        """Get exposure for a specific symbol"""
        exposure = 0
        for position in self.positions.values():
            if position.symbol == symbol:
                avg_size = (position.long_size * position.entry_prices['long'] + 
                           position.short_size * position.entry_prices['short']) / 2
                exposure += avg_size
        return exposure
        
    def calculate_correlation_risk(self, signal) -> float:
        """Calculate correlation risk with existing positions"""
        if not self.positions:
            return 0
            
        correlations = []
        
        for position in self.positions.values():
            # Same symbol = high correlation
            if position.symbol == signal.symbol:
                correlations.append(0.9)
            # Same exchanges = medium correlation
            elif (position.long_exchange == signal.long_exchange or 
                  position.short_exchange == signal.short_exchange):
                correlations.append(0.5)
            else:
                # Different assets have some correlation
                correlations.append(0.3)
                
        return np.mean(correlations) if correlations else 0
        
    def calculate_var(self, confidence_level: float = 0.95) -> float:
        """Calculate Value at Risk"""
        if len(self.historical_pnl) < 20:
            # Not enough history, use position-based estimate
            return self.estimate_var_from_positions(confidence_level)
            
        # Historical VaR
        pnl_values = [p['pnl'] for p in self.historical_pnl]
        var = np.percentile(pnl_values, (1 - confidence_level) * 100)
        
        return abs(var)
        
    def estimate_var_from_positions(self, confidence_level: float = 0.95) -> float:
        """Estimate VaR from current positions"""
        if not self.positions:
            return 0
            
        # Assume normal distribution with conservative volatility
        total_exposure = self.get_total_exposure()
        daily_volatility = 0.02  # 2% daily volatility assumption
        
        # Z-score for confidence level
        z_score = stats.norm.ppf(1 - confidence_level)
        
        var = total_exposure * daily_volatility * abs(z_score)
        
        return var
        
    def calculate_expected_shortfall(self, confidence_level: float = 0.95) -> float:
        """Calculate Expected Shortfall (CVaR)"""
        if len(self.historical_pnl) < 20:
            # Use VaR estimate with multiplier
            return self.calculate_var(confidence_level) * 1.3
            
        pnl_values = [p['pnl'] for p in self.historical_pnl]
        var_threshold = np.percentile(pnl_values, (1 - confidence_level) * 100)
        
        # Average of losses beyond VaR
        tail_losses = [p for p in pnl_values if p < var_threshold]
        
        if tail_losses:
            expected_shortfall = abs(np.mean(tail_losses))
        else:
            expected_shortfall = abs(var_threshold)
            
        return expected_shortfall
        
    def get_current_drawdown(self) -> float:
        """Calculate current drawdown percentage"""
        self.peak_capital = max(self.peak_capital, self.current_capital)
        
        if self.peak_capital > 0:
            drawdown = (self.peak_capital - self.current_capital) / self.peak_capital * 100
        else:
            drawdown = 0
            
        return drawdown
        
    def calculate_max_drawdown(self) -> float:
        """Calculate maximum historical drawdown"""
        if not self.historical_pnl:
            return 0
            
        cumulative_pnl = []
        running_sum = 0
        
        for pnl in self.historical_pnl:
            running_sum += pnl['pnl']
            cumulative_pnl.append(running_sum)
            
        # Calculate drawdowns
        peak = cumulative_pnl[0]
        max_dd = 0
        
        for value in cumulative_pnl:
            peak = max(peak, value)
            drawdown = (peak - value) / (self.initial_capital + peak) if (self.initial_capital + peak) > 0 else 0
            max_dd = max(max_dd, drawdown)
            
        return max_dd * 100
        
    def calculate_sharpe_ratio(self, risk_free_rate: float = 0.02) -> float:
        """Calculate Sharpe ratio"""
        if len(self.historical_pnl) < 2:
            return 0
            
        pnl_values = [p['pnl'] for p in self.historical_pnl]
        returns = np.array(pnl_values) / self.initial_capital
        
        # Annualized Sharpe (assuming daily returns)
        excess_returns = returns - risk_free_rate / 365
        
        if np.std(excess_returns) > 0:
            sharpe = np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(365)
        else:
            sharpe = 0
            
        return sharpe
        
    def update_risk_metrics(self):
        """Update all risk metrics"""
        self.risk_metrics = RiskMetrics(
            total_exposure=self.get_total_exposure(),
            position_count=len(self.positions),
            var_95=self.calculate_var(0.95),
            var_99=self.calculate_var(0.99),
            expected_shortfall=self.calculate_expected_shortfall(0.95),
            max_drawdown=self.calculate_max_drawdown(),
            current_drawdown=self.get_current_drawdown(),
            correlation_risk=self.calculate_portfolio_correlation(),
            concentration_risk=self.calculate_concentration_risk(),
            liquidity_risk=self.estimate_liquidity_risk(),
            leverage=self.get_total_exposure() / self.current_capital if self.current_capital > 0 else 0,
            margin_usage=self.calculate_margin_usage()
        )
        
    def calculate_portfolio_correlation(self) -> float:
        """Calculate overall portfolio correlation"""
        if len(self.positions) < 2:
            return 0
            
        # Build correlation matrix
        symbols = list(set(p.symbol for p in self.positions.values()))
        
        if len(symbols) == 1:
            return 1.0  # All same symbol
            
        # Simplified correlation calculation
        unique_symbols = len(symbols)
        correlation = 1 / unique_symbols  # Lower correlation with more diversification
        
        return correlation
        
    def calculate_concentration_risk(self) -> float:
        """Calculate concentration risk using Herfindahl index"""
        if not self.positions:
            return 0
            
        total_exposure = self.get_total_exposure()
        if total_exposure == 0:
            return 0
            
        # Calculate concentration by symbol
        symbol_exposures = {}
        for position in self.positions.values():
            avg_size = (position.long_size * position.entry_prices['long'] + 
                       position.short_size * position.entry_prices['short']) / 2
            
            if position.symbol not in symbol_exposures:
                symbol_exposures[position.symbol] = 0
            symbol_exposures[position.symbol] += avg_size
            
        # Herfindahl index
        herfindahl = sum((exp / total_exposure) ** 2 for exp in symbol_exposures.values())
        
        return herfindahl
        
    def estimate_liquidity_risk(self) -> float:
        """Estimate liquidity risk"""
        # Simplified liquidity risk based on position count and size
        if not self.positions:
            return 0
            
        avg_position_size = self.get_total_exposure() / len(self.positions)
        
        # Higher risk for larger positions
        if avg_position_size > 50000:
            return 0.8
        elif avg_position_size > 20000:
            return 0.5
        elif avg_position_size > 10000:
            return 0.3
        else:
            return 0.1
            
    def calculate_margin_usage(self) -> float:
        """Calculate margin usage percentage"""
        total_margin_required = self.get_total_exposure() / self.max_leverage
        
        if self.current_capital > 0:
            margin_usage = total_margin_required / self.current_capital
        else:
            margin_usage = 0
            
        return min(margin_usage, 1.0)
        
    def get_risk_report(self) -> Dict:
        """Generate comprehensive risk report"""
        self.update_risk_metrics()
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'capital': {
                'initial': self.initial_capital,
                'current': self.current_capital,
                'pnl': self.current_capital - self.initial_capital,
                'return_pct': ((self.current_capital - self.initial_capital) / self.initial_capital * 100) 
                            if self.initial_capital > 0 else 0
            },
            'positions': {
                'count': len(self.positions),
                'total_exposure': self.risk_metrics.total_exposure,
                'leverage': self.risk_metrics.leverage
            },
            'risk_metrics': {
                'var_95': self.risk_metrics.var_95,
                'var_99': self.risk_metrics.var_99,
                'expected_shortfall': self.risk_metrics.expected_shortfall,
                'max_drawdown': self.risk_metrics.max_drawdown,
                'current_drawdown': self.risk_metrics.current_drawdown,
                'sharpe_ratio': self.calculate_sharpe_ratio()
            },
            'concentration': {
                'correlation_risk': self.risk_metrics.correlation_risk,
                'concentration_risk': self.risk_metrics.concentration_risk,
                'liquidity_risk': self.risk_metrics.liquidity_risk
            },
            'limits': {
                'margin_usage': self.risk_metrics.margin_usage,
                'position_limit_usage': len(self.positions) / self.max_positions,
                'leverage_limit_usage': self.risk_metrics.leverage / self.max_leverage
            }
        }
        
        # Add position details
        report['position_details'] = []
        for position in self.positions.values():
            report['position_details'].append({
                'id': position.id,
                'symbol': position.symbol,
                'exchanges': f"{position.long_exchange}/{position.short_exchange}",
                'current_pnl': position.current_pnl,
                'entry_time': position.entry_time.isoformat()
            })
            
        return report
