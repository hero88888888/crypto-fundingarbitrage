#!/bin/bash

# Crypto Funding Arbitrage Setup Script

echo "🚀 Setting up Crypto Funding Arbitrage System..."

# Create necessary directories
echo "Creating directories..."
mkdir -p logs
mkdir -p results
mkdir -p data

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Copy environment file if not exists
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "⚠️  Please edit .env file with your API credentials"
fi

# Check PostgreSQL
echo "Checking PostgreSQL..."
if command -v psql &> /dev/null; then
    echo "✅ PostgreSQL found"
else
    echo "⚠️  PostgreSQL not found. Please install PostgreSQL"
fi

# Check Redis
echo "Checking Redis..."
if command -v redis-cli &> /dev/null; then
    echo "✅ Redis found"
else
    echo "⚠️  Redis not found. Please install Redis"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your exchange API credentials"
echo "2. Start PostgreSQL and Redis services"
echo "3. Run backtest: python main.py --mode backtest"
echo "4. Run paper trading: python main.py --mode paper"
echo "5. Launch dashboard: python main.py --mode paper --dashboard"
echo ""
echo "⚠️  WARNING: Never run live mode without thorough testing!"
