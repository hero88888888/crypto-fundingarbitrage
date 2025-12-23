#!/bin/bash

# ============================================================================
# CryptoArb Automated Setup Script
# This script automates the setup process using GitHub Student Pack benefits
# ============================================================================

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Functions
print_header() {
    echo -e "\n${BLUE}============================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}============================================${NC}\n"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

# ============================================================================
# Welcome
# ============================================================================

clear
print_header "CryptoArb Professional Setup"
echo "This script will set up your crypto arbitrage system with:"
echo "• Python environment and dependencies"
echo "• Database configuration (PostgreSQL + Redis)"
echo "• Monitoring integration (Datadog, Sentry)"
echo "• Cloud deployment preparation"
echo "• Mobile app setup"
echo ""
read -p "Press Enter to begin setup..."

# ============================================================================
# Step 1: Check Prerequisites
# ============================================================================

print_header "Step 1: Checking Prerequisites"

# Check Python
if command -v python3 &> /dev/null; then
    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    print_success "Python installed: $PYTHON_VERSION"
else
    print_error "Python 3 not found. Please install Python 3.8+"
    exit 1
fi

# Check Node.js
if command -v node &> /dev/null; then
    NODE_VERSION=$(node --version)
    print_success "Node.js installed: $NODE_VERSION"
else
    print_warning "Node.js not found. Installing..."
    if [[ "$OSTYPE" == "darwin"* ]]; then
        brew install node
    else
        curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
        sudo apt-get install -y nodejs
    fi
fi

# Check Git
if command -v git &> /dev/null; then
    GIT_VERSION=$(git --version | cut -d' ' -f3)
    print_success "Git installed: $GIT_VERSION"
else
    print_error "Git not found. Please install Git"
    exit 1
fi

# Check Docker (optional)
if command -v docker &> /dev/null; then
    DOCKER_VERSION=$(docker --version | cut -d' ' -f3 | cut -d',' -f1)
    print_success "Docker installed: $DOCKER_VERSION"
else
    print_warning "Docker not found (optional for local development)"
fi

# ============================================================================
# Step 2: Python Environment Setup
# ============================================================================

print_header "Step 2: Setting up Python Environment"

# Create virtual environment
if [ ! -d "venv" ]; then
    print_info "Creating virtual environment..."
    python3 -m venv venv
    print_success "Virtual environment created"
else
    print_success "Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate
print_success "Virtual environment activated"

# Upgrade pip
pip install --upgrade pip setuptools wheel > /dev/null 2>&1
print_success "Pip upgraded"

# Install package in development mode
print_info "Installing CryptoArb package..."
pip install -e . > /dev/null 2>&1
print_success "CryptoArb package installed"

# Install all requirements
print_info "Installing dependencies..."
pip install -r requirements.txt > /dev/null 2>&1
print_success "Dependencies installed"

# Install monitoring tools
print_info "Installing monitoring tools..."
pip install datadog sentry-sdk > /dev/null 2>&1
print_success "Monitoring tools installed"

# ============================================================================
# Step 3: Database Setup
# ============================================================================

print_header "Step 3: Setting up Databases"

# PostgreSQL
if command -v psql &> /dev/null; then
    print_info "Setting up PostgreSQL..."
    
    # Create database if it doesn't exist
    if psql -lqt | cut -d \| -f 1 | grep -qw crypto_funding; then
        print_success "Database 'crypto_funding' already exists"
    else
        createdb crypto_funding
        print_success "Database 'crypto_funding' created"
    fi
    
    # Install TimescaleDB extension (optional)
    psql crypto_funding -c "CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;" 2>/dev/null || true
else
    print_warning "PostgreSQL not found. Install with: brew install postgresql"
fi

# Redis
if command -v redis-cli &> /dev/null; then
    # Check if Redis is running
    if redis-cli ping > /dev/null 2>&1; then
        print_success "Redis is running"
    else
        print_info "Starting Redis..."
        redis-server --daemonize yes
        print_success "Redis started"
    fi
else
    print_warning "Redis not found. Install with: brew install redis"
fi

# ============================================================================
# Step 4: Configuration Setup
# ============================================================================

print_header "Step 4: Configuration Setup"

# Create .env if it doesn't exist
if [ ! -f ".env" ]; then
    print_info "Creating .env file..."
    cp .env.example .env
    print_success ".env file created"
    print_warning "Please edit .env file with your API keys"
else
    print_success ".env file already exists"
fi

# Create directories
mkdir -p logs data backups
print_success "Created necessary directories"

# ============================================================================
# Step 5: GitHub Student Pack Services
# ============================================================================

print_header "Step 5: GitHub Student Pack Services"

echo "Please claim these services from GitHub Student Pack:"
echo ""
echo "1. ${GREEN}DigitalOcean${NC} - $200 credit for hosting"
echo "   → https://www.digitalocean.com/github-students"
echo ""
echo "2. ${GREEN}MongoDB Atlas${NC} - $50 credit for database"
echo "   → https://www.mongodb.com/students"
echo ""
echo "3. ${GREEN}Datadog${NC} - 2 years Pro monitoring"
echo "   → https://www.datadoghq.com/github-students"
echo ""
echo "4. ${GREEN}Sentry${NC} - Error tracking"
echo "   → https://sentry.io/for/github-students"
echo ""
echo "5. ${GREEN}1Password${NC} - Secure credential management"
echo "   → https://1password.com/github-students"
echo ""
echo "6. ${GREEN}Namecheap${NC} - Free .me domain"
echo "   → https://nc.me/"
echo ""
read -p "Press Enter after claiming the services..."

# ============================================================================
# Step 6: Service Configuration
# ============================================================================

print_header "Step 6: Service Configuration"

# Datadog
read -p "Enter your Datadog API key (or press Enter to skip): " DATADOG_API_KEY
if [ ! -z "$DATADOG_API_KEY" ]; then
    echo "DATADOG_API_KEY=$DATADOG_API_KEY" >> .env
    print_success "Datadog API key saved"
fi

# Sentry
read -p "Enter your Sentry DSN (or press Enter to skip): " SENTRY_DSN
if [ ! -z "$SENTRY_DSN" ]; then
    echo "SENTRY_DSN=$SENTRY_DSN" >> .env
    print_success "Sentry DSN saved"
fi

# MongoDB
read -p "Enter your MongoDB Atlas URI (or press Enter to skip): " MONGO_URI
if [ ! -z "$MONGO_URI" ]; then
    echo "MONGO_URI=$MONGO_URI" >> .env
    print_success "MongoDB URI saved"
fi

# ============================================================================
# Step 7: Mobile App Setup
# ============================================================================

print_header "Step 7: Mobile App Setup"

cd mobile-app

# Install dependencies
if [ ! -d "node_modules" ]; then
    print_info "Installing mobile app dependencies..."
    npm install > /dev/null 2>&1
    print_success "Mobile app dependencies installed"
else
    print_success "Mobile app dependencies already installed"
fi

# Create .env.local
if [ ! -f ".env.local" ]; then
    LOCAL_IP=$(ifconfig | grep "inet " | grep -v 127.0.0.1 | head -1 | awk '{print $2}')
    cat > .env.local << EOF
NEXT_PUBLIC_API_URL=http://${LOCAL_IP}:8080
NEXT_PUBLIC_WS_URL=ws://${LOCAL_IP}:8080
EOF
    print_success "Mobile app environment configured"
fi

cd ..

# ============================================================================
# Step 8: Testing Setup
# ============================================================================

print_header "Step 8: Testing Setup"

print_info "Running system tests..."
python test_system.py 2>/dev/null || print_warning "Some tests failed - check configuration"

print_info "Validating structure..."
python validate_structure.py 2>/dev/null || print_warning "Structure validation warnings"

# ============================================================================
# Step 9: Create Helper Scripts
# ============================================================================

print_header "Step 9: Creating Helper Scripts"

# Create start script
cat > start_dev.sh << 'EOF'
#!/bin/bash
# Start development environment

echo "Starting CryptoArb Development Environment..."

# Start databases
redis-server --daemonize yes
pg_ctl -D /usr/local/var/postgres start 2>/dev/null || true

# Start API server
python api_server.py &
API_PID=$!

# Start mobile app
cd mobile-app && npm run dev &
MOBILE_PID=$!

# Start main system
source venv/bin/activate
cryptoarb paper --dashboard

# Cleanup on exit
trap "kill $API_PID $MOBILE_PID; redis-cli shutdown; pg_ctl stop" EXIT
wait
EOF
chmod +x start_dev.sh
print_success "Created start_dev.sh"

# Create deploy script
cat > deploy_prod.sh << 'EOF'
#!/bin/bash
# Deploy to production

echo "Deploying to Production..."

# Run tests
pytest tests/

# Build Docker image
docker build -t cryptoarb:latest .

# Push to registry
docker push your-registry/cryptoarb:latest

# Deploy to server
ssh root@your-server "cd /app && docker-compose pull && docker-compose up -d"

echo "Deployment complete!"
EOF
chmod +x deploy_prod.sh
print_success "Created deploy_prod.sh"

# ============================================================================
# Completion
# ============================================================================

print_header "✨ Setup Complete!"

echo "Your CryptoArb system is ready!"
echo ""
echo "Next steps:"
echo "1. Edit ${YELLOW}.env${NC} file with your exchange API keys"
echo "2. Start development: ${GREEN}./start_dev.sh${NC}"
echo "3. Access mobile app: ${GREEN}http://localhost:3000${NC}"
echo "4. Access API docs: ${GREEN}http://localhost:8080/docs${NC}"
echo ""
echo "For production deployment:"
echo "• Follow the ${YELLOW}MASTER_SETUP_GUIDE.md${NC}"
echo "• Use ${GREEN}./deploy_prod.sh${NC} for deployment"
echo ""
echo "Important commands:"
echo "• Start paper trading: ${GREEN}cryptoarb paper${NC}"
echo "• Run backtest: ${GREEN}cryptoarb backtest${NC}"
echo "• Analyze markets: ${GREEN}cryptoarb analyze${NC}"
echo "• Start mobile app: ${GREEN}./start_mobile.sh${NC}"
echo ""
print_success "Happy trading! 🚀"
