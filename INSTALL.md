# Installation Instructions

## Prerequisites

This tool requires Python 3.8+ and several dependencies. Follow the instructions for your system:

## Ubuntu/Debian

```bash
# Install Python virtual environment support
sudo apt-get update
sudo apt-get install python3-venv python3-pip

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the tool
python src/main.py --help
```

## Alternative: Using the wrapper script

After installing dependencies, you can use the `fin` wrapper script:

```bash
# Make executable (already done)
chmod +x fin

# Run commands
./fin --help
./fin scan
./fin categorize
./fin report
```

## Verifying Installation

To verify all dependencies are installed:

```bash
python3 -c "import click, pdfplumber, sqlalchemy, rapidfuzz, yaml, tabulate, colorama; print('All dependencies OK')"
```

## Dependencies

- **click**: CLI framework
- **pdfplumber**: PDF parsing
- **sqlalchemy**: Database ORM
- **rapidfuzz**: Fuzzy string matching
- **python-dateutil**: Date parsing
- **pyyaml**: YAML configuration
- **tabulate**: Table formatting
- **colorama**: Colored terminal output

## Troubleshooting

### "No module named pip"
Install pip first:
```bash
sudo apt-get install python3-pip
```

### "No module named venv"
Install venv package:
```bash
sudo apt-get install python3-venv
```

### Permission issues
If you can't use sudo, try installing in user space:
```bash
pip install --user -r requirements.txt
```
