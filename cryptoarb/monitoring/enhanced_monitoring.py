"""
Enhanced monitoring with Datadog, Sentry, and New Relic integration
Leverages GitHub Student Pack benefits for professional monitoring
"""
import os
import time
import functools
from typing import Any, Dict, Optional, Callable
from datetime import datetime
import asyncio
from loguru import logger

# Datadog Integration (2 years free with Student Pack)
try:
    from datadog import initialize as dd_initialize, statsd
    from datadog import api as dd_api
    
    DATADOG_ENABLED = bool(os.getenv('DATADOG_API_KEY'))
    if DATADOG_ENABLED:
        dd_initialize(
            api_key=os.getenv('DATADOG_API_KEY'),
            app_key=os.getenv('DATADOG_APP_KEY'),
            host_name=os.getenv('HOSTNAME', 'cryptoarb-prod')
        )
        logger.info("Datadog monitoring initialized")
except ImportError:
    DATADOG_ENABLED = False
    logger.warning("Datadog not installed. Run: pip install datadog")

# Sentry Error Tracking (Free for students)
try:
    import sentry_sdk
    from sentry_sdk import capture_exception, capture_message
    
    SENTRY_ENABLED = bool(os.getenv('SENTRY_DSN'))
    if SENTRY_ENABLED:
        sentry_sdk.init(
            dsn=os.getenv('SENTRY_DSN'),
            traces_sample_rate=0.1,
            environment=os.getenv('ENVIRONMENT', 'development'),
            release=os.getenv('RELEASE_VERSION', 'unknown')
        )
        logger.info("Sentry error tracking initialized")
except ImportError:
    SENTRY_ENABLED = False
    logger.warning("Sentry not installed. Run: pip install sentry-sdk")


class EnhancedMonitor:
    """Professional monitoring with multiple providers"""
    
    def __init__(self):
        self.metrics_buffer = []
        self.error_count = 0
        self.trade_count = 0
        self.total_pnl = 0
        
    # ============================================================================
    # Datadog Metrics
    # ============================================================================
    
    def track_trade_execution(
        self,
        symbol: str,
        exchange: str,
        action: str,
        size: float,
        price: float,
        pnl: float,
        execution_time: float
    ):
        """Track trade execution metrics"""
        self.trade_count += 1
        self.total_pnl += pnl
        
        if DATADOG_ENABLED:
            tags = [
                f"symbol:{symbol}",
                f"exchange:{exchange}",
                f"action:{action}"
            ]
            
            # Track counters
            statsd.increment('trades.executed', tags=tags)
            statsd.increment('trades.volume', size, tags=tags)
            
            # Track metrics
            statsd.histogram('trades.pnl', pnl, tags=tags)
            statsd.histogram('trades.execution_time', execution_time, tags=tags)
            statsd.gauge('trades.price', price, tags=tags)
            
            # Track cumulative metrics
            statsd.gauge('account.total_pnl', self.total_pnl)
            statsd.gauge('account.trade_count', self.trade_count)
            
            logger.debug(f"Datadog: Tracked trade for {symbol} on {exchange}")
    
    def track_opportunity(
        self,
        symbol: str,
        spread_bps: float,
        confidence: float,
        is_actionable: bool
    ):
        """Track arbitrage opportunity metrics"""
        if DATADOG_ENABLED:
            tags = [
                f"symbol:{symbol}",
                f"actionable:{is_actionable}"
            ]
            
            statsd.gauge('opportunities.spread_bps', spread_bps, tags=tags)
            statsd.gauge('opportunities.confidence', confidence, tags=tags)
            
            if is_actionable:
                statsd.increment('opportunities.actionable', tags=tags)
    
    def track_risk_metrics(
        self,
        current_leverage: float,
        var_95: float,
        max_drawdown: float,
        sharpe_ratio: float,
        positions_count: int
    ):
        """Track risk management metrics"""
        if DATADOG_ENABLED:
            statsd.gauge('risk.leverage', current_leverage)
            statsd.gauge('risk.var_95', var_95)
            statsd.gauge('risk.max_drawdown', max_drawdown)
            statsd.gauge('risk.sharpe_ratio', sharpe_ratio)
            statsd.gauge('risk.positions_count', positions_count)
    
    def track_system_health(
        self,
        cpu_percent: float,
        memory_mb: float,
        latency_ms: float,
        ws_connected: bool
    ):
        """Track system health metrics"""
        if DATADOG_ENABLED:
            statsd.gauge('system.cpu_percent', cpu_percent)
            statsd.gauge('system.memory_mb', memory_mb)
            statsd.gauge('system.latency_ms', latency_ms)
            statsd.gauge('system.websocket_connected', 1 if ws_connected else 0)
    
    # ============================================================================
    # Sentry Error Tracking
    # ============================================================================
    
    def capture_error(
        self,
        error: Exception,
        context: Optional[Dict] = None,
        level: str = 'error'
    ):
        """Capture and track errors"""
        self.error_count += 1
        
        # Log locally
        logger.error(f"Error captured: {error}", exc_info=True)
        
        # Send to Sentry
        if SENTRY_ENABLED:
            with sentry_sdk.push_scope() as scope:
                if context:
                    for key, value in context.items():
                        scope.set_context(key, value)
                scope.level = level
                capture_exception(error)
        
        # Send to Datadog
        if DATADOG_ENABLED:
            statsd.increment('errors.captured', tags=[f"type:{type(error).__name__}"])
            statsd.gauge('errors.total_count', self.error_count)
    
    def capture_message(
        self,
        message: str,
        level: str = 'info',
        context: Optional[Dict] = None
    ):
        """Capture important messages"""
        if SENTRY_ENABLED:
            with sentry_sdk.push_scope() as scope:
                if context:
                    for key, value in context.items():
                        scope.set_context(key, value)
                capture_message(message, level=level)
    
    # ============================================================================
    # Performance Monitoring
    # ============================================================================
    
    def measure_performance(self, operation_name: str):
        """Decorator to measure function performance"""
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                start_time = time.time()
                
                try:
                    result = await func(*args, **kwargs)
                    execution_time = (time.time() - start_time) * 1000
                    
                    if DATADOG_ENABLED:
                        statsd.histogram(
                            f'performance.{operation_name}',
                            execution_time,
                            tags=['status:success']
                        )
                    
                    return result
                    
                except Exception as e:
                    execution_time = (time.time() - start_time) * 1000
                    
                    if DATADOG_ENABLED:
                        statsd.histogram(
                            f'performance.{operation_name}',
                            execution_time,
                            tags=['status:error']
                        )
                    
                    self.capture_error(e, {'operation': operation_name})
                    raise
            
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                start_time = time.time()
                
                try:
                    result = func(*args, **kwargs)
                    execution_time = (time.time() - start_time) * 1000
                    
                    if DATADOG_ENABLED:
                        statsd.histogram(
                            f'performance.{operation_name}',
                            execution_time,
                            tags=['status:success']
                        )
                    
                    return result
                    
                except Exception as e:
                    execution_time = (time.time() - start_time) * 1000
                    
                    if DATADOG_ENABLED:
                        statsd.histogram(
                            f'performance.{operation_name}',
                            execution_time,
                            tags=['status:error']
                        )
                    
                    self.capture_error(e, {'operation': operation_name})
                    raise
            
            if asyncio.iscoroutinefunction(func):
                return async_wrapper
            else:
                return sync_wrapper
        
        return decorator
    
    # ============================================================================
    # Custom Events
    # ============================================================================
    
    def send_event(
        self,
        title: str,
        text: str,
        alert_type: str = 'info',
        tags: Optional[list] = None
    ):
        """Send custom event to monitoring"""
        logger.info(f"Event: {title} - {text}")
        
        if DATADOG_ENABLED:
            dd_api.Event.create(
                title=title,
                text=text,
                alert_type=alert_type,  # 'error', 'warning', 'info', 'success'
                tags=tags or []
            )
    
    def alert_critical(self, message: str, context: Optional[Dict] = None):
        """Send critical alert"""
        logger.critical(f"CRITICAL ALERT: {message}")
        
        # Send to all monitoring services
        self.capture_message(message, level='critical', context=context)
        self.send_event(
            title="Critical Alert",
            text=message,
            alert_type='error',
            tags=['severity:critical']
        )
        
        if DATADOG_ENABLED:
            statsd.increment('alerts.critical')
    
    # ============================================================================
    # Dashboard Metrics
    # ============================================================================
    
    def get_dashboard_metrics(self) -> Dict[str, Any]:
        """Get metrics for dashboard display"""
        return {
            'monitoring': {
                'datadog_enabled': DATADOG_ENABLED,
                'sentry_enabled': SENTRY_ENABLED,
                'error_count': self.error_count,
                'trade_count': self.trade_count,
                'total_pnl': self.total_pnl
            },
            'timestamp': datetime.now().isoformat()
        }
    
    # ============================================================================
    # Batch Processing
    # ============================================================================
    
    async def flush_metrics(self):
        """Flush buffered metrics to monitoring services"""
        if self.metrics_buffer:
            logger.debug(f"Flushing {len(self.metrics_buffer)} metrics")
            
            if DATADOG_ENABLED:
                # Datadog automatically batches metrics
                pass
            
            self.metrics_buffer.clear()


