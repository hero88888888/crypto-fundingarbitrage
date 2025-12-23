"""
Configuration module for crypto funding arbitrage system
"""
from typing import Dict, List, Optional
from pydantic import BaseSettings, Field
from dotenv import load_dotenv
import os

load_dotenv()


class ExchangeConfig(BaseSettings):
    """Exchange-specific configuration"""
    api_key: str = Field(..., env="API_KEY")
    api_secret: str = Field(..., env="API_SECRET")
    passphrase: Optional[str] = Field(None, env="PASSPHRASE")
    testnet: bool = Field(False, env="TESTNET")
    rate_limit: int = Field(10, description="Requests per second")


class RiskConfig(BaseSettings):
    """Risk management configuration"""
    max_position_size_usd: float = Field(100000, env="MAX_POSITION_SIZE_USD")
    max_leverage: float = Field(3.0, env="MAX_LEVERAGE")
    min_funding_spread_bps: float = Field(10, env="MIN_FUNDING_SPREAD_BPS")
    max_correlation: float = Field(0.7, description="Max correlation between positions")
    var_confidence: float = Field(0.95, description="VaR confidence level")
    max_drawdown_pct: float = Field(10.0, description="Max drawdown percentage")
    position_timeout_hours: int = Field(8, description="Max time to hold position")
    

class ExecutionConfig(BaseSettings):
    """Execution configuration"""
    slippage_bps: float = Field(5.0, description="Expected slippage in basis points")
    maker_fee_bps: float = Field(2.0, description="Maker fee in basis points")
    taker_fee_bps: float = Field(5.0, description="Taker fee in basis points")
    min_order_size_usd: float = Field(100, description="Minimum order size")
    order_timeout_seconds: int = Field(30, description="Order timeout")
    use_limit_orders: bool = Field(True, description="Use limit orders vs market")
    price_improvement_bps: float = Field(1.0, description="Price improvement for limit orders")


class BacktestConfig(BaseSettings):
    """Backtesting configuration"""
    start_date: str = Field("2023-01-01", description="Backtest start date")
    end_date: str = Field("2024-01-01", description="Backtest end date")
    initial_capital: float = Field(1000000, description="Initial capital in USD")
    commission_pct: float = Field(0.05, description="Commission percentage")
    slippage_pct: float = Field(0.05, description="Slippage percentage")
    rebalance_frequency: str = Field("8H", description="Rebalancing frequency")


class Config:
    """Main configuration class"""
    
    # Supported exchanges
    EXCHANGES = ["binance", "bybit", "okx", "dydx"]
    
    # Supported symbols for funding arbitrage
    SYMBOLS = [
        "BTC/USDT:USDT",
        "ETH/USDT:USDT", 
        "SOL/USDT:USDT",
        "MATIC/USDT:USDT",
        "ARB/USDT:USDT",
        "OP/USDT:USDT",
        "AVAX/USDT:USDT",
        "LINK/USDT:USDT",
        "DOT/USDT:USDT",
        "ATOM/USDT:USDT"
    ]
    
    # Database configuration
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        f"postgresql://{os.getenv('POSTGRES_USER', 'postgres')}:"
        f"{os.getenv('POSTGRES_PASSWORD', 'password')}@"
        f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
        f"{os.getenv('POSTGRES_PORT', '5432')}/"
        f"{os.getenv('POSTGRES_DB', 'crypto_funding')}"
    )
    
    # Redis configuration
    REDIS_URL = f"redis://{os.getenv('REDIS_HOST', 'localhost')}:{os.getenv('REDIS_PORT', '6379')}"
    
    # Exchange configurations
    EXCHANGE_CONFIGS = {
        "binance": {
            "api_key": os.getenv("BINANCE_API_KEY", ""),
            "api_secret": os.getenv("BINANCE_API_SECRET", ""),
            "options": {"defaultType": "swap"}
        },
        "bybit": {
            "api_key": os.getenv("BYBIT_API_KEY", ""),
            "api_secret": os.getenv("BYBIT_API_SECRET", ""),
            "options": {"defaultType": "swap"}
        },
        "okx": {
            "api_key": os.getenv("OKX_API_KEY", ""),
            "api_secret": os.getenv("OKX_API_SECRET", ""),
            "passphrase": os.getenv("OKX_PASSPHRASE", ""),
            "options": {"defaultType": "swap"}
        },
        "dydx": {
            "api_key": os.getenv("DYDX_API_KEY", ""),
            "api_secret": os.getenv("DYDX_API_SECRET", ""),
            "passphrase": os.getenv("DYDX_PASSPHRASE", ""),
            "options": {"defaultType": "swap"}
        }
    }
    
    # Risk configuration
    risk = RiskConfig()
    
    # Execution configuration
    execution = ExecutionConfig()
    
    # Backtest configuration
    backtest = BacktestConfig()
    
    # Logging configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT = "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    
    # Monitoring
    ENABLE_METRICS = os.getenv("ENABLE_METRICS", "true").lower() == "true"
    METRICS_PORT = int(os.getenv("METRICS_PORT", "8000"))
    
    # Telegram notifications
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
    
    @classmethod
    def validate_config(cls) -> bool:
        """Validate configuration"""
        for exchange in cls.EXCHANGES:
            config = cls.EXCHANGE_CONFIGS.get(exchange, {})
            if not config.get("api_key") or not config.get("api_secret"):
                print(f"Warning: {exchange} API credentials not configured")
        return True
