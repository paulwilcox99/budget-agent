#!/bin/bash
# Verification script for Personal Finance Tool

echo "=================================="
echo "Personal Finance Tool - Verification"
echo "=================================="
echo ""

# Check Python version
echo "Checking Python version..."
python3 --version || { echo "ERROR: Python 3 not found"; exit 1; }
echo "✓ Python 3 found"
echo ""

# Check project structure
echo "Checking project structure..."
required_files=(
    "src/main.py"
    "src/scanner.py"
    "src/categorizer.py"
    "src/reporter.py"
    "src/utils.py"
    "src/database/models.py"
    "src/database/db_manager.py"
    "src/parsers/__init__.py"
    "src/parsers/base_parser.py"
    "src/parsers/wells_credit.py"
    "src/parsers/wells_checking.py"
    "src/parsers/bofa_credit.py"
    "config/categories.yaml"
    "requirements.txt"
)

all_found=true
for file in "${required_files[@]}"; do
    if [ -f "$file" ]; then
        echo "  ✓ $file"
    else
        echo "  ✗ $file NOT FOUND"
        all_found=false
    fi
done

if [ "$all_found" = false ]; then
    echo "ERROR: Some required files are missing"
    exit 1
fi
echo "✓ All required files present"
echo ""

# Check Python syntax
echo "Checking Python syntax..."
for file in src/*.py src/database/*.py src/parsers/*.py; do
    if [ -f "$file" ]; then
        python3 -m py_compile "$file" 2>/dev/null
        if [ $? -eq 0 ]; then
            echo "  ✓ $file"
        else
            echo "  ✗ $file has syntax errors"
            all_found=false
        fi
    fi
done

if [ "$all_found" = false ]; then
    echo "ERROR: Some files have syntax errors"
    exit 1
fi
echo "✓ All Python files have valid syntax"
echo ""

# Check for PDF statements
echo "Checking for PDF statements..."
pdf_count=$(ls -1 statements/*.pdf 2>/dev/null | wc -l)
echo "Found $pdf_count PDF file(s) in statements/ directory"
echo ""

# Check dependencies
echo "Checking Python dependencies..."
missing_deps=()
deps=("click" "pdfplumber" "sqlalchemy" "rapidfuzz" "dateutil" "yaml" "tabulate" "colorama")

for dep in "${deps[@]}"; do
    python3 -c "import $dep" 2>/dev/null
    if [ $? -eq 0 ]; then
        echo "  ✓ $dep"
    else
        echo "  ✗ $dep (not installed)"
        missing_deps+=("$dep")
    fi
done

if [ ${#missing_deps[@]} -gt 0 ]; then
    echo ""
    echo "⚠ WARNING: Some dependencies are missing"
    echo "Install them with: pip install -r requirements.txt"
    echo ""
    echo "See INSTALL.md for detailed instructions"
    exit 2
else
    echo "✓ All dependencies installed"
fi

echo ""
echo "=================================="
echo "✓ Verification complete!"
echo "=================================="
echo ""
echo "Next steps:"
echo "  1. Place PDF statements in statements/ directory"
echo "  2. Run: python3 src/main.py scan"
echo "  3. Run: python3 src/main.py categorize"
echo "  4. Run: python3 src/main.py report"
echo ""
echo "See QUICKSTART.md for detailed usage instructions"
