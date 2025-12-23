# 🚀 CryptoArb Master Setup Guide

A complete, step-by-step guide to set up your professional crypto funding arbitrage system with enterprise-grade infrastructure using GitHub Student Developer Pack benefits.

## 📋 Table of Contents

1. [Prerequisites & GitHub Student Pack](#prerequisites--github-student-pack)
2. [Local Development Setup](#local-development-setup)
3. [Cloud Infrastructure](#cloud-infrastructure)
4. [Monitoring & Observability](#monitoring--observability)
5. [Security & Secrets Management](#security--secrets-management)
6. [Production Deployment](#production-deployment)
7. [Mobile App Deployment](#mobile-app-deployment)
8. [Domain & SSL Setup](#domain--ssl-setup)
9. [Continuous Integration](#continuous-integration)
10. [Final Checklist](#final-checklist)

---

## 1. Prerequisites & GitHub Student Pack

### Get GitHub Student Developer Pack
1. Visit [education.github.com](https://education.github.com)
2. Apply with your .edu email
3. Once approved, claim these essential offers:

### Essential Services to Claim

| Service | What You Get | Why You Need It |
|---------|--------------|-----------------|
| **GitHub Copilot** | Free AI coding assistant | Speed up development |
| **DigitalOcean** | $200 credit | Host your trading system |
| **MongoDB Atlas** | $50 credit + free tier | Store trading data |
| **Datadog** | 2 years Pro monitoring | Track system performance |
| **Sentry** | Error tracking | Catch bugs in production |
| **1Password** | Free password manager | Secure API key storage |
| **Namecheap** | Free .me domain | Professional domain |
| **Microsoft Azure** | $100 credit | Alternative cloud hosting |

### Local Prerequisites
```bash
# Check versions
python --version  # Need 3.8+
node --version    # Need 18+
git --version     # Need 2.0+

# Install if missing
# macOS
brew install python@3.11 node postgresql redis

# Ubuntu/Linux
sudo apt update
sudo apt install python3.11 python3-pip nodejs npm postgresql redis-server
```

---

## 2. Local Development Setup

### Step 2.1: Clone and Setup Python Environment

```bash
# Clone your repository
git clone https://github.com/yourusername/crypto-fundingarb.git
cd crypto-fundingarb

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install Python package
pip install -e .
pip install -r requirements.txt
```

### Step 2.2: Setup Databases

```bash
# PostgreSQL
createdb crypto_funding
psql crypto_funding -c "CREATE EXTENSION IF NOT EXISTS timescaledb;"  # For time-series data

# Redis
redis-server --daemonize yes
```

### Step 2.3: Configure Environment

```bash
# Copy example environment
cp .env.example .env

# Edit with your API keys
nano .env
```

Required API Keys:
```env
# Exchange APIs (get from exchange websites)
BINANCE_API_KEY=your_key
BINANCE_API_SECRET=your_secret
BYBIT_API_KEY=your_key
BYBIT_API_SECRET=your_secret

# Database
DATABASE_URL=postgresql://localhost/crypto_funding
REDIS_URL=redis://localhost:6379

# Set to development initially
ENVIRONMENT=development
LOG_LEVEL=INFO
```

### Step 2.4: Test Local Setup

```bash
# Run tests
python test_system.py

# Start in paper mode
cryptoarb paper --dashboard

# Check API server
python api_server.py
# Visit http://localhost:8080/docs
```

---

## 3. Cloud Infrastructure

### Option A: DigitalOcean (Recommended)

```bash
# 1. Claim your $200 credit from GitHub Student Pack

# 2. Install doctl CLI
brew install doctl  # macOS
# or
snap install doctl  # Linux

# 3. Authenticate
doctl auth init

# 4. Create Droplet (Virtual Machine)
doctl compute droplet create cryptoarb \
  --image ubuntu-22-04-x64 \
  --size s-2vcpu-4gb \
  --region nyc1 \
  --ssh-keys $(doctl compute ssh-key list --format ID --no-header)

# 5. Create Managed Database
doctl databases create cryptodb \
  --engine pg \
  --region nyc1 \
  --size db-s-1vcpu-1gb \
  --version 14

# 6. Create Redis
doctl databases create crypto-redis \
  --engine redis \
  --region nyc1 \
  --size db-s-1vcpu-1gb
```

### Option B: Microsoft Azure

```bash
# 1. Claim your $100 credit from GitHub Student Pack

# 2. Install Azure CLI
brew install azure-cli  # macOS

# 3. Login
az login

# 4. Create Resource Group
az group create --name cryptoarb-rg --location eastus

# 5. Create App Service
az appservice plan create \
  --name cryptoarb-plan \
  --resource-group cryptoarb-rg \
  --sku B1 \
  --is-linux

# 6. Create PostgreSQL
az postgres server create \
  --resource-group cryptoarb-rg \
  --name cryptoarb-db \
  --admin-user dbadmin \
  --admin-password SecurePass123! \
  --sku-name B_Gen5_1
```

### MongoDB Atlas Setup

```bash
# 1. Claim $50 credit from GitHub Student Pack
# 2. Create cluster at cloud.mongodb.com
# 3. Get connection string

# Add to .env
MONGO_URI=mongodb+srv://username:password@cluster.mongodb.net/cryptoarb
```

---

## 4. Monitoring & Observability

### Datadog Setup (2 Years Free)

```bash
# 1. Claim Datadog from GitHub Student Pack

# 2. Install Datadog Agent
DD_AGENT_MAJOR_VERSION=7 DD_API_KEY=your_api_key DD_SITE="datadoghq.com" bash -c "$(curl -L https://s3.amazonaws.com/dd-agent/scripts/install_script.sh)"

# 3. Add to your Python code
pip install datadog

# 4. Create monitoring.py addon
```

Create `cryptoarb/monitoring/datadog_integration.py`:
```python
from datadog import initialize, statsd
import os

options = {
    'api_key': os.getenv('DATADOG_API_KEY'),
    'app_key': os.getenv('DATADOG_APP_KEY')
}
initialize(**options)

class DatadogMonitor:
    @staticmethod
    def track_trade(symbol, profit, execution_time):
        statsd.increment('trades.executed')
        statsd.histogram('trades.profit', profit, tags=[f"symbol:{symbol}"])
        statsd.histogram('trades.execution_time', execution_time)
    
    @staticmethod
    def track_opportunity(spread, confidence):
        statsd.gauge('opportunities.spread', spread)
        statsd.gauge('opportunities.confidence', confidence)
```

### Sentry Error Tracking

```bash
# 1. Claim Sentry from GitHub Student Pack

# 2. Install SDK
pip install sentry-sdk

# 3. Add to main.py
```

```python
import sentry_sdk
sentry_sdk.init(
    dsn="your_sentry_dsn",
    traces_sample_rate=0.1,
    environment=os.getenv("ENVIRONMENT", "development")
)
```

---

## 5. Security & Secrets Management

### 1Password Setup (Free for Students)

```bash
# 1. Claim 1Password from GitHub Student Pack
# 2. Install CLI
brew install --cask 1password-cli

# 3. Store secrets
op item create --category=login \
  --title="Binance API" \
  --vault="CryptoArb" \
  username="api_key" \
  password="api_secret"

# 4. Create secure .env loader
```

Create `load_secrets.py`:
```python
import subprocess
import json
import os

def load_1password_secrets():
    """Load secrets from 1Password"""
    secrets = {
        'BINANCE_API_KEY': 'op://CryptoArb/Binance/username',
        'BINANCE_API_SECRET': 'op://CryptoArb/Binance/password',
    }
    
    for env_var, op_ref in secrets.items():
        value = subprocess.run(
            ['op', 'read', op_ref],
            capture_output=True,
            text=True
        ).stdout.strip()
        os.environ[env_var] = value
```

### GitHub Secrets for CI/CD

```bash
# Add secrets to GitHub repository
gh secret set BINANCE_API_KEY
gh secret set DATADOG_API_KEY
gh secret set SENTRY_DSN
gh secret set DIGITALOCEAN_TOKEN
```

---

## 6. Production Deployment

### Docker Deployment

Create `docker-compose.prod.yml`:
```yaml
version: '3.8'

services:
  app:
    build: .
    environment:
      - ENVIRONMENT=production
      - DATABASE_URL=${DATABASE_URL}
      - REDIS_URL=${REDIS_URL}
    ports:
      - "8080:8080"
    deploy:
      replicas: 2
      resources:
        limits:
          cpus: '2'
          memory: 4G
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl

  datadog:
    image: gcr.io/datadoghq/agent:7
    environment:
      - DD_API_KEY=${DATADOG_API_KEY}
      - DD_LOGS_ENABLED=true
      - DD_APM_ENABLED=true
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - /proc/:/host/proc/:ro
      - /sys/fs/cgroup/:/host/sys/fs/cgroup:ro
```

### Deploy to DigitalOcean

```bash
# 1. SSH to your droplet
ssh root@your_droplet_ip

# 2. Clone repository
git clone https://github.com/yourusername/crypto-fundingarb.git
cd crypto-fundingarb

# 3. Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# 4. Start services
docker-compose -f docker-compose.prod.yml up -d

# 5. Setup systemd service
sudo tee /etc/systemd/system/cryptoarb.service > /dev/null <<EOF
[Unit]
Description=CryptoArb Trading System
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/root/crypto-fundingarb
ExecStart=/usr/bin/docker-compose -f docker-compose.prod.yml up
ExecStop=/usr/bin/docker-compose -f docker-compose.prod.yml down
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable cryptoarb
sudo systemctl start cryptoarb
```

---

## 7. Mobile App Deployment

### Deploy to Vercel (Free)

```bash
cd mobile-app

# Install Vercel CLI
npm i -g vercel

# Deploy
vercel --prod

# Set environment variables
vercel env add NEXT_PUBLIC_API_URL production
# Enter: https://api.yourcryptodomain.com
```

### Configure Mobile API

Update `api_server.py` for production:
```python
# Add rate limiting
from slowapi import Limiter
limiter = Limiter(key_func=lambda: request.client.host)
app.state.limiter = limiter

@app.post("/api/auth/login")
@limiter.limit("5/minute")
async def login(request: LoginRequest):
    # ... existing code
```

---

## 8. Domain & SSL Setup

### Namecheap Domain (Free .me domain)

```bash
# 1. Claim from GitHub Student Pack
# 2. Register domain: yourcrypto.me

# 3. Configure DNS
A Record: @ -> Your_Server_IP
A Record: api -> Your_Server_IP
CNAME: www -> @
CNAME: app -> your-app.vercel.app
```

### SSL with Let's Encrypt

```bash
# On your server
sudo apt install certbot python3-certbot-nginx

# Get certificates
sudo certbot --nginx -d yourcrypto.me -d api.yourcrypto.me -d www.yourcrypto.me

# Auto-renewal
sudo systemctl enable certbot.timer
```

---

## 9. Continuous Integration

Create `.github/workflows/deploy.yml`:
```yaml
name: Deploy to Production

on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -e .
          pip install pytest pytest-cov
      
      - name: Run tests
        run: pytest tests/ --cov=cryptoarb
      
      - name: Upload to Codecov
        uses: codecov/codecov-action@v3

  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Deploy to DigitalOcean
        uses: appleboy/ssh-action@master
        with:
          host: ${{ secrets.DROPLET_IP }}
          username: root
          key: ${{ secrets.SSH_KEY }}
          script: |
            cd /root/crypto-fundingarb
            git pull
            docker-compose -f docker-compose.prod.yml up -d --build
      
      - name: Notify Datadog
        run: |
          curl -X POST "https://api.datadoghq.com/api/v1/events" \
            -H "DD-API-KEY: ${{ secrets.DATADOG_API_KEY }}" \
            -H "Content-Type: application/json" \
            -d '{"title": "Deployment", "text": "New version deployed"}'
```

---

## 10. Final Checklist

### Pre-Launch Checklist

#### Development Environment
- [ ] Python 3.8+ installed
- [ ] Node.js 18+ installed
- [ ] PostgreSQL and Redis running
- [ ] Virtual environment created
- [ ] All dependencies installed (`pip install -r requirements.txt`)
- [ ] Environment variables configured in `.env`

#### Exchange Setup
- [ ] Binance API keys obtained and tested
- [ ] Bybit API keys obtained and tested
- [ ] API keys have correct permissions (spot/futures trading)
- [ ] IP whitelist configured on exchanges

#### Local Testing
- [ ] `python test_system.py` passes
- [ ] Paper trading mode works (`cryptoarb paper`)
- [ ] API server runs (`python api_server.py`)
- [ ] Mobile app runs (`cd mobile-app && npm run dev`)

#### Cloud Infrastructure
- [ ] DigitalOcean account created with $200 credit
- [ ] Droplet/VM provisioned
- [ ] PostgreSQL database created
- [ ] Redis instance created
- [ ] MongoDB Atlas cluster created (optional)

#### Monitoring & Security
- [ ] Datadog agent installed and reporting
- [ ] Sentry error tracking configured
- [ ] 1Password storing all secrets
- [ ] GitHub secrets configured for CI/CD
- [ ] SSL certificates installed

#### Production Deployment
- [ ] Docker images built successfully
- [ ] Services running via docker-compose
- [ ] Systemd service enabled for auto-restart
- [ ] Nginx configured with SSL
- [ ] Health checks passing

#### Mobile App
- [ ] Mobile app deployed to Vercel
- [ ] Environment variables set in Vercel
- [ ] PWA manifest configured
- [ ] App installable on iPhone/Android

#### Domain & Networking
- [ ] Domain registered via Namecheap
- [ ] DNS records configured
- [ ] SSL certificates valid
- [ ] Firewall rules configured

#### Final Validation
- [ ] Can access web app at https://yourcrypto.me
- [ ] Can access API at https://api.yourcrypto.me
- [ ] Mobile app connects to production API
- [ ] Monitoring dashboards showing data
- [ ] Test trade executed successfully in paper mode

---

## 🚀 Launch Commands

### Start Everything Locally
```bash
# Terminal 1: Start databases
postgres -D /usr/local/var/postgres
redis-server

# Terminal 2: Start API server
source venv/bin/activate
python api_server.py

# Terminal 3: Start trading system
cryptoarb paper --dashboard

# Terminal 4: Start mobile app
cd mobile-app
npm run dev
```

### Deploy to Production
```bash
# On your local machine
git add .
git commit -m "Deploy to production"
git push origin main

# GitHub Actions will automatically:
# 1. Run tests
# 2. Deploy to DigitalOcean
# 3. Update monitoring
```

### Monitor Production
- **System Dashboard**: https://app.datadoghq.com/dashboard
- **Error Tracking**: https://sentry.io/organizations/your-org
- **API Health**: https://api.yourcrypto.me/health
- **Mobile App**: https://app.yourcrypto.me

---

## 📞 Support & Troubleshooting

### Common Issues

**Database Connection Failed**
```bash
# Check PostgreSQL is running
pg_isready
# Check connection string
psql $DATABASE_URL
```

**Exchange API Errors**
```bash
# Test API keys
python -c "from cryptoarb import test_exchange_connection; test_exchange_connection()"
```

**Docker Issues**
```bash
# View logs
docker-compose logs -f app
# Restart services
docker-compose restart
```

**SSL Certificate Issues**
```bash
# Renew certificates
sudo certbot renew --dry-run
sudo certbot renew
```

### Get Help
- GitHub Issues: [github.com/yourusername/crypto-fundingarb/issues](https://github.com/yourusername/crypto-fundingarb/issues)
- Documentation: [/docs](./docs)
- Discord: [Join our community](https://discord.gg/cryptoarb)

---

## 🎓 Learning Resources

Take advantage of these free resources from GitHub Student Pack:

1. **DataCamp** (3 months free) - Learn advanced Python for finance
2. **Educative** (6 months free) - System design courses
3. **Frontend Masters** (6 months free) - Advanced React for mobile app
4. **MongoDB University** - Database optimization
5. **GitHub Copilot** - AI-powered coding assistance

---

## 📈 Next Steps

1. **Optimize Performance**
   - Add caching layers
   - Optimize database queries
   - Implement connection pooling

2. **Add Features**
   - Machine learning predictions
   - Multi-strategy support
   - Social trading features

3. **Scale Operations**
   - Add more exchanges
   - Increase position limits
   - Implement high-frequency strategies

4. **Monetize** (Optional)
   - Offer as SaaS with Stripe integration
   - Create educational content
   - Build a community

---

**Remember**: Start with paper trading, thoroughly test everything, and only deploy real capital when you're confident in the system's stability and profitability.

Good luck with your crypto arbitrage journey! 🚀
