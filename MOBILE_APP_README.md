# CryptoArb Mobile App - Setup & Documentation

## 📱 Overview

A professional mobile-responsive web app (PWA) for monitoring and controlling your crypto funding arbitrage system. Optimized for iPhone and Android devices with native app-like experience.

## 🚀 Features

### Core Features
- **Real-time Dashboard**: Live metrics, P&L tracking, position monitoring
- **Position Management**: View and manage active arbitrage positions
- **Opportunity Scanner**: Real-time arbitrage opportunity alerts
- **Performance Analytics**: Charts, metrics, historical data
- **Risk Controls**: Adjust limits, leverage, and safety parameters
- **Push Notifications**: Alerts for opportunities and risk events
- **WebSocket Updates**: Real-time data streaming
- **Offline Support**: PWA with offline capabilities
- **Touch-Optimized**: Native-feeling gestures and interactions

### Mobile-Specific Features
- **Install as App**: Add to home screen for app-like experience
- **Face ID/Touch ID**: Biometric authentication (when available)
- **Dark Mode**: OLED-optimized dark theme
- **iOS Safe Areas**: Proper handling of notches and home indicators
- **Swipe Gestures**: Navigate between views with swipes
- **Pull to Refresh**: Update data with pull gesture

## 🛠️ Tech Stack

### Frontend (Mobile App)
- **Next.js 14**: React framework with App Router
- **TypeScript**: Type-safe development
- **Tailwind CSS**: Responsive styling
- **Framer Motion**: Smooth animations
- **React Query**: Data fetching & caching
- **Zustand**: State management
- **Chart.js/Recharts**: Data visualization
- **Socket.io**: Real-time WebSocket
- **PWA**: Progressive Web App features

### Backend (API Server)
- **FastAPI**: High-performance Python API
- **WebSocket**: Real-time data streaming
- **JWT**: Secure authentication
- **CORS**: Cross-origin support

## 📦 Installation

### Prerequisites
- Node.js 18+ and npm/yarn
- Python 3.8+
- Running CryptoArb backend

### Step 1: Install Backend Dependencies

```bash
cd /Users/jae/crypto-fundingarb

# Install Python packages
pip install fastapi uvicorn python-jose[cryptography] python-multipart

# Or add to requirements.txt
echo "fastapi>=0.100.0" >> requirements.txt
echo "uvicorn>=0.23.0" >> requirements.txt
echo "python-jose[cryptography]>=3.3.0" >> requirements.txt
echo "python-multipart>=0.0.6" >> requirements.txt
pip install -r requirements.txt
```

### Step 2: Start API Server

```bash
# From crypto-fundingarb directory
python api_server.py

# Or with custom host/port
uvicorn api_server:app --host 0.0.0.0 --port 8080 --reload

# API will be available at http://localhost:8080
# API docs at http://localhost:8080/docs
```

### Step 3: Install Mobile App

```bash
cd mobile-app

# Install dependencies
npm install

# Or with yarn
yarn install
```

### Step 4: Configure Environment

Create `mobile-app/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8080
NEXT_PUBLIC_WS_URL=ws://localhost:8080
```

For production/network access:
```env
NEXT_PUBLIC_API_URL=http://YOUR_IP:8080
NEXT_PUBLIC_WS_URL=ws://YOUR_IP:8080
```

### Step 5: Run Development Server

```bash
# From mobile-app directory
npm run dev

# Or with yarn
yarn dev

# App will be available at http://localhost:3000
```

## 📱 Mobile Access

### Access on iPhone/Android

1. **Same Network**: Ensure phone and computer are on same WiFi

2. **Find Computer IP**:
   ```bash
   # macOS
   ifconfig | grep "inet " | grep -v 127.0.0.1
   
   # Windows
   ipconfig
   ```

3. **Update API Server** to listen on all interfaces:
   ```bash
   uvicorn api_server:app --host 0.0.0.0 --port 8080
   ```

4. **Access from Phone**:
   - Open Safari/Chrome on phone
   - Navigate to: `http://YOUR_COMPUTER_IP:3000`
   - Example: `http://192.168.1.100:3000`

### Install as App (PWA)

#### iPhone (Safari)
1. Open app in Safari
2. Tap Share button (bottom center)
3. Scroll down, tap "Add to Home Screen"
4. Name it "CryptoArb"
5. Tap "Add"

#### Android (Chrome)
1. Open app in Chrome
2. Tap menu (three dots)
3. Tap "Add to Home screen"
4. Confirm installation

## 🔐 Authentication

Default demo credentials:
- **Username**: demo
- **Password**: demo123

For production, update authentication in `api_server.py`:
```python
# Line 165 in api_server.py
if request.username == "YOUR_USERNAME" and request.password == "YOUR_PASSWORD":
```

## 🎨 Customization

### Theme Colors

