"""
FastAPI server for CryptoArb mobile app
Provides REST API and WebSocket endpoints for real-time data
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from contextlib import asynccontextmanager
import uvicorn
import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from pydantic import BaseModel
import jwt
from loguru import logger

from cryptoarb import Config, FundingArbitrageStrategy, RiskManager, DataCollector
from cryptoarb.exchanges.base import BaseExchange


# ============================================================================
# Data Models
# ============================================================================

class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    expires_in: int


class PositionResponse(BaseModel):
    id: str
    symbol: str
    long_exchange: str
    short_exchange: str
    size: float
    entry_price: float
    current_price: float
    pnl: float
    pnl_percent: float
    funding_captured: float
    age_hours: float
    status: str


class MetricsResponse(BaseModel):
    total_capital: float
    current_equity: float
    total_pnl: float
    total_pnl_percent: float
    daily_pnl: float
    daily_pnl_percent: float
    positions_count: int
    total_exposure: float
    current_leverage: float
    max_drawdown: float
    sharpe_ratio: float
    win_rate: float


class OpportunityResponse(BaseModel):
    symbol: str
    long_exchange: str
    short_exchange: str
    spread_bps: float
    net_spread_bps: float
    annualized_return: float
    confidence: float
    recommended_size: float
    timestamp: datetime


class AlertResponse(BaseModel):
    id: str
    type: str  # 'trade', 'risk', 'opportunity', 'system'
    severity: str  # 'info', 'warning', 'critical'
    message: str
    timestamp: datetime
    data: Optional[Dict] = None


class TradeSignal(BaseModel):
    symbol: str
    action: str  # 'open', 'close', 'adjust'
    size: float
    max_slippage_bps: Optional[float] = 10


# ============================================================================
# App Instance & State
# ============================================================================

class AppState:
    def __init__(self):
        self.config = Config()
        self.risk_manager = RiskManager(initial_capital=100000)
        self.strategy = None
        self.data_collector = None
        self.exchanges = {}
        self.websocket_clients = set()
        self.is_running = False
        self.metrics_cache = {}
        self.opportunities_cache = []
        self.alerts = []
        
state = AppState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown logic"""
    # Startup
    logger.info("Starting CryptoArb API Server")
    
    # Initialize exchanges (mock for demo)
    # In production, initialize real exchanges
    state.exchanges = {}
    state.strategy = FundingArbitrageStrategy(state.exchanges, state.risk_manager)
    state.data_collector = DataCollector(state.exchanges)
    
    # Start background tasks
    asyncio.create_task(update_metrics_loop())
    asyncio.create_task(scan_opportunities_loop())
    
    yield
    
    # Shutdown
    logger.info("Shutting down CryptoArb API Server")
    state.is_running = False


