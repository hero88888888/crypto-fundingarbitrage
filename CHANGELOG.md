# Changelog

All notable changes to CryptoArb will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Enhanced risk parity allocation algorithm
- Machine learning signal generation (experimental)
- Support for additional exchanges

### Changed
- Improved WebSocket reconnection logic
- Optimized position sizing calculations

### Fixed
- Memory leak in streaming data handler
- Race condition in order execution

## [0.1.0] - 2024-01-15

### Added
- Initial release of CryptoArb package
- Core funding arbitrage strategy implementation
- Multi-exchange support (Binance, Bybit, OKX, dYdX)
- Real-time data streaming via WebSockets
- Comprehensive backtesting framework
- Risk management with VaR and position sizing
- Paper trading mode
- Live trading capabilities
- Streamlit monitoring dashboard
- Command-line interface
- Prometheus metrics integration
- Telegram alerting
- PostgreSQL data storage
- Redis caching layer

### Features
- **Strategy Engine**: Sophisticated arbitrage opportunity detection
- **Risk Management**: Kelly Criterion position sizing, drawdown controls
- **Backtesting**: Historical simulation with realistic costs
- **Monitoring**: Real-time dashboard and alerting system
- **CLI**: Comprehensive command-line interface
- **Documentation**: Complete user and API documentation

### Dependencies
- Python 3.8+ support
- CCXT v4.0+ for exchange connectivity
- Streamlit for dashboard
- SQLAlchemy for database ORM
- Prometheus for metrics

### Known Issues
- WebSocket connections may timeout on some networks
- Dashboard requires manual refresh for some charts
- Backtest data generation uses synthetic data for demo

## [0.0.1] - 2024-01-01

### Added
- Project initialization
- Basic project structure
- Core module implementations

[Unreleased]: https://github.com/yourusername/cryptoarb/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/yourusername/cryptoarb/releases/tag/v0.1.0
[0.0.1]: https://github.com/yourusername/cryptoarb/releases/tag/v0.0.1