# ============================================================================
# Global Monitor Instance
# ============================================================================

monitor = EnhancedMonitor()


# ============================================================================
# Helper Functions
# ============================================================================

def track_trade(symbol: str, exchange: str, action: str, size: float, price: float, pnl: float, execution_time: float):
    """Global helper to track trades"""
    monitor.track_trade_execution(symbol, exchange, action, size, price, pnl, execution_time)


def track_error(error: Exception, context: Optional[Dict] = None):
    """Global helper to track errors"""
    monitor.capture_error(error, context)


def measure(operation_name: str):
    """Global decorator for performance monitoring"""
    return monitor.measure_performance(operation_name)


# ============================================================================
# Example Usage
# ============================================================================

if __name__ == "__main__":
    # Example of using the monitoring
    
    @measure("example_operation")
    async def example_async_function():
        """Example function with monitoring"""
        await asyncio.sleep(0.1)
        
        # Track a trade
        track_trade(
            symbol="BTC/USDT",
            exchange="binance",
            action="open",
            size=1.0,
            price=50000,
            pnl=100,
            execution_time=0.05
        )
        
        # Track an opportunity
        monitor.track_opportunity(
            symbol="ETH/USDT",
            spread_bps=25,
            confidence=0.8,
            is_actionable=True
        )
        
        return "Success"
    
    @measure("example_error")
    def example_error_function():
        """Example function that errors"""
        try:
            raise ValueError("Example error for testing")
        except Exception as e:
            track_error(e, {'function': 'example_error_function'})
            raise
    
    # Run examples
    async def main():
        result = await example_async_function()
        print(f"Result: {result}")
        
        try:
            example_error_function()
        except:
            pass
        
        # Send a custom event
        monitor.send_event(
            title="Monitoring Test",
            text="Testing enhanced monitoring integration",
            alert_type='success'
        )
        
        # Get dashboard metrics
        metrics = monitor.get_dashboard_metrics()
        print(f"Dashboard Metrics: {metrics}")
    
    asyncio.run(main())
