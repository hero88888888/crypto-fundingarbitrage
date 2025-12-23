#!/usr/bin/env python3
"""
Advanced Usage Example for CryptoArb

This script demonstrates advanced features including:
- Custom strategy implementation
- Advanced risk management
- Real-time data streaming
- Custom metrics and reporting
"""
import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass

from cryptoarb import (
    FundingArbitrageStrategy,
    RiskManager,
    DataCollector,
    Config,
    Position
)


# ============================================================================
# CUSTOM STRATEGY IMPLEMENTATION
# ============================================================================

class EnhancedFundingStrategy(FundingArbitrageStrategy):
    """Enhanced strategy with custom filters and logic"""
    
    def __init__(self, exchanges, risk_manager):
        super().__init__(exchanges, risk_manager)
        
        # Custom parameters
        self.momentum_window = 24  # hours
        self.volatility_filter = True
        self.max_volatility = 0.05  # 5% max volatility
        self.use_ml_signals = False  # Placeholder for ML integration
        self.min_liquidity_score = 0.6
        
        # Track strategy-specific metrics
        self.custom_metrics = {
            'opportunities_filtered': 0,
            'volatility_rejects': 0,
            'liquidity_rejects': 0,
            'momentum_signals': 0
        }
    
    async def analyze_opportunity(self, opportunity: Dict, market_data: Dict) -> Optional:
        """Enhanced opportunity analysis with custom filters"""
        
        # First apply base strategy analysis
        signal = await super().analyze_opportunity(opportunity, market_data)
        
        if not signal:
            return None
        
        # Apply custom filters
        if not await self._check_volatility_filter(opportunity, market_data):
            self.custom_metrics['volatility_rejects'] += 1
            return None
        
        if not self._check_liquidity_filter(market_data):
            self.custom_metrics['liquidity_rejects'] += 1
            return None
        
        # Check momentum
        momentum_score = await self._calculate_momentum_score(opportunity, market_data)
        if momentum_score < 0.5:
            return None
        
        # Adjust signal strength based on custom factors
        signal.signal_strength *= (1 + momentum_score * 0.2)
        signal.confidence *= self._calculate_market_regime_adjustment(market_data)
        
        self.custom_metrics['opportunities_filtered'] += 1
        
        return signal
    
    async def _check_volatility_filter(self, opportunity: Dict, market_data: Dict) -> bool:
        """Check if volatility is within acceptable range"""
        if not self.volatility_filter:
            return True
        
        # Calculate implied volatility from funding rate changes
        volatility = market_data.get('volatility', 0.02)
        
        return volatility <= self.max_volatility
    
    def _check_liquidity_filter(self, market_data: Dict) -> bool:
        """Check if liquidity is sufficient"""
        liquidity_score = market_data.get('liquidity_score', 0.5)
        return liquidity_score >= self.min_liquidity_score
    
    async def _calculate_momentum_score(self, opportunity: Dict, market_data: Dict) -> float:
        """Calculate momentum score for the opportunity"""
        # Simplified momentum calculation
        # In production, this would analyze historical funding rate trends
        
        if 'funding_history' in market_data:
            history = market_data['funding_history']
            if len(history) > self.momentum_window:
                recent = history[-self.momentum_window:]
                trend = np.polyfit(range(len(recent)), recent, 1)[0]
                
                # Positive trend in spread is good
                if trend > 0:
                    self.custom_metrics['momentum_signals'] += 1
                    return min(1.0, abs(trend) * 100)
        
        return 0.5  # Neutral if no history
    
    def _calculate_market_regime_adjustment(self, market_data: Dict) -> float:
        """Adjust confidence based on market regime"""
        # Detect market regime (trending, ranging, volatile)
        # Simplified implementation
        
        regime = market_data.get('market_regime', 'normal')
        
        adjustments = {
            'trending': 0.8,   # Lower confidence in trending markets
            'ranging': 1.2,    # Higher confidence in ranging markets
            'volatile': 0.6,   # Much lower in volatile markets
            'normal': 1.0
        }
        
        return adjustments.get(regime, 1.0)
    
    def get_custom_metrics(self) -> Dict:
        """Return custom strategy metrics"""
        return {
            **self.custom_metrics,
            **super().get_performance_metrics()
        }


# ============================================================================
# ADVANCED RISK MANAGEMENT
# ============================================================================

