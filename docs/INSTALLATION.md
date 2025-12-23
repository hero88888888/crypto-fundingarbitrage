# Installation Guide

## Table of Contents
- [Prerequisites](#prerequisites)
- [Installation Methods](#installation-methods)
- [Configuration](#configuration)
- [Database Setup](#database-setup)
- [Exchange Setup](#exchange-setup)
- [Verification](#verification)
- [Troubleshooting](#troubleshooting)

## Prerequisites

### System Requirements
- **Operating System**: Linux, macOS, or Windows 10+
- **Python**: 3.8 or higher
- **Memory**: Minimum 4GB RAM, 8GB+ recommended
- **Storage**: 10GB free space for data and logs
- **Network**: Stable internet connection for real-time data

### Required Software
```bash
# Check Python version
python --version  # Should be 3.8+

# Check pip
pip --version

# Install PostgreSQL (optional for full features)
# macOS
brew install postgresql

# Ubuntu/Debian
sudo apt-get install postgresql postgresql-contrib

# Install Redis (optional for caching)
# macOS
brew install redis

# Ubuntu/Debian
sudo apt-get install redis-server
```

## Installation Methods

### Method 1: Install from PyPI (Recommended)

```bash
# Basic installation
pip install cryptoarb

# With all optional dependencies
pip install cryptoarb[all]

# For specific features
pip install cryptoarb[dashboard]  # Dashboard support
pip install cryptoarb[backtest]   # Advanced backtesting
pip install cryptoarb[dev]        # Development tools
```

### Method 2: Install from Source

```bash
# Clone the repository
git clone https://github.com/yourusername/cryptoarb.git
cd cryptoarb

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install in development mode
pip install -e .

# Or with all dependencies
pip install -e .[all]
```

### Method 3: Using Docker

```bash
# Pull the Docker image
docker pull cryptoarb/cryptoarb:latest

# Run with configuration
docker run -v $(pwd)/config:/app/config cryptoarb/cryptoarb
```

### Method 4: Using Conda

```bash
# Create conda environment
conda create -n cryptoarb python=3.9
conda activate cryptoarb

# Install CryptoArb
pip install cryptoarb
```

## Configuration

### Step 1: Create Configuration File

```bash
# Generate default configuration
cryptoarb config --create

# This creates cryptoarb_config.yaml
```

### Step 2: Set Up Environment Variables

Create `.env` file in your project directory:

```bash
# Copy example environment file
cp .env.example .env

# Edit with your settings
nano .env  # or use your preferred editor
```

Required environment variables:

```env
# Exchange API Keys (at least 2 exchanges needed)
BINANCE_API_KEY=your_binance_api_key
BINANCE_API_SECRET=your_binance_api_secret

BYBIT_API_KEY=your_bybit_api_key
BYBIT_API_SECRET=your_bybit_api_secret

# Optional: Additional exchanges
OKX_API_KEY=your_okx_api_key
OKX_API_SECRET=your_okx_api_secret
OKX_PASSPHRASE=your_okx_passphrase

# Database Configuration (optional)
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=crypto_funding
POSTGRES_USER=postgres
POSTGRES_PASSWORD=yourpassword

# Redis Configuration (optional)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=

# Risk Management
MAX_POSITION_SIZE_USD=100000
MAX_LEVERAGE=3
MIN_FUNDING_SPREAD_BPS=10

# Monitoring (optional)
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

### Step 3: Configure API Keys

#### Binance
1. Go to [Binance API Management](https://www.binance.com/en/my/settings/api-management)
2. Create new API key
3. Enable Futures trading
4. Whitelist IP addresses (recommended)
5. Save API key and secret

#### Bybit
1. Visit [Bybit API Management](https://www.bybit.com/app/user/api-management)
2. Create new API key
3. Set permissions: Read, Trade
4. Configure IP whitelist
5. Save credentials

#### OKX
1. Navigate to [OKX API](https://www.okx.com/account/my-api)
2. Create API key with Trade permission
3. Set passphrase
4. Configure IP whitelist
5. Save all credentials

## Database Setup

### PostgreSQL Setup

```bash
# Start PostgreSQL service
# macOS
brew services start postgresql

# Linux
sudo systemctl start postgresql

# Create database
createdb crypto_funding

# Create user (optional)
psql -c "CREATE USER cryptoarb WITH PASSWORD 'yourpassword';"
psql -c "GRANT ALL PRIVILEGES ON DATABASE crypto_funding TO cryptoarb;"

# Initialize schema
python -c "from cryptoarb.data_collection import Base, engine; Base.metadata.create_all(engine)"
```

### Redis Setup

```bash
# Start Redis service
# macOS
brew services start redis

# Linux
sudo systemctl start redis

# Test connection
redis-cli ping  # Should return "PONG"
```

## Verification

### Step 1: Verify Installation

```bash
# Check installation
python -c "import cryptoarb; print(cryptoarb.__version__)"

# Check CLI
cryptoarb --version
```

### Step 2: Validate Configuration

```bash
# Validate configuration file
cryptoarb config --validate cryptoarb_config.yaml

# Test exchange connections
python -c "
from cryptoarb import Config
config = Config()
print('Configuration loaded successfully')
"
```

### Step 3: Run Test Suite

```bash
# Run built-in tests
python -m pytest cryptoarb/tests/

# Or using the test script
python test_system.py
```

### Step 4: Test with Demo Data

```bash
# Run backtest with synthetic data
cryptoarb backtest --start 2023-01-01 --end 2023-01-31 --capital 10000

# Analyze current markets
cryptoarb analyze --exchanges binance bybit
```

## Advanced Setup

### Production Deployment

```bash
# Install production dependencies
pip install gunicorn supervisor nginx

# Set up systemd service
sudo cp cryptoarb.service /etc/systemd/system/
sudo systemctl enable cryptoarb
sudo systemctl start cryptoarb
```

### Monitoring Setup

```bash
# Install monitoring tools
pip install prometheus-client grafana

# Configure Prometheus
# Add to prometheus.yml:
scrape_configs:
  - job_name: 'cryptoarb'
    static_configs:
      - targets: ['localhost:8000']

# Start monitoring
cryptoarb-dashboard  # Streamlit dashboard
```

### Security Hardening

```bash
# Use secrets management
pip install python-decouple vault

# Encrypt sensitive data
openssl enc -aes-256-cbc -salt -in .env -out .env.enc

# Set file permissions
chmod 600 .env
chmod 600 cryptoarb_config.yaml
```

## Troubleshooting

### Common Issues

#### ImportError: No module named 'cryptoarb'
```bash
# Ensure package is installed
pip install --upgrade cryptoarb

# Check Python path
python -c "import sys; print(sys.path)"
```

#### Database Connection Error
```bash
# Check PostgreSQL is running
pg_isready

# Check connection string
python -c "from cryptoarb import Config; print(Config.DATABASE_URL)"

# Test connection
psql -h localhost -U postgres -d crypto_funding
```

#### Exchange API Errors
```python
# Test exchange connection
from cryptoarb.exchanges import BaseExchange
exchange = BaseExchange('binance', {'api_key': 'xxx', 'api_secret': 'yyy'})
# Check for errors
```

#### WebSocket Connection Issues
```bash
# Check firewall settings
sudo ufw status

# Test WebSocket connectivity
python -c "
import websocket
ws = websocket.create_connection('wss://stream.binance.com:9443/ws')
print('WebSocket connected')
ws.close()
"
```

### Getting Help

- Documentation: [https://cryptoarb.readthedocs.io](https://cryptoarb.readthedocs.io)
- Issues: [GitHub Issues](https://github.com/yourusername/cryptoarb/issues)
- Discord: [Join our Discord](https://discord.gg/cryptoarb)
- Email: support@cryptoarb.io

## Next Steps

After successful installation:

1. **Configure exchanges**: Add your API keys to `.env`
2. **Run backtest**: Test strategy with historical data
3. **Start paper trading**: Test with live data, simulated execution
4. **Monitor dashboard**: Launch the web interface
5. **Review documentation**: Read the full user guide

```bash
# Quick start commands
cryptoarb backtest --start 2023-01-01 --end 2023-12-31
cryptoarb paper --dashboard
cryptoarb analyze
```

## Updating

Keep CryptoArb up to date:

```bash
# Update from PyPI
pip install --upgrade cryptoarb

# Update from source
cd cryptoarb
git pull
pip install --upgrade -e .

# Check for updates
pip list --outdated | grep cryptoarb
```
