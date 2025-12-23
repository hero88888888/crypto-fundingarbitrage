#!/bin/bash

# CryptoArb Package Publishing Script

echo "==============================================="
echo "CryptoArb Package Publishing Script"
echo "==============================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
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

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    print_warning "Virtual environment not activated. Activating..."
    source venv/bin/activate || {
        print_error "Failed to activate virtual environment"
        exit 1
    }
fi

# Step 1: Clean previous builds
print_status "Cleaning previous builds..."
rm -rf build/ dist/ *.egg-info/

# Step 2: Update version if needed
echo ""
read -p "Current version is 0.1.0. Do you want to update it? (y/n): " update_version
if [ "$update_version" = "y" ]; then
    read -p "Enter new version: " new_version
    sed -i.bak "s/__version__ = \".*\"/__version__ = \"$new_version\"/" cryptoarb/__version__.py
    print_status "Updated version to $new_version"
fi

# Step 3: Run tests
echo ""
print_status "Running tests..."
python -m pytest tests/ --quiet || {
    print_error "Tests failed! Fix issues before publishing."
    exit 1
}
print_status "All tests passed!"

# Step 4: Build package
echo ""
print_status "Building package..."
python -m build || {
    print_error "Build failed!"
    exit 1
}
print_status "Package built successfully!"

# Step 5: Check package
echo ""
print_status "Checking package with twine..."
python -m twine check dist/* || {
    print_error "Package check failed!"
    exit 1
}

# Step 6: Test installation locally
echo ""
print_status "Testing local installation..."
pip install dist/*.whl --force-reinstall || {
    print_error "Local installation failed!"
    exit 1
}

# Verify installation
python -c "import cryptoarb; print(f'CryptoArb {cryptoarb.__version__} installed successfully')"

# Step 7: Ask for confirmation before uploading
echo ""
echo "==============================================="
echo "Package is ready for upload to PyPI"
echo "==============================================="
echo ""
echo "Next steps:"
echo "1. Test on TestPyPI first:"
echo "   python -m twine upload --repository testpypi dist/*"
echo ""
echo "2. Install from TestPyPI to verify:"
echo "   pip install --index-url https://test.pypi.org/simple/ cryptoarb"
echo ""
echo "3. Upload to PyPI:"
echo "   python -m twine upload dist/*"
echo ""

read -p "Do you want to upload to TestPyPI now? (y/n): " upload_test
if [ "$upload_test" = "y" ]; then
    print_status "Uploading to TestPyPI..."
    python -m twine upload --repository testpypi dist/* || {
        print_error "Upload to TestPyPI failed!"
        exit 1
    }
    print_status "Successfully uploaded to TestPyPI!"
    echo ""
    echo "Test installation with:"
    echo "pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ cryptoarb"
fi

echo ""
print_status "Publishing script completed!"
