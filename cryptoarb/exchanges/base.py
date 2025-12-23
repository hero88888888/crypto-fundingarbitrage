"""
Base exchange connector with common functionality
"""
import asyncio
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
import ccxt.pro as ccxtpro
import pandas as pd
import numpy as np
from loguru import logger
from abc import ABC, abstractmethod
import time


class BaseExchange(ABC):
    """Base class for exchange connectors"""
    
    def __init__(self, exchange_id: str, config: Dict[str, Any]):
        """Initialize exchange connector"""
        self.exchange_id = exchange_id
        self.config = config
        self.exchange = None
        self.ws_exchange = None
        self.funding_rates = {}
        self.orderbooks = {}
        self.positions = {}
        self.last_update = {}
        self._initialize_exchange()
        
    def _initialize_exchange(self):
        """Initialize CCXT exchange instances"""
        try:
            # Initialize REST API client
            exchange_class = getattr(ccxtpro, self.exchange_id)
            self.exchange = exchange_class({
                'apiKey': self.config.get('api_key'),
                'secret': self.config.get('api_secret'),
                'password': self.config.get('passphrase'),
                'enableRateLimit': True,
                'options': self.config.get('options', {})
            })
            
            # Initialize WebSocket client for streaming
            self.ws_exchange = exchange_class({
                'apiKey': self.config.get('api_key'),
                'secret': self.config.get('api_secret'),
                'password': self.config.get('passphrase'),
                'enableRateLimit': True,
                'options': self.config.get('options', {})
            })
            
            logger.info(f"Initialized {self.exchange_id} exchange connector")
            
        except Exception as e:
            logger.error(f"Failed to initialize {self.exchange_id}: {e}")
            raise
            
    async def fetch_funding_rate(self, symbol: str) -> Optional[Dict]:
        """Fetch current funding rate for a symbol"""
        try:
            # Fetch funding rate
            funding = await self.exchange.fetch_funding_rate(symbol)
            
            # Store in cache
            self.funding_rates[symbol] = {
                'rate': funding['fundingRate'],
                'timestamp': funding['timestamp'],
                'datetime': funding['datetime'],
                'next_funding': funding.get('fundingDatetime'),
                'interval_hours': 8  # Most exchanges use 8-hour intervals
            }
            
            # Calculate annualized rate
            hourly_rate = funding['fundingRate'] / 8
            self.funding_rates[symbol]['annualized_rate'] = hourly_rate * 24 * 365
            
            return self.funding_rates[symbol]
            
        except Exception as e:
            logger.error(f"Error fetching funding rate for {symbol} on {self.exchange_id}: {e}")
            return None
            
    async def fetch_funding_history(self, symbol: str, since: Optional[int] = None, limit: int = 100) -> pd.DataFrame:
        """Fetch historical funding rates"""
        try:
            if since is None:
                since = int((datetime.now() - timedelta(days=30)).timestamp() * 1000)
                
            history = await self.exchange.fetch_funding_rate_history(symbol, since=since, limit=limit)
            
            if not history:
                return pd.DataFrame()
                
            df = pd.DataFrame(history)
            df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
            df['annualized_rate'] = df['fundingRate'] * 3 * 365  # 8-hour funding * 3 * 365
            df.set_index('datetime', inplace=True)
            
            return df
            
        except Exception as e:
            logger.error(f"Error fetching funding history for {symbol} on {self.exchange_id}: {e}")
            return pd.DataFrame()
            
    async def fetch_orderbook(self, symbol: str, limit: int = 20) -> Optional[Dict]:
        """Fetch orderbook for a symbol"""
        try:
            orderbook = await self.exchange.fetch_order_book(symbol, limit)
            
            # Calculate spread and mid price
            if orderbook['bids'] and orderbook['asks']:
                best_bid = orderbook['bids'][0][0]
                best_ask = orderbook['asks'][0][0]
                mid_price = (best_bid + best_ask) / 2
                spread_bps = ((best_ask - best_bid) / mid_price) * 10000
                
                self.orderbooks[symbol] = {
                    'bid': best_bid,
                    'ask': best_ask,
                    'mid': mid_price,
                    'spread_bps': spread_bps,
                    'bid_size': orderbook['bids'][0][1],
                    'ask_size': orderbook['asks'][0][1],
                    'timestamp': orderbook['timestamp'],
                    'orderbook': orderbook
                }
                
                return self.orderbooks[symbol]
                
        except Exception as e:
            logger.error(f"Error fetching orderbook for {symbol} on {self.exchange_id}: {e}")
            return None
            
    async def stream_funding_rates(self, symbols: List[str], callback):
        """Stream funding rates via WebSocket"""
        try:
            while True:
                for symbol in symbols:
                    try:
                        # Watch funding rate updates
                        funding = await self.ws_exchange.watch_funding_rate(symbol)
                        
                        # Process update
                        processed_funding = {
                            'exchange': self.exchange_id,
                            'symbol': symbol,
                            'rate': funding['fundingRate'],
                            'timestamp': funding['timestamp'],
                            'annualized_rate': funding['fundingRate'] * 3 * 365
                        }
                        
                        # Call callback function
                        await callback(processed_funding)
                        
                    except Exception as e:
                        logger.error(f"Error streaming funding for {symbol}: {e}")
                        await asyncio.sleep(1)
                        
        except Exception as e:
            logger.error(f"Streaming error on {self.exchange_id}: {e}")
            
    async def stream_orderbooks(self, symbols: List[str], callback):
        """Stream orderbook updates via WebSocket"""
        try:
            while True:
                for symbol in symbols:
                    try:
                        # Watch orderbook updates
                        orderbook = await self.ws_exchange.watch_order_book(symbol)
                        
                        # Process update
                        if orderbook['bids'] and orderbook['asks']:
                            best_bid = orderbook['bids'][0][0]
                            best_ask = orderbook['asks'][0][0]
                            mid_price = (best_bid + best_ask) / 2
                            
                            processed_orderbook = {
                                'exchange': self.exchange_id,
                                'symbol': symbol,
                                'bid': best_bid,
                                'ask': best_ask,
                                'mid': mid_price,
                                'spread_bps': ((best_ask - best_bid) / mid_price) * 10000,
                                'timestamp': orderbook['timestamp']
                            }
                            
                            # Call callback function
                            await callback(processed_orderbook)
                            
                    except Exception as e:
                        logger.error(f"Error streaming orderbook for {symbol}: {e}")
                        await asyncio.sleep(1)
                        
        except Exception as e:
            logger.error(f"Orderbook streaming error on {self.exchange_id}: {e}")
            
    async def fetch_balance(self) -> Dict:
        """Fetch account balance"""
        try:
            balance = await self.exchange.fetch_balance()
            
            # Extract relevant balances
            result = {
                'free': {},
                'used': {},
                'total': {}
            }
            
            for currency in balance['total']:
                if balance['total'][currency] > 0:
                    result['total'][currency] = balance['total'][currency]
                    result['free'][currency] = balance['free'][currency]
                    result['used'][currency] = balance['used'][currency]
                    
            return result
            
        except Exception as e:
            logger.error(f"Error fetching balance on {self.exchange_id}: {e}")
            return {}
            
    async def fetch_positions(self) -> List[Dict]:
        """Fetch open positions"""
        try:
            positions = await self.exchange.fetch_positions()
            
            processed_positions = []
            for pos in positions:
                if pos['contracts'] != 0:
                    processed_positions.append({
                        'symbol': pos['symbol'],
                        'side': pos['side'],
                        'contracts': pos['contracts'],
                        'notional': pos['notional'],
                        'unrealized_pnl': pos['unrealizedPnl'],
                        'realized_pnl': pos['realizedPnl'],
                        'percentage': pos['percentage'],
                        'mark_price': pos['markPrice'],
                        'entry_price': pos['info'].get('avgPrice', 0),
                        'leverage': pos['info'].get('leverage', 1),
                        'margin': pos['info'].get('margin', 0)
                    })
                    
            return processed_positions
            
        except Exception as e:
            logger.error(f"Error fetching positions on {self.exchange_id}: {e}")
            return []
            
    async def place_order(
        self,
        symbol: str,
        side: str,
        amount: float,
        price: Optional[float] = None,
        order_type: str = 'limit',
        params: Dict = {}
    ) -> Optional[Dict]:
        """Place an order"""
        try:
            if order_type == 'limit' and price is None:
                raise ValueError("Price required for limit orders")
                
            # Place order
            if order_type == 'market':
                order = await self.exchange.create_market_order(symbol, side, amount, params)
            else:
                order = await self.exchange.create_limit_order(symbol, side, amount, price, params)
                
            logger.info(f"Placed {order_type} {side} order for {amount} {symbol} on {self.exchange_id}")
            return order
            
        except Exception as e:
            logger.error(f"Error placing order on {self.exchange_id}: {e}")
            return None
            
    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        """Cancel an order"""
        try:
            await self.exchange.cancel_order(order_id, symbol)
            logger.info(f"Cancelled order {order_id} for {symbol} on {self.exchange_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error cancelling order on {self.exchange_id}: {e}")
            return False
            
    async def close(self):
        """Close exchange connections"""
        try:
            if self.exchange:
                await self.exchange.close()
            if self.ws_exchange:
                await self.ws_exchange.close()
            logger.info(f"Closed {self.exchange_id} connections")
            
        except Exception as e:
            logger.error(f"Error closing {self.exchange_id}: {e}")
            
    def calculate_execution_cost(self, size: float, side: str, use_limit: bool = True) -> Dict:
        """Calculate execution costs including fees and slippage"""
        if use_limit:
            fee_rate = 0.0002  # 2 bps maker fee
            slippage = 0
        else:
            fee_rate = 0.0005  # 5 bps taker fee
            slippage = 0.0005  # 5 bps slippage
            
        fee = size * fee_rate
        slippage_cost = size * slippage
        total_cost = fee + slippage_cost
        
        return {
            'fee': fee,
            'slippage': slippage_cost,
            'total': total_cost,
            'cost_bps': (total_cost / size) * 10000 if size > 0 else 0
        }
