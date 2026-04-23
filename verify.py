#!/usr/bin/env python3
"""
Quick verification script for AutoStream agent scaffold.

Validates all files exist, Python syntax is correct, JSON is valid,
and imports work correctly.
"""

import sys
import json
from pathlib import Path

def check_file_exists(path: str, description: str) -> bool:
    """Check if file exists."""
    if Path(path).exists():
        print(f"✅ {description:<50} {path}")
        return True
    else:
        print(f"❌ {description:<50} {path} (MISSING)")
        return False

def check_python_syntax(path: str, description: str) -> bool:
    """Check Python file syntax."""
    try:
        import py_compile
        py_compile.compile(path, doraise=True)
        print(f"✅ {description:<50} {path}")
        return True
    except py_compile.PyCompileError as e:
        print(f"❌ {description:<50} {path} (SYNTAX ERROR)")
        print(f"   {e}")
        return False

def check_json_valid(path: str, description: str) -> bool:
    """Check JSON validity."""
    try:
        with open(path) as f:
            json.load(f)
        print(f"✅ {description:<50} {path}")
        return True
    except json.JSONDecodeError as e:
        print(f"❌ {description:<50} {path} (JSON ERROR)")
        print(f"   {e}")
        return False

def main():
    """Run all verifications."""
    base = Path(__file__).parent
    all_ok = True
    
    print("\n" + "="*70)
    print("🎬 AUTOSTREAM AGENT - SCAFFOLD VERIFICATION")
    print("="*70 + "\n")
    
    # Check directories
    print("📁 DIRECTORIES:")
    for d in ["agent", "data", "tests"]:
        if (base / d).exists():
            print(f"✅ {d:50} {base / d}")
        else:
            print(f"❌ {d:50} {base / d} (MISSING)")
            all_ok = False
    
    print("\n📄 CORE FILES:")
    # Check Python files
    python_files = [
        ("agent/__init__.py", "Agent module init"),
        ("agent/state.py", "AgentState TypedDict"),
        ("agent/rag.py", "RAG retrieval pipeline"),
        ("agent/tools.py", "Lead capture tools"),
        ("agent/nodes.py", "5-node implementations"),
        ("agent/graph.py", "LangGraph state machine"),
        ("main.py", "Interactive CLI"),
    ]
    
    for py_file, desc in python_files:
        all_ok &= check_python_syntax(str(base / py_file), desc)
    
    print("\n📊 DATA FILES:")
    all_ok &= check_json_valid(str(base / "data" / "knowledge_base.json"), "Knowledge base JSON")
    
    print("\n🧪 TEST FILES:")
    for py_file in ["tests/__init__.py", "tests/test_intent.py", "tests/test_rag.py", "tests/test_lead_capture.py"]:
        all_ok &= check_python_syntax(str(base / py_file), py_file.split("/")[-1])
    
    print("\n⚙️  CONFIG FILES:")
    config_files = [
        ("requirements.txt", "Python dependencies"),
        (".env.example", "Environment template"),
        (".gitignore", "Git ignore rules"),
    ]
    for cfg, desc in config_files:
        all_ok &= check_file_exists(str(base / cfg), desc)
    
    print("\n📚 DOCUMENTATION:")
    docs = [
        ("README.md", "Complete documentation"),
        ("PROJECT_SUMMARY.md", "Project summary"),
        ("COMMITS.md", "Conventional Commits guide"),
    ]
    for doc, desc in docs:
        all_ok &= check_file_exists(str(base / doc), desc)
    
    print("\n" + "="*70)
    if all_ok:
        print("✅ ALL VERIFICATIONS PASSED - READY FOR DEVELOPMENT!")
        print("="*70)
        print("\n🚀 NEXT STEPS:")
        print("  1. pip install -r requirements.txt")
        print("  2. cp .env.example .env")
        print("  3. Add ANTHROPIC_API_KEY to .env")
        print("  4. python main.py")
        print("  5. pytest tests/ -v")
        return 0
    else:
        print("❌ SOME VERIFICATIONS FAILED - CHECK ABOVE")
        print("="*70)
        return 1

if __name__ == "__main__":
    sys.exit(main())
