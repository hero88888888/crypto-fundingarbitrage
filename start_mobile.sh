#!/bin/bash

# CryptoArb Mobile App Startup Script

echo "==============================================="
echo "CryptoArb Mobile App Launcher"
echo "==============================================="

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# Get local IP address
get_local_ip() {
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        ifconfig | grep "inet " | grep -v 127.0.0.1 | head -1 | awk '{print $2}'
    else
        # Linux
        hostname -I | awk '{print $1}'
    fi
}

LOCAL_IP=$(get_local_ip)

# Step 1: Check Python and install dependencies
echo ""
print_status "Checking Python dependencies..."

if ! python3 -c "import fastapi" 2>/dev/null; then
    print_warning "Installing FastAPI dependencies..."
    pip install fastapi uvicorn python-jose[cryptography] python-multipart
fi

# Step 2: Start API Server
echo ""
print_status "Starting API Server..."

# Kill existing API server if running
pkill -f "uvicorn api_server:app" 2>/dev/null

# Start API server in background
uvicorn api_server:app --host 0.0.0.0 --port 8080 --reload > api_server.log 2>&1 &
API_PID=$!

sleep 3

# Check if API server started
if curl -s http://localhost:8080/docs > /dev/null; then
    print_status "API Server running at: http://localhost:8080"
    print_status "API Docs available at: http://localhost:8080/docs"
else
    print_error "Failed to start API server. Check api_server.log for errors."
    exit 1
fi

# Step 3: Setup Mobile App
echo ""
print_status "Setting up Mobile App..."

cd mobile-app

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    print_warning "Installing Node.js dependencies..."
    npm install
fi

# Create .env.local with correct IP
cat > .env.local << EOF
NEXT_PUBLIC_API_URL=http://${LOCAL_IP}:8080
NEXT_PUBLIC_WS_URL=ws://${LOCAL_IP}:8080
EOF

print_status "Environment configured with IP: ${LOCAL_IP}"

# Step 4: Start Mobile App
echo ""
print_status "Starting Mobile App..."

# Kill existing Next.js server if running
pkill -f "next dev" 2>/dev/null

# Start Next.js in development mode
npm run dev &
NEXT_PID=$!

sleep 5

# Step 5: Display Access Information
echo ""
echo "==============================================="
echo "🚀 CryptoArb Mobile App is Ready!"
echo "==============================================="
echo ""
echo "📱 Access from your iPhone/Android:"
echo "   URL: http://${LOCAL_IP}:3000"
echo ""
echo "💻 Access from this computer:"
echo "   URL: http://localhost:3000"
echo ""
echo "📊 API Documentation:"
echo "   URL: http://localhost:8080/docs"
echo ""
echo "🔑 Login Credentials:"
echo "   Username: demo"
echo "   Password: demo123"
echo ""
echo "📲 To install as app on iPhone:"
echo "   1. Open in Safari"
echo "   2. Tap Share button"
echo "   3. Tap 'Add to Home Screen'"
echo ""
echo "==============================================="
echo ""
echo "Press Ctrl+C to stop all services"
echo ""

# Wait for user to stop
wait $API_PID $NEXT_PID
