"""
Data collection module for funding rates and market data
"""
import asyncio
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from loguru import logger
import redis
import json
from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import time

from config import Config
from exchanges.base import BaseExchange

Base = declarative_base()


class FundingRate(Base):
    """Funding rate database model"""
    __tablename__ = 'funding_rates'
    
    id = Column(Integer, primary_key=True)
    exchange = Column(String, nullable=False)
    symbol = Column(String, nullable=False)
    funding_rate = Column(Float, nullable=False)
    annualized_rate = Column(Float, nullable=False)
    mark_price = Column(Float)
    index_price = Column(Float)
    timestamp = Column(DateTime, nullable=False)
    next_funding_time = Column(DateTime)
    

class OrderbookSnapshot(Base):
    """Orderbook snapshot database model"""
    __tablename__ = 'orderbook_snapshots'
    
    id = Column(Integer, primary_key=True)
    exchange = Column(String, nullable=False)
    symbol = Column(String, nullable=False)
    bid = Column(Float, nullable=False)
    ask = Column(Float, nullable=False)
    mid = Column(Float, nullable=False)
    spread_bps = Column(Float, nullable=False)
    bid_size = Column(Float)
    ask_size = Column(Float)
    timestamp = Column(DateTime, nullable=False)
    

class ArbitrageOpportunity(Base):
    """Arbitrage opportunity database model"""
    __tablename__ = 'arbitrage_opportunities'
    
    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, nullable=False)
    symbol = Column(String, nullable=False)
    long_exchange = Column(String, nullable=False)
    short_exchange = Column(String, nullable=False)
    long_funding_rate = Column(Float, nullable=False)
    short_funding_rate = Column(Float, nullable=False)
    spread_bps = Column(Float, nullable=False)
    annualized_spread = Column(Float, nullable=False)
    long_price = Column(Float)
    short_price = Column(Float)
    price_divergence_bps = Column(Float)
    is_actionable = Column(Boolean, default=False)
    execution_cost_bps = Column(Float)
    net_spread_bps = Column(Float)


