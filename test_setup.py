"""Simple test script to verify setup."""
import sys
from pathlib import Path

print("="*60)
print("Compliance Document Parser - Setup Test")
print("="*60)

# Test 1: Check Python version
print(f"\n1. Python Version: {sys.version}")
required_version = (3, 8)
current_version = sys.version_info[:2]
if current_version >= required_version:
    print("   ✓ Python version OK")
else:
    print(f"   ✗ Python {required_version[0]}.{required_version[1]}+ required")

# Test 2: Check dependencies
print("\n2. Checking dependencies...")
dependencies = [
    "fastapi",
    "uvicorn",
    "fitz",  # PyMuPDF
    "pdfplumber",
    "langchain",
    "langchain_openai",
    "faiss",
    "openai",
    "tiktoken",
    "reportlab",
    "pydantic"
]

missing = []
for dep in dependencies:
    try:
        __import__(dep)
        print(f"   ✓ {dep}")
    except ImportError:
        print(f"   ✗ {dep} (missing)")
        missing.append(dep)

if missing:
    print(f"\n   Install missing packages: pip install -r requirements.txt")

# Test 3: Check .env file
print("\n3. Checking configuration...")
env_file = Path(".env")
if env_file.exists():
    print("   ✓ .env file found")
    with open(env_file, 'r') as f:
        content = f.read()
        if "OPENAI_API_KEY" in content and "your_openai_api_key_here" not in content:
            print("   ✓ OPENAI_API_KEY configured")
        else:
            print("   ✗ OPENAI_API_KEY not configured (update .env file)")
else:
    print("   ✗ .env file not found (copy .env.example to .env)")

# Test 4: Check directories
print("\n4. Checking directories...")
dirs = ["uploads", "data/vectordb", "reports", "compliance_rules"]
for dir_path in dirs:
    if Path(dir_path).exists():
        print(f"   ✓ {dir_path}/")
    else:
        print(f"   - {dir_path}/ (will be created automatically)")

# Test 5: Check compliance rules
print("\n5. Checking compliance rules...")
rules_file = Path("compliance_rules/standards.json")
if rules_file.exists():
    print("   ✓ compliance_rules/standards.json found")
else:
    print("   ✗ compliance_rules/standards.json missing")

print("\n" + "="*60)
if not missing and env_file.exists():
    print("Setup looks good! You can now:")
    print("  1. Start the API server: python main.py")
    print("  2. Or use CLI: python cli.py --help")
else:
    print("Please fix the issues above before running the application.")
print("="*60)