class AdvancedRiskManager(RiskManager):
    """Extended risk manager with additional features"""
    
    def __init__(self, initial_capital: float):
        super().__init__(initial_capital)
        
        # Additional risk parameters
        self.use_var_scaling = True
        self.stress_test_scenarios = []
        self.correlation_matrix = None
        self.risk_parity_weight = 0.3
        
    def calculate_portfolio_var(self, confidence: float = 0.99) -> float:
        """Calculate portfolio VaR with correlation adjustments"""
        base_var = super().calculate_var(confidence)
        
        if self.correlation_matrix is not None and len(self.positions) > 1:
            # Adjust for correlations
            positions_list = list(self.positions.values())
            weights = np.array([p.long_size for p in positions_list])
            
            # Portfolio VaR with correlation
            portfolio_std = np.sqrt(weights.T @ self.correlation_matrix @ weights)
            z_score = np.abs(np.percentile(np.random.standard_normal(10000), (1-confidence)*100))
            correlated_var = portfolio_std * z_score
            
            return max(base_var, correlated_var)
        
        return base_var
    
    def run_stress_test(self, scenario: Dict) -> Dict:
        """Run stress test on current portfolio"""
        results = {
            'scenario': scenario['name'],
            'current_capital': self.current_capital,
            'stressed_capital': self.current_capital,
            'max_loss': 0,
            'positions_affected': []
        }
        
        for position_id, position in self.positions.items():
            # Apply stress scenario
            stressed_pnl = self._apply_stress_scenario(position, scenario)
            results['stressed_capital'] += stressed_pnl
            results['max_loss'] = min(results['max_loss'], stressed_pnl)
            
            if stressed_pnl < 0:
                results['positions_affected'].append({
                    'position_id': position_id,
                    'loss': stressed_pnl
                })
        
        return results
    
    def _apply_stress_scenario(self, position: Position, scenario: Dict) -> float:
        """Apply stress scenario to a position"""
        # Simplified stress test
        funding_shock = scenario.get('funding_shock', 0)
        price_shock = scenario.get('price_shock', 0)
        
        # Calculate stressed P&L
        funding_impact = position.long_size * funding_shock
        price_impact = position.long_size * price_shock
        
        return funding_impact + price_impact
    
    def calculate_risk_parity_allocation(self, opportunities: List[Dict]) -> Dict:
        """Calculate risk parity allocation across opportunities"""
        if not opportunities:
            return {}
        
        allocations = {}
        total_risk = sum(1/opp.get('volatility', 0.02) for opp in opportunities)
        
        for opp in opportunities:
            risk_contribution = 1/opp.get('volatility', 0.02)
            weight = (risk_contribution / total_risk) * self.risk_parity_weight
            
            # Blend with signal strength
            signal_weight = opp.get('signal_strength', 0.5) * (1 - self.risk_parity_weight)
            final_weight = weight + signal_weight
            
            allocations[opp['symbol']] = {
                'weight': final_weight,
                'size': self.current_capital * final_weight * 0.1  # 10% max per position
            }
        
        return allocations


# ============================================================================
# REAL-TIME DATA STREAMING HANDLER
# ============================================================================

class RealtimeDataHandler:
    """Handle real-time data streaming and processing"""
    
    def __init__(self, strategy, risk_manager):
        self.strategy = strategy
        self.risk_manager = risk_manager
        self.data_buffer = {}
        self.opportunity_queue = asyncio.Queue()
        self.metrics = {
            'updates_received': 0,
            'opportunities_found': 0,
            'signals_generated': 0,
            'trades_executed': 0
        }
    
    async def handle_funding_update(self, data: Dict):
        """Process real-time funding rate update"""
        self.metrics['updates_received'] += 1
        
        # Buffer the update
        key = f"{data['exchange']}:{data['symbol']}"
        self.data_buffer[key] = {
            **data,
            'timestamp': datetime.now()
        }
        
        # Check for opportunities every N updates
        if self.metrics['updates_received'] % 10 == 0:
            await self.scan_for_opportunities()
    
    async def scan_for_opportunities(self):
        """Scan buffered data for arbitrage opportunities"""
        # Group by symbol
        symbols = {}
        for key, data in self.data_buffer.items():
            symbol = data['symbol']
            if symbol not in symbols:
                symbols[symbol] = []
            symbols[symbol].append(data)
        
        # Find opportunities
        for symbol, exchanges_data in symbols.items():
            if len(exchanges_data) < 2:
                continue
            
            # Sort by funding rate
            exchanges_data.sort(key=lambda x: x.get('rate', 0))
            
            # Check best opportunity
            low_funding = exchanges_data[0]
            high_funding = exchanges_data[-1]
            
            spread = (high_funding.get('rate', 0) - low_funding.get('rate', 0)) * 10000
            
            if spread > 10:  # Minimum 10 bps
                opportunity = {
                    'symbol': symbol,
                    'long_exchange': low_funding['exchange'],
                    'short_exchange': high_funding['exchange'],
                    'spread_bps': spread,
                    'timestamp': datetime.now()
                }
                
                await self.opportunity_queue.put(opportunity)
                self.metrics['opportunities_found'] += 1
    
    async def process_opportunities(self):
        """Process queued opportunities"""
        while True:
            try:
                opportunity = await asyncio.wait_for(
                    self.opportunity_queue.get(),
                    timeout=1.0
                )
                
                # Analyze with strategy
                signal = await self.strategy.analyze_opportunity(
                    opportunity,
                    self.get_market_data(opportunity)
                )
                
                if signal:
                    self.metrics['signals_generated'] += 1
                    
                    # Check risk and execute
                    if self.risk_manager.check_risk_limits(signal):
                        success = await self.strategy.execute_signal(signal)
                        if success:
                            self.metrics['trades_executed'] += 1
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                print(f"Error processing opportunity: {e}")
    
    def get_market_data(self, opportunity: Dict) -> Dict:
        """Prepare market data for opportunity analysis"""
        return {
            'liquidity_score': 0.7,  # Mock
            'volatility': 0.02,      # Mock
            'market_regime': 'normal' # Mock
        }
    
    def get_metrics(self) -> Dict:
        """Return streaming metrics"""
        return self.metrics