class DataCollector:
    """Main data collection class"""
    
    def __init__(self, exchanges: Dict[str, BaseExchange]):
        """Initialize data collector"""
        self.exchanges = exchanges
        self.symbols = Config.SYMBOLS
        self.redis_client = None
        self.db_engine = None
        self.session = None
        self._initialize_storage()
        
    def _initialize_storage(self):
        """Initialize database and cache"""
        try:
            # Initialize Redis for real-time data
            self.redis_client = redis.Redis.from_url(Config.REDIS_URL, decode_responses=True)
            self.redis_client.ping()
            logger.info("Connected to Redis")
            
            # Initialize PostgreSQL for historical data
            self.db_engine = create_engine(Config.DATABASE_URL)
            Base.metadata.create_all(self.db_engine)
            Session = sessionmaker(bind=self.db_engine)
            self.session = Session()
            logger.info("Connected to PostgreSQL")
            
        except Exception as e:
            logger.error(f"Failed to initialize storage: {e}")
            raise
            
    async def collect_funding_rates(self) -> Dict[str, Dict]:
        """Collect funding rates from all exchanges"""
        funding_data = {}
        
        tasks = []
        for exchange_id, exchange in self.exchanges.items():
            for symbol in self.symbols:
                tasks.append(self._fetch_single_funding(exchange_id, exchange, symbol))
                
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        for result in results:
            if isinstance(result, dict) and not isinstance(result, Exception):
                key = f"{result['exchange']}:{result['symbol']}"
                funding_data[key] = result
                
                # Store in Redis cache
                self._cache_funding_rate(result)
                
                # Store in database
                self._store_funding_rate(result)
                
        return funding_data
        
    async def _fetch_single_funding(self, exchange_id: str, exchange: BaseExchange, symbol: str) -> Dict:
        """Fetch funding rate for a single exchange/symbol pair"""
        try:
            funding = await exchange.fetch_funding_rate(symbol)
            orderbook = await exchange.fetch_orderbook(symbol, limit=5)
            
            if funding and orderbook:
                return {
                    'exchange': exchange_id,
                    'symbol': symbol,
                    'funding_rate': funding['rate'],
                    'annualized_rate': funding['annualized_rate'],
                    'timestamp': datetime.fromtimestamp(funding['timestamp'] / 1000),
                    'next_funding': funding.get('next_funding'),
                    'bid': orderbook['bid'],
                    'ask': orderbook['ask'],
                    'mid': orderbook['mid'],
                    'spread_bps': orderbook['spread_bps']
                }
                
        except Exception as e:
            logger.error(f"Error fetching funding for {symbol} on {exchange_id}: {e}")
            return {'error': str(e)}
            
    def _cache_funding_rate(self, data: Dict):
        """Cache funding rate in Redis"""
        try:
            key = f"funding:{data['exchange']}:{data['symbol']}"
            
            # Convert datetime to string for JSON serialization
            cache_data = data.copy()
            cache_data['timestamp'] = data['timestamp'].isoformat()
            if cache_data.get('next_funding'):
                cache_data['next_funding'] = cache_data['next_funding'].isoformat()
                
            # Store with 1 hour expiry
            self.redis_client.setex(key, 3600, json.dumps(cache_data))
            
            # Also store in sorted set for time series
            ts_key = f"funding_ts:{data['exchange']}:{data['symbol']}"
            self.redis_client.zadd(
                ts_key,
                {json.dumps(cache_data): data['timestamp'].timestamp()}
            )
            
            # Trim to keep only last 24 hours
            cutoff_time = (datetime.now() - timedelta(hours=24)).timestamp()
            self.redis_client.zremrangebyscore(ts_key, 0, cutoff_time)
            
        except Exception as e:
            logger.error(f"Error caching funding rate: {e}")
            
    def _store_funding_rate(self, data: Dict):
        """Store funding rate in database"""
        try:
            funding_rate = FundingRate(
                exchange=data['exchange'],
                symbol=data['symbol'],
                funding_rate=data['funding_rate'],
                annualized_rate=data['annualized_rate'],
                mark_price=data.get('mid'),
                timestamp=data['timestamp'],
                next_funding_time=data.get('next_funding')
            )
            
            self.session.add(funding_rate)
            self.session.commit()
            
        except Exception as e:
            logger.error(f"Error storing funding rate: {e}")
            self.session.rollback()
            
    async def identify_arbitrage_opportunities(self, funding_data: Dict[str, Dict]) -> List[Dict]:
        """Identify arbitrage opportunities from funding rates"""
        opportunities = []
        
        # Group by symbol
        symbol_data = {}
        for key, data in funding_data.items():
            if 'error' not in data:
                symbol = data['symbol']
                if symbol not in symbol_data:
                    symbol_data[symbol] = []
                symbol_data[symbol].append(data)
                
        # Find opportunities for each symbol
        for symbol, exchange_data in symbol_data.items():
            if len(exchange_data) < 2:
                continue
                
            # Sort by funding rate
            exchange_data.sort(key=lambda x: x['funding_rate'])
            
            # Check all pairs
            for i in range(len(exchange_data)):
                for j in range(i + 1, len(exchange_data)):
                    low_funding = exchange_data[i]
                    high_funding = exchange_data[j]
                    
                    # Calculate spread
                    spread = high_funding['funding_rate'] - low_funding['funding_rate']
                    spread_bps = spread * 10000
                    annualized_spread = spread * 3 * 365  # 8-hour funding
                    
                    # Calculate price divergence
                    price_div = abs(high_funding['mid'] - low_funding['mid']) / low_funding['mid']
                    price_div_bps = price_div * 10000
                    
                    # Calculate execution costs
                    exec_cost = self._calculate_execution_cost(
                        low_funding['spread_bps'],
                        high_funding['spread_bps']
                    )
                    
                    # Net spread after costs
                    net_spread = spread_bps - exec_cost
                    
                    # Check if opportunity is actionable
                    is_actionable = (
                        net_spread > Config.risk.min_funding_spread_bps and
                        price_div_bps < 50  # Max 50 bps price divergence
                    )
                    
                    opportunity = {
                        'timestamp': datetime.now(),
                        'symbol': symbol,
                        'long_exchange': low_funding['exchange'],
                        'short_exchange': high_funding['exchange'],
                        'long_funding_rate': low_funding['funding_rate'],
                        'short_funding_rate': high_funding['funding_rate'],
                        'spread_bps': spread_bps,
                        'annualized_spread': annualized_spread,
                        'long_price': low_funding['mid'],
                        'short_price': high_funding['mid'],
                        'price_divergence_bps': price_div_bps,
                        'execution_cost_bps': exec_cost,
                        'net_spread_bps': net_spread,
                        'is_actionable': is_actionable
                    }
                    
                    opportunities.append(opportunity)
                    
                    # Store in database if actionable
                    if is_actionable:
                        self._store_opportunity(opportunity)
                        
        # Sort by net spread
        opportunities.sort(key=lambda x: x['net_spread_bps'], reverse=True)
        
        return opportunities
        
    def _calculate_execution_cost(self, long_spread: float, short_spread: float) -> float:
        """Calculate total execution cost in basis points"""
        # Assume we need to cross the spread on both sides
        # Plus trading fees (maker: 2bps, taker: 5bps)
        maker_fee = 2  # basis points
        taker_fee = 5  # basis points
        
        # Use limit orders where possible
        if long_spread < 5 and short_spread < 5:
            # Can use limit orders
            total_cost = maker_fee * 2  # Both sides
        else:
            # Need market orders
            total_cost = taker_fee * 2 + (long_spread + short_spread) / 2
            
        return total_cost
        
    def _store_opportunity(self, opportunity: Dict):
        """Store arbitrage opportunity in database"""
        try:
            arb_opp = ArbitrageOpportunity(**opportunity)
            self.session.add(arb_opp)
            self.session.commit()
            
        except Exception as e:
            logger.error(f"Error storing opportunity: {e}")
            self.session.rollback()
            
    async def stream_funding_updates(self, callback):
        """Stream real-time funding rate updates"""
        tasks = []
        
        for exchange_id, exchange in self.exchanges.items():
            # Create callback wrapper to add exchange info
            async def wrapped_callback(data, exc_id=exchange_id):
                data['exchange'] = exc_id
                await callback(data)
                self._cache_funding_rate(data)
                
            tasks.append(exchange.stream_funding_rates(self.symbols, wrapped_callback))
            
        await asyncio.gather(*tasks)
        
    def get_historical_funding(self, symbol: str, exchange: str, days: int = 30) -> pd.DataFrame:
        """Get historical funding rates from database"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            
            query = self.session.query(FundingRate).filter(
                FundingRate.symbol == symbol,
                FundingRate.exchange == exchange,
                FundingRate.timestamp >= cutoff_date
            ).order_by(FundingRate.timestamp)
            
            data = []
            for rate in query:
                data.append({
                    'timestamp': rate.timestamp,
                    'funding_rate': rate.funding_rate,
                    'annualized_rate': rate.annualized_rate,
                    'mark_price': rate.mark_price
                })
                
            df = pd.DataFrame(data)
            if not df.empty:
                df.set_index('timestamp', inplace=True)
                
            return df
            
        except Exception as e:
            logger.error(f"Error fetching historical funding: {e}")
            return pd.DataFrame()
            
    def get_funding_statistics(self, symbol: str, exchange: str, days: int = 30) -> Dict:
        """Calculate funding rate statistics"""
        df = self.get_historical_funding(symbol, exchange, days)
        
        if df.empty:
            return {}
            
        stats = {
            'mean': df['funding_rate'].mean(),
            'std': df['funding_rate'].std(),
            'min': df['funding_rate'].min(),
            'max': df['funding_rate'].max(),
            'skew': df['funding_rate'].skew(),
            'kurtosis': df['funding_rate'].kurtosis(),
            'sharpe': (df['funding_rate'].mean() / df['funding_rate'].std()) * np.sqrt(365 * 3),
            'count': len(df),
            'total_funding': df['funding_rate'].sum(),
            'annualized_mean': df['annualized_rate'].mean()
        }
        
        return stats
