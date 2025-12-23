"""
Monitoring and visualization module for funding arbitrage
"""
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from loguru import logger
import asyncio
import json
from prometheus_client import Counter, Gauge, Histogram, start_http_server
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px


# Prometheus metrics
trade_counter = Counter('funding_arb_trades_total', 'Total number of trades')
position_gauge = Gauge('funding_arb_positions_active', 'Number of active positions')
pnl_gauge = Gauge('funding_arb_pnl_current', 'Current P&L')
exposure_gauge = Gauge('funding_arb_exposure_total', 'Total exposure')
funding_spread_histogram = Histogram('funding_arb_spread_bps', 'Funding spread in basis points')


class Monitor:
    """System monitoring and alerting"""
    
    def __init__(self, strategy, risk_manager, data_collector):
        """Initialize monitor"""
        self.strategy = strategy
        self.risk_manager = risk_manager
        self.data_collector = data_collector
        self.metrics_port = 8000
        self.is_running = False
        
    async def start(self):
        """Start monitoring services"""
        logger.info("Starting monitoring services")
        
        # Start Prometheus metrics server
        start_http_server(self.metrics_port)
        logger.info(f"Prometheus metrics available at http://localhost:{self.metrics_port}")
        
        self.is_running = True
        
        # Start monitoring loops
        await asyncio.gather(
            self._update_metrics_loop(),
            self._check_alerts_loop(),
            self._log_performance_loop()
        )
        
    async def _update_metrics_loop(self):
        """Update Prometheus metrics"""
        while self.is_running:
            try:
                # Update position metrics
                position_gauge.set(len(self.strategy.active_positions))
                
                # Update exposure metrics
                total_exposure = self.risk_manager.get_total_exposure()
                exposure_gauge.set(total_exposure)
                
                # Update P&L metrics
                current_pnl = sum(
                    pos['position'].current_pnl 
                    for pos in self.strategy.active_positions.values()
                )
                pnl_gauge.set(current_pnl)
                
                await asyncio.sleep(10)
                
            except Exception as e:
                logger.error(f"Error updating metrics: {e}")
                await asyncio.sleep(10)
                
    async def _check_alerts_loop(self):
        """Check for alert conditions"""
        while self.is_running:
            try:
                # Check risk alerts
                risk_report = self.risk_manager.get_risk_report()
                
                # Drawdown alert
                if risk_report['risk_metrics']['current_drawdown'] > 5:
                    await self.send_alert(
                        f"⚠️ High Drawdown: {risk_report['risk_metrics']['current_drawdown']:.1f}%"
                    )
                    
                # Exposure alert
                if risk_report['positions']['leverage'] > 2.5:
                    await self.send_alert(
                        f"⚠️ High Leverage: {risk_report['positions']['leverage']:.1f}x"
                    )
                    
                # Check for stale positions
                for pos_id, pos_data in self.strategy.active_positions.items():
                    position = pos_data['position']
                    hours_held = (datetime.now() - position.entry_time).total_seconds() / 3600
                    
                    if hours_held > 24:
                        await self.send_alert(
                            f"⏰ Stale Position: {position.symbol} held for {hours_held:.1f} hours"
                        )
                        
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                logger.error(f"Error checking alerts: {e}")
                await asyncio.sleep(60)
                
    async def _log_performance_loop(self):
        """Log performance metrics periodically"""
        while self.is_running:
            try:
                # Get performance metrics
                performance = self.strategy.get_performance_metrics()
                risk_report = self.risk_manager.get_risk_report()
                
                # Log summary
                logger.info(
                    f"Performance Summary - "
                    f"Trades: {performance.get('total_trades', 0)}, "
                    f"Win Rate: {performance.get('win_rate', 0):.1%}, "
                    f"Total P&L: ${performance.get('total_pnl', 0):.2f}, "
                    f"Sharpe: {performance.get('sharpe_ratio', 0):.2f}"
                )
                
                logger.info(
                    f"Risk Summary - "
                    f"Positions: {risk_report['positions']['count']}, "
                    f"Exposure: ${risk_report['positions']['total_exposure']:.0f}, "
                    f"Leverage: {risk_report['positions']['leverage']:.1f}x, "
                    f"Drawdown: {risk_report['risk_metrics']['current_drawdown']:.1f}%"
                )
                
                await asyncio.sleep(3600)  # Log every hour
                
            except Exception as e:
                logger.error(f"Error logging performance: {e}")
                await asyncio.sleep(300)
                
    async def send_alert(self, message: str, level: str = "WARNING"):
        """Send alert notification"""
        logger.warning(f"ALERT: {message}")
        
        # Send to Telegram if configured
        if Config.TELEGRAM_BOT_TOKEN and Config.TELEGRAM_CHAT_ID:
            await self._send_telegram_alert(message)
            
    async def _send_telegram_alert(self, message: str):
        """Send Telegram notification"""
        try:
            import aiohttp
            
            url = f"https://api.telegram.org/bot{Config.TELEGRAM_BOT_TOKEN}/sendMessage"
            data = {
                'chat_id': Config.TELEGRAM_CHAT_ID,
                'text': message,
                'parse_mode': 'HTML'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data) as response:
                    if response.status != 200:
                        logger.error(f"Failed to send Telegram alert: {await response.text()}")
                        
        except Exception as e:
            logger.error(f"Error sending Telegram alert: {e}")
            
    async def send_trade_notification(self, signal):
        """Send trade execution notification"""
        message = (
            f"🎯 <b>Trade Executed</b>\n"
            f"Symbol: {signal.symbol}\n"
            f"Long: {signal.long_exchange}\n"
            f"Short: {signal.short_exchange}\n"
            f"Spread: {signal.spread_bps:.2f}bps\n"
            f"Size: ${signal.recommended_size:.0f}\n"
            f"Confidence: {signal.confidence:.1%}"
        )
        
        await self.send_alert(message, level="INFO")
        
    async def stop(self):
        """Stop monitoring services"""
        self.is_running = False
        logger.info("Monitoring services stopped")
        