# ============================================================================
# MAIN EXECUTION
# ============================================================================

async def main():
    """Demonstrate advanced features"""
    
    print("="*80)
    print("CryptoArb Advanced Usage Example")
    print("="*80)
    
    # Initialize components
    config = Config()
    risk_manager = AdvancedRiskManager(initial_capital=250000)
    strategy = EnhancedFundingStrategy(exchanges={}, risk_manager=risk_manager)
    data_handler = RealtimeDataHandler(strategy, risk_manager)
    
    # 1. Custom Strategy Metrics
    print("\n1. Custom Strategy Configuration:")
    print(f"   Momentum Window: {strategy.momentum_window} hours")
    print(f"   Max Volatility: {strategy.max_volatility:.1%}")
    print(f"   Min Liquidity Score: {strategy.min_liquidity_score}")
    
    # 2. Risk Parity Allocation
    print("\n2. Risk Parity Allocation:")
    
    mock_opportunities = [
        {'symbol': 'BTC/USDT:USDT', 'volatility': 0.02, 'signal_strength': 0.8},
        {'symbol': 'ETH/USDT:USDT', 'volatility': 0.03, 'signal_strength': 0.6},
        {'symbol': 'SOL/USDT:USDT', 'volatility': 0.04, 'signal_strength': 0.7},
    ]
    
    allocations = risk_manager.calculate_risk_parity_allocation(mock_opportunities)
    
    for symbol, allocation in allocations.items():
        print(f"   {symbol}: {allocation['weight']:.1%} (${allocation['size']:,.0f})")
    
    # 3. Stress Testing
    print("\n3. Stress Test Results:")
    
    # Add mock position for stress test
    mock_position = Position(
        id="test_001",
        symbol="BTC/USDT:USDT",
        long_exchange="binance",
        short_exchange="bybit",
        long_size=1.0,
        short_size=1.0,
        entry_time=datetime.now(),
        entry_prices={'long': 50000, 'short': 50100},
        target_spread=30,
        stop_loss=10,
        take_profit=50
    )
    risk_manager.add_position(mock_position)
    
    stress_scenarios = [
        {'name': 'Funding Flip', 'funding_shock': -0.001, 'price_shock': 0},
        {'name': 'Market Crash', 'funding_shock': -0.002, 'price_shock': -0.1},
        {'name': 'Exchange Failure', 'funding_shock': -0.005, 'price_shock': -0.05},
    ]
    
    for scenario in stress_scenarios:
        result = risk_manager.run_stress_test(scenario)
        loss_pct = (result['stressed_capital'] - result['current_capital']) / result['current_capital']
        print(f"   {scenario['name']}: {loss_pct:.2%} loss")
    
    # 4. Real-time Simulation
    print("\n4. Real-time Data Simulation:")
    
    # Simulate data updates
    for i in range(20):
        mock_update = {
            'exchange': 'binance' if i % 2 == 0 else 'bybit',
            'symbol': 'BTC/USDT:USDT',
            'rate': 0.0001 + np.random.normal(0, 0.00005),
            'annualized_rate': 0.1095
        }
        await data_handler.handle_funding_update(mock_update)
    
    # Process opportunities
    process_task = asyncio.create_task(data_handler.process_opportunities())
    await asyncio.sleep(2)  # Let it process
    process_task.cancel()
    
    metrics = data_handler.get_metrics()
    print(f"   Updates Received: {metrics['updates_received']}")
    print(f"   Opportunities Found: {metrics['opportunities_found']}")
    print(f"   Signals Generated: {metrics['signals_generated']}")
    
    # 5. Performance Report
    print("\n5. Strategy Performance Metrics:")
    
    custom_metrics = strategy.get_custom_metrics()
    print(f"   Opportunities Filtered: {custom_metrics.get('opportunities_filtered', 0)}")
    print(f"   Volatility Rejects: {custom_metrics.get('volatility_rejects', 0)}")
    print(f"   Liquidity Rejects: {custom_metrics.get('liquidity_rejects', 0)}")
    print(f"   Momentum Signals: {custom_metrics.get('momentum_signals', 0)}")
    
    # 6. Advanced Risk Metrics
    print("\n6. Advanced Risk Analytics:")
    
    portfolio_var = risk_manager.calculate_portfolio_var(0.99)
    print(f"   Portfolio VaR (99%): ${portfolio_var:,.2f}")
    
    risk_report = risk_manager.get_risk_report()
    print(f"   Sharpe Ratio: {risk_report['risk_metrics'].get('sharpe_ratio', 0):.2f}")
    print(f"   Current Leverage: {risk_report['positions']['leverage']:.2f}x")
    
    print("\n" + "="*80)
    print("Advanced Example Complete!")
    print("="*80)


if __name__ == "__main__":
    asyncio.run(main())