app = FastAPI(
    title="CryptoArb Mobile API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration for mobile app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# Authentication
# ============================================================================

SECRET_KEY = "your-secret-key-change-in-production"
security = HTTPBearer()


def create_token(username: str) -> str:
    """Create JWT token"""
    payload = {
        "sub": username,
        "exp": datetime.utcnow() + timedelta(hours=24)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """Verify JWT token"""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload["sub"]
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


# ============================================================================
# API Endpoints
# ============================================================================

@app.post("/api/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Authenticate user and return token"""
    # Simplified auth for demo - implement proper authentication
    if request.username == "demo" and request.password == "demo123":
        token = create_token(request.username)
        return LoginResponse(token=token, expires_in=86400)
    raise HTTPException(status_code=401, detail="Invalid credentials")


@app.get("/api/metrics", response_model=MetricsResponse)
async def get_metrics(username: str = Depends(verify_token)):
    """Get current metrics"""
    risk_report = state.risk_manager.get_risk_report()
    
    return MetricsResponse(
        total_capital=state.risk_manager.initial_capital,
        current_equity=risk_report['capital']['current'],
        total_pnl=risk_report['capital']['pnl'],
        total_pnl_percent=risk_report['capital']['pnl_pct'],
        daily_pnl=state.metrics_cache.get('daily_pnl', 0),
        daily_pnl_percent=state.metrics_cache.get('daily_pnl_pct', 0),
        positions_count=risk_report['positions']['count'],
        total_exposure=risk_report['positions']['total_exposure'],
        current_leverage=risk_report['positions']['leverage'],
        max_drawdown=risk_report['risk_metrics']['max_drawdown'],
        sharpe_ratio=risk_report['risk_metrics']['sharpe_ratio'],
        win_rate=state.metrics_cache.get('win_rate', 0)
    )


@app.get("/api/positions", response_model=List[PositionResponse])
async def get_positions(username: str = Depends(verify_token)):
    """Get current positions"""
    positions = []
    
    for position_id, position in state.risk_manager.positions.items():
        # Calculate current metrics
        current_price = position.entry_prices['long']  # Mock
        pnl = (current_price - position.entry_prices['long']) * position.long_size
        pnl_percent = (pnl / (position.entry_prices['long'] * position.long_size)) * 100
        age_hours = (datetime.now() - position.entry_time).total_seconds() / 3600
        
        positions.append(PositionResponse(
            id=position.id,
            symbol=position.symbol,
            long_exchange=position.long_exchange,
            short_exchange=position.short_exchange,
            size=position.long_size,
            entry_price=position.entry_prices['long'],
            current_price=current_price,
            pnl=pnl,
            pnl_percent=pnl_percent,
            funding_captured=position.funding_collected,
            age_hours=age_hours,
            status="active"
        ))
    
    return positions


@app.get("/api/opportunities", response_model=List[OpportunityResponse])
async def get_opportunities(
    username: str = Depends(verify_token),
    min_spread: Optional[float] = 10
):
    """Get current arbitrage opportunities"""
    opportunities = []
    
    for opp in state.opportunities_cache[:20]:  # Limit to top 20
        if opp.get('spread_bps', 0) >= min_spread:
            opportunities.append(OpportunityResponse(
                symbol=opp['symbol'],
                long_exchange=opp['long_exchange'],
                short_exchange=opp['short_exchange'],
                spread_bps=opp['spread_bps'],
                net_spread_bps=opp.get('net_spread_bps', opp['spread_bps'] - 5),
                annualized_return=opp.get('annualized_return', opp['spread_bps'] * 365 / 100),
                confidence=opp.get('confidence', 0.5),
                recommended_size=opp.get('recommended_size', 10000),
                timestamp=datetime.now()
            ))
    
    return opportunities


@app.get("/api/alerts", response_model=List[AlertResponse])
async def get_alerts(
    username: str = Depends(verify_token),
    limit: int = 50
):
    """Get recent alerts"""
    return state.alerts[-limit:]


@app.post("/api/trade/signal")
async def execute_trade_signal(
    signal: TradeSignal,
    username: str = Depends(verify_token)
):
    """Execute a trade signal"""
    # Safety check - only allow in paper mode for mobile
    if state.config.mode == "live":
        raise HTTPException(
            status_code=403, 
            detail="Live trading not allowed from mobile for safety"
        )
    
    # Process signal
    logger.info(f"Received trade signal: {signal}")
    
    # Mock execution
    return {
        "status": "executed",
        "signal": signal.dict(),
        "execution_time": datetime.now(),
        "message": "Signal processed successfully"
    }


@app.get("/api/performance/history")
async def get_performance_history(
    username: str = Depends(verify_token),
    days: int = 30
):
    """Get historical performance data"""
    # Generate mock data for demo
    dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
    equity_curve = [state.risk_manager.initial_capital]
    
    for i in range(1, days):
        # Mock daily returns
        daily_return = np.random.normal(0.002, 0.01)
        equity_curve.append(equity_curve[-1] * (1 + daily_return))
    
    return {
        "dates": [d.isoformat() for d in dates],
        "equity": equity_curve,
        "daily_pnl": [equity_curve[i] - equity_curve[i-1] if i > 0 else 0 for i in range(len(equity_curve))],
        "drawdown": [(max(equity_curve[:i+1]) - equity_curve[i]) / max(equity_curve[:i+1]) * 100 for i in range(len(equity_curve))]
    }


@app.get("/api/settings")
async def get_settings(username: str = Depends(verify_token)):
    """Get current settings"""
    return {
        "mode": state.config.mode,
        "max_position_size": state.config.risk.max_position_size_usd,
        "max_leverage": state.config.risk.max_leverage,
        "min_spread_bps": state.config.risk.min_funding_spread_bps,
        "exchanges": list(state.exchanges.keys()),
        "symbols": state.config.SYMBOLS[:10]
    }


@app.post("/api/settings")
async def update_settings(
    settings: Dict,
    username: str = Depends(verify_token)
):
    """Update settings"""
    # Update configuration
    if 'max_position_size' in settings:
        state.config.risk.max_position_size_usd = settings['max_position_size']
    if 'max_leverage' in settings:
        state.config.risk.max_leverage = settings['max_leverage']
    
    return {"status": "updated", "settings": settings}


# ============================================================================
# WebSocket Endpoint
# ============================================================================

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket for real-time updates"""
    await websocket.accept()
    state.websocket_clients.add(websocket)
    
    try:
        while True:
            # Send updates every second
            await asyncio.sleep(1)
            
            # Send current metrics
            metrics = await get_metrics("ws_user")
            await websocket.send_json({
                "type": "metrics",
                "data": metrics.dict()
            })
            
            # Send new opportunities if any
            if state.opportunities_cache:
                await websocket.send_json({
                    "type": "opportunities",
                    "data": [opp for opp in state.opportunities_cache[:5]]
                })
            
            # Send alerts if any
            if state.alerts:
                recent_alerts = state.alerts[-5:]
                await websocket.send_json({
                    "type": "alerts",
                    "data": [alert.dict() for alert in recent_alerts]
                })
                
    except WebSocketDisconnect:
        state.websocket_clients.remove(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        state.websocket_clients.remove(websocket)


# ============================================================================
# Background Tasks
# ============================================================================

async def update_metrics_loop():
    """Update metrics periodically"""
    while True:
        try:
            # Calculate daily P&L
            # Mock calculation - in production, query from database
            state.metrics_cache['daily_pnl'] = np.random.normal(500, 200)
            state.metrics_cache['daily_pnl_pct'] = state.metrics_cache['daily_pnl'] / state.risk_manager.initial_capital * 100
            state.metrics_cache['win_rate'] = 0.65 + np.random.normal(0, 0.05)
            
            await asyncio.sleep(10)  # Update every 10 seconds
        except Exception as e:
            logger.error(f"Error updating metrics: {e}")
            await asyncio.sleep(10)


async def scan_opportunities_loop():
    """Scan for opportunities periodically"""
    while True:
        try:
            # Mock opportunity scanning
            opportunities = []
            
            for symbol in state.config.SYMBOLS[:5]:
                for i in range(2):
                    spread = np.random.uniform(5, 50)
                    opportunities.append({
                        'symbol': symbol,
                        'long_exchange': 'binance',
                        'short_exchange': 'bybit',
                        'spread_bps': spread,
                        'net_spread_bps': spread - 5,
                        'annualized_return': spread * 365 / 100,
                        'confidence': np.random.uniform(0.5, 0.9),
                        'recommended_size': min(50000, state.risk_manager.initial_capital * 0.1)
                    })
            
            # Sort by spread
            opportunities.sort(key=lambda x: x['spread_bps'], reverse=True)
            state.opportunities_cache = opportunities
            
            # Generate alerts for high opportunities
            for opp in opportunities[:3]:
                if opp['spread_bps'] > 30:
                    alert = AlertResponse(
                        id=f"alert_{datetime.now().timestamp()}",
                        type='opportunity',
                        severity='info',
                        message=f"High spread opportunity: {opp['symbol']} at {opp['spread_bps']:.1f} bps",
                        timestamp=datetime.now(),
                        data=opp
                    )
                    state.alerts.append(alert)
                    
                    # Keep only last 100 alerts
                    state.alerts = state.alerts[-100:]
            
            await asyncio.sleep(30)  # Scan every 30 seconds
        except Exception as e:
            logger.error(f"Error scanning opportunities: {e}")
            await asyncio.sleep(30)


# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    logger.info("Starting CryptoArb API Server")
    uvicorn.run(
        "api_server:app",
        host="0.0.0.0",
        port=8080,
        reload=True
    )
