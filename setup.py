"""
Setup script for CryptoArb - Professional Crypto Funding Arbitrage System
"""
from setuptools import setup, find_packages
from pathlib import Path

# Read the README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README_PACKAGE.md").read_text(encoding='utf-8')

# Read version
exec(open('cryptoarb/__version__.py').read())

setup(
    name="cryptoarb",
    version=__version__,
    author="CryptoArb Team",
    author_email="contact@cryptoarb.io",
    description="Professional cryptocurrency funding rate arbitrage system with backtesting and live trading",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/cryptoarb",
    packages=find_packages(exclude=["tests", "tests.*", "examples", "examples.*", "docs", "docs.*"]),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "Intended Audience :: Developers",
        "Topic :: Office/Business :: Financial :: Investment",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.8",
    install_requires=[
        "numpy>=1.20.0",
        "pandas>=1.3.0",
        "scipy>=1.7.0",
        "ccxt>=4.0.0",
        "websocket-client>=1.0.0",
        "aiohttp>=3.8.0",
        "redis>=4.0.0",
        "sqlalchemy>=1.4.0",
        "psycopg2-binary>=2.9.0",
        "aioredis>=2.0.0",
        "loguru>=0.6.0",
        "rich>=10.0.0",
        "python-dotenv>=0.19.0",
        "pydantic>=1.9.0",
        "pyyaml>=6.0",
        "plotly>=5.0.0",
        "prometheus-client>=0.12.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.18.0",
            "pytest-cov>=3.0.0",
            "black>=22.0.0",
            "flake8>=4.0.0",
            "mypy>=0.900",
            "pre-commit>=2.15.0",
        ],
        "dashboard": [
            "streamlit>=1.10.0",
            "matplotlib>=3.5.0",
            "seaborn>=0.11.0",
        ],
        "backtest": [
            "vectorbt>=0.20.0",
            "backtrader>=1.9.0",
            "ta>=0.10.0",
            "pandas-ta>=0.3.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "cryptoarb=cryptoarb.cli:main",
            "cryptoarb-dashboard=cryptoarb.monitoring.dashboard:run_dashboard",
            "cryptoarb-backtest=cryptoarb.backtest:run_backtest_cli",
        ],
    },
    include_package_data=True,
    package_data={
        "cryptoarb": [
            "data/*.json",
            "config/*.yaml",
            "templates/*.html",
        ],
    },
    project_urls={
        "Bug Reports": "https://github.com/yourusername/cryptoarb/issues",
        "Source": "https://github.com/yourusername/cryptoarb",
        "Documentation": "https://cryptoarb.readthedocs.io",
    },
    keywords="cryptocurrency crypto trading arbitrage funding-rate backtesting quantitative-finance algorithmic-trading",
)