Edit `mobile-app/src/app/globals.css`:
```css
.dark {
  --primary: 217.2 91.2% 59.8%;  /* Change primary color */
  --background: 222.2 84% 4.9%;   /* Change background */
}
```

### App Icon

Replace these files in `mobile-app/public/`:
- `icon-192.png` (192x192px)
- `icon-512.png` (512x512px)
- `icon-1024.png` (1024x1024px)
- `apple-touch-icon.png` (180x180px)

### App Name

Edit `mobile-app/public/manifest.json`:
```json
{
  "name": "Your App Name",
  "short_name": "YourApp"
}
```

## 🚀 Production Deployment

### Option 1: Vercel (Recommended for Next.js)

```bash
cd mobile-app

# Install Vercel CLI
npm i -g vercel

# Deploy
vercel

# Follow prompts, get URL like:
# https://cryptoarb-mobile.vercel.app
```

### Option 2: Docker

```dockerfile
# mobile-app/Dockerfile
FROM node:18-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:18-alpine AS runner
WORKDIR /app
ENV NODE_ENV production
COPY --from=builder /app/public ./public
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static

EXPOSE 3000
CMD ["node", "server.js"]
```

Build and run:
```bash
docker build -t cryptoarb-mobile .
docker run -p 3000:3000 cryptoarb-mobile
```

### Option 3: Static Export

```bash
# Add to next.config.js
module.exports = {
  output: 'export'
}

# Build static files
npm run build

# Files in 'out' directory can be hosted anywhere
# Upload to S3, Netlify, GitHub Pages, etc.
```

## 📊 API Endpoints

### Authentication
- `POST /api/auth/login` - Login and get JWT token

### Data Endpoints
- `GET /api/metrics` - Current trading metrics
- `GET /api/positions` - Active positions
- `GET /api/opportunities` - Arbitrage opportunities
- `GET /api/alerts` - Recent alerts
- `GET /api/performance/history` - Historical performance

### Control Endpoints
- `POST /api/trade/signal` - Execute trade signal
- `GET /api/settings` - Get current settings
- `POST /api/settings` - Update settings

### WebSocket
- `WS /ws` - Real-time data streaming

## 🔧 Troubleshooting

### Cannot Connect from Phone

1. **Check Firewall**:
   ```bash
   # macOS - allow incoming connections
   sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add /usr/bin/python3
   ```

2. **Verify IP Address**:
   ```bash
   # Ensure using correct IP
   ping YOUR_COMPUTER_IP
   ```

3. **Check API Server**:
   ```bash
   # Must use 0.0.0.0, not localhost
   uvicorn api_server:app --host 0.0.0.0 --port 8080
   ```

### PWA Not Installing

1. **HTTPS Required** (for production):
   - Use Vercel/Netlify for automatic HTTPS
   - Or use ngrok for testing: `ngrok http 3000`

2. **Check Manifest**:
   - Open Chrome DevTools
   - Application tab → Manifest
   - Check for errors

### WebSocket Connection Failed

1. **Update WebSocket URL**:
   ```env
   NEXT_PUBLIC_WS_URL=ws://YOUR_IP:8080
   ```

2. **Check CORS**:
   ```python
   # api_server.py - line 129
   allow_origins=["*"]  # Or specify your domain
   ```

## 📱 Screenshots

### Dashboard View
- Real-time metrics
- Equity curve chart
- Quick stats cards
- Risk indicators

### Positions View
- Active arbitrage positions
- P&L tracking
- One-tap close positions
- Position details

### Opportunities View
- Live opportunity scanner
- Sortable by spread/confidence
- Quick execute buttons
- Detailed analysis

### Settings View
- Risk parameters
- Exchange configuration
- Notification preferences
- Theme selection

## 🔒 Security Notes

1. **Production Checklist**:
   - [ ] Change default credentials
   - [ ] Use HTTPS in production
   - [ ] Implement rate limiting
   - [ ] Add request validation
   - [ ] Use environment secrets
   - [ ] Enable CORS restrictions
   - [ ] Add audit logging

2. **API Key Security**:
   - Never expose exchange API keys to frontend
   - All trades execute through backend
   - Mobile app uses JWT authentication

3. **Network Security**:
   - Use VPN for remote access
   - Implement IP whitelisting
   - Enable 2FA for production

## 🎯 Next Steps

1. **Add Components** (already in progress):
   - Complete remaining view components
   - Add chart visualizations
   - Implement swipe gestures

2. **Enhance Features**:
   - Push notifications
   - Biometric authentication
   - Offline data caching
   - Advanced charts

3. **Deploy to Production**:
   - Set up domain
   - Configure HTTPS
   - Deploy to cloud
   - Set up monitoring

## 📞 Support

- Review main documentation: [README.md](../README.md)
- API Documentation: http://localhost:8080/docs
- Report issues: GitHub Issues

## License

MIT - See LICENSE file
