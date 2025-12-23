#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Validate project structure without external dependencies
"""
import os
import sys

def validate_structure():
    """Check if all required files are present"""
    print("🔍 Validating Crypto Funding Arbitrage Project Structure\n")
    
    required_files = [
        "main.py",
        "config.py",
        "strategy.py",
        "risk_management.py",
        "data_collection.py",
        "backtest.py",
        "monitoring.py",
        "requirements.txt",
        "README.md",
        ".env.example",
        "setup.sh",
        "test_system.py",
        "exchanges/__init__.py",
        "exchanges/base.py"
    ]
    
    all_present = True
    
    print("Checking required files:")
    for file in required_files:
        if os.path.exists(file):
            print(f"  ✅ {file}")
        else:
            print(f"  ❌ {file} - MISSING")
            all_present = False
            
    print("\n" + "="*50)
    
    if all_present:
        print("✅ All required files are present!")
        print("\n📋 Next Steps:")
        print("1. Run setup script: ./setup.sh")
        print("2. Configure API keys in .env file")
        print("3. Install dependencies: pip install -r requirements.txt")
        print("4. Run tests: python test_system.py")
        print("5. Start backtesting: python main.py --mode backtest")
    else:
        print("❌ Some files are missing. Please check the project structure.")
        
    print("="*50)
    
    # Show file statistics
    print("\n📊 Project Statistics:")
    
    python_files = []
    for root, dirs, files in os.walk("."):
        for file in files:
            if file.endswith(".py"):
                filepath = os.path.join(root, file)
                python_files.append(filepath)
                
    total_lines = 0
    for filepath in python_files:
        try:
            with open(filepath, 'r') as f:
                lines = len(f.readlines())
                total_lines += lines
        except:
            pass
            
    print(f"  Python files: {len(python_files)}")
    print(f"  Total lines of code: {total_lines:,}")
    print(f"  Average lines per file: {total_lines // len(python_files) if python_files else 0}")
    
    return all_present


if __name__ == "__main__":
    validate_structure()