class Dashboard:
    """Streamlit monitoring dashboard"""
    
    def __init__(self, system):
        """Initialize dashboard"""
        self.system = system
        
    def run(self):
        """Run Streamlit dashboard"""
        st.set_page_config(
            page_title="Funding Arbitrage Dashboard",
            page_icon="📊",
            layout="wide"
        )
        
        st.title("🚀 Crypto Funding Arbitrage Dashboard")
        
        # Create tabs
        tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Positions", "Opportunities", "Risk"])
        
        with tab1:
            self._render_overview()
            
        with tab2:
            self._render_positions()
            
        with tab3:
            self._render_opportunities()
            
        with tab4:
            self._render_risk()
            
        # Auto-refresh
        st.button("🔄 Refresh")
        
    def _render_overview(self):
        """Render overview tab"""
        st.header("System Overview")
        
        # Key metrics
        col1, col2, col3, col4 = st.columns(4)
        
        performance = self.system.strategy.get_performance_metrics()
        risk_report = self.system.risk_manager.get_risk_report()
        
        with col1:
            st.metric(
                "Total P&L",
                f"${performance.get('total_pnl', 0):,.2f}",
                f"{performance.get('total_pnl', 0) / self.system.risk_manager.initial_capital * 100:.1f}%"
            )
            
        with col2:
            st.metric(
                "Active Positions",
                risk_report['positions']['count'],
                f"${risk_report['positions']['total_exposure']:,.0f} exposure"
            )
            
        with col3:
            st.metric(
                "Win Rate",
                f"{performance.get('win_rate', 0):.1%}",
                f"{performance.get('total_trades', 0)} trades"
            )
            
        with col4:
            st.metric(
                "Sharpe Ratio",
                f"{performance.get('sharpe_ratio', 0):.2f}",
                f"Max DD: {risk_report['risk_metrics']['max_drawdown']:.1%}"
            )
            
        # Equity curve
        st.subheader("Equity Curve")
        
        if self.system.strategy.historical_performance:
            df = pd.DataFrame(self.system.strategy.historical_performance)
            df['cumulative_pnl'] = df['pnl'].cumsum()
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df['exit_time'],
                y=df['cumulative_pnl'],
                mode='lines',
                name='Cumulative P&L',
                line=dict(color='blue', width=2)
            ))
            
            fig.update_layout(
                title="Cumulative P&L Over Time",
                xaxis_title="Date",
                yaxis_title="P&L ($)",
                hovermode='x unified'
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
    def _render_positions(self):
        """Render positions tab"""
        st.header("Active Positions")
        
        positions_data = []
        for pos_id, pos_data in self.system.strategy.active_positions.items():
            position = pos_data['position']
            signal = pos_data['signal']
            
            positions_data.append({
                'Symbol': position.symbol,
                'Long Exchange': position.long_exchange,
                'Short Exchange': position.short_exchange,
                'Size': f"${position.long_size * position.entry_prices['long']:,.0f}",
                'Entry Time': position.entry_time.strftime('%Y-%m-%d %H:%M'),
                'Current P&L': f"${position.current_pnl:,.2f}",
                'Target Spread': f"{position.target_spread:.1f}bps",
                'Hours Held': f"{(datetime.now() - position.entry_time).total_seconds() / 3600:.1f}"
            })
            
        if positions_data:
            df = pd.DataFrame(positions_data)
            st.dataframe(df, use_container_width=True)
        else:
            st.info("No active positions")
            
        # Position distribution
        if positions_data:
            st.subheader("Position Distribution")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # By symbol
                symbol_dist = {}
                for pos_data in self.system.strategy.active_positions.values():
                    symbol = pos_data['position'].symbol
                    if symbol not in symbol_dist:
                        symbol_dist[symbol] = 0
                    symbol_dist[symbol] += 1
                    
                fig = px.pie(
                    values=list(symbol_dist.values()),
                    names=list(symbol_dist.keys()),
                    title="Distribution by Symbol"
                )
                st.plotly_chart(fig, use_container_width=True)
                
            with col2:
                # By exchange
                exchange_dist = {}
                for pos_data in self.system.strategy.active_positions.values():
                    for exchange in [pos_data['position'].long_exchange, 
                                   pos_data['position'].short_exchange]:
                        if exchange not in exchange_dist:
                            exchange_dist[exchange] = 0
                        exchange_dist[exchange] += 1
                        
                fig = px.bar(
                    x=list(exchange_dist.keys()),
                    y=list(exchange_dist.values()),
                    title="Distribution by Exchange"
                )
                st.plotly_chart(fig, use_container_width=True)
                
    def _render_opportunities(self):
        """Render opportunities tab"""
        st.header("Current Opportunities")
        
        # Fetch latest opportunities
        asyncio.run(self._fetch_opportunities())
        
    async def _fetch_opportunities(self):
        """Fetch and display opportunities"""
        funding_data = await self.system.data_collector.collect_funding_rates()
        opportunities = await self.system.data_collector.identify_arbitrage_opportunities(funding_data)
        
        if opportunities:
            # Create DataFrame
            opp_data = []
            for opp in opportunities[:20]:  # Show top 20
                opp_data.append({
                    'Symbol': opp['symbol'],
                    'Long Ex': opp['long_exchange'],
                    'Short Ex': opp['short_exchange'],
                    'Spread': f"{opp['spread_bps']:.2f}bps",
                    'Net Spread': f"{opp['net_spread_bps']:.2f}bps",
                    'Annual %': f"{opp['annualized_spread']*100:.1f}%",
                    'Price Div': f"{opp['price_divergence_bps']:.1f}bps",
                    'Actionable': '✅' if opp['is_actionable'] else '❌'
                })
                
            df = pd.DataFrame(opp_data)
            
            # Color code by actionability
            def highlight_actionable(row):
                if row['Actionable'] == '✅':
                    return ['background-color: #90EE90'] * len(row)
                return [''] * len(row)
                
            styled_df = df.style.apply(highlight_actionable, axis=1)
            st.dataframe(styled_df, use_container_width=True)
            
            # Spread distribution chart
            st.subheader("Spread Distribution")
            spreads = [opp['net_spread_bps'] for opp in opportunities if opp['net_spread_bps'] > 0]
            
            fig = go.Figure(data=[go.Histogram(x=spreads, nbinsx=30)])
            fig.update_layout(
                title="Net Spread Distribution (basis points)",
                xaxis_title="Net Spread (bps)",
                yaxis_title="Count"
            )
            st.plotly_chart(fig, use_container_width=True)
            
        else:
            st.warning("No opportunities found")
            
    def _render_risk(self):
        """Render risk tab"""
        st.header("Risk Management")
        
        risk_report = self.system.risk_manager.get_risk_report()
        
        # Risk metrics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Current Leverage",
                f"{risk_report['positions']['leverage']:.2f}x",
                f"Limit: {self.system.config.risk.max_leverage}x"
            )
            st.metric(
                "VaR (95%)",
                f"${risk_report['risk_metrics']['var_95']:,.0f}",
                "Daily risk estimate"
            )
            
        with col2:
            st.metric(
                "Current Drawdown",
                f"{risk_report['risk_metrics']['current_drawdown']:.1f}%",
                f"Max: {risk_report['risk_metrics']['max_drawdown']:.1f}%"
            )
            st.metric(
                "Expected Shortfall",
                f"${risk_report['risk_metrics']['expected_shortfall']:,.0f}",
                "Tail risk estimate"
            )
            
        with col3:
            st.metric(
                "Margin Usage",
                f"{risk_report['limits']['margin_usage']*100:.1f}%",
                "Of available margin"
            )
            st.metric(
                "Correlation Risk",
                f"{risk_report['concentration']['correlation_risk']:.2f}",
                f"Limit: {self.system.config.risk.max_correlation}"
            )
            
        # Risk limits gauge chart
        st.subheader("Risk Limit Usage")
        
        fig = go.Figure()
        
        # Add gauge charts for each limit
        limits = [
            ("Position Limit", risk_report['limits']['position_limit_usage'] * 100),
            ("Leverage Limit", risk_report['limits']['leverage_limit_usage'] * 100),
            ("Margin Usage", risk_report['limits']['margin_usage'] * 100)
        ]
        
        for i, (name, value) in enumerate(limits):
            fig.add_trace(go.Indicator(
                mode="gauge+number",
                value=value,
                domain={'row': 0, 'column': i},
                title={'text': name},
                gauge={
                    'axis': {'range': [None, 100]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, 50], 'color': "lightgray"},
                        {'range': [50, 80], 'color': "yellow"},
                        {'range': [80, 100], 'color': "red"}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 90
                    }
                }
            ))
            
        fig.update_layout(
            grid={'rows': 1, 'columns': 3, 'pattern': "independent"},
            height=250
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Position details
        if risk_report['position_details']:
            st.subheader("Position Risk Details")
            
            pos_df = pd.DataFrame(risk_report['position_details'])
            st.dataframe(pos_df, use_container_width=True)
