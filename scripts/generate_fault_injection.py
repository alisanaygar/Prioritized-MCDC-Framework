"""Document fault injection status for logic modules.

This script works with the hardcoded mutant approach where:
- Each logicX.c file already contains a hardcoded mutant
- Mutants are embedded directly in source code (decision = decision_mutant)
- No runtime fault injection needed - mutants are always active

This script:
1. Reads fault_catalog.csv for documentation of all possible faults
2. Reports which modules have hardcoded mutants
3. Provides overview of fault distribution

Note: The actual fault injection is done at compile time by editing source files.
      This script is for documentation and verification purposes only.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List


SRC_DIR = Path("src")
FAULT_CATALOG_PATH = Path("fault_catalog.csv")


def read_fault_catalog() -> List[Dict[str, str]]:
    """Read fault catalog CSV."""
    faults = []
    if FAULT_CATALOG_PATH.exists():
        with FAULT_CATALOG_PATH.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                faults.append(row)
    return faults


def _extract_module_number(filename: str) -> str:
    """Just use string name for sorting."""
    return filename


def check_hardcoded_mutants() -> Dict[str, bool]:
    """Check which modules have hardcoded mutants ACTIVE."""
    import re
    mutant_status = {}
    
    # Sort alphabetically
    src_files = sorted(SRC_DIR.glob("*.c"))
    
    for src_file in src_files:
        module_name = src_file.name
        content = src_file.read_text(encoding="utf-8")
        
        has_mutant = False
        
        # Pattern 1: logic1-10 style - const bool decision = decision_mutant;
        if re.search(r'const\s+bool\s+decision\s*=\s*decision_mutant\s*;', content):
            has_mutant = True
        
        # Pattern 2: logic11-20 style - check if MUTANT comment exists and code matches
        # If there's a "MUTANT:" comment, the mutant code is being used
        if '/* MUTANT:' in content or '// MUTANT:' in content:
            has_mutant = True
        
        mutant_status[module_name] = has_mutant
    
    return mutant_status


def main() -> None:
    """Main entry point."""
    
    print("="*70)
    print("FAULT INJECTION STATUS REPORT")
    print("="*70)
    print()
    print("This project uses HARDCODED MUTANTS approach:")
    print("  - Mutants are embedded directly in source files")
    print("  - No runtime FAULT_ID environment variable needed")
    print("  - Tests detect faults by failing (expected vs actual mismatch)")
    print()
    
    # Check source files for mutants
    mutant_status = check_hardcoded_mutants()
    
    print("MODULE MUTANT STATUS:")
    print("-"*70)
    
    modules_with_mutants = 0
    # Sort by numeric module number
    for module, has_mutant in sorted(mutant_status.items(), key=lambda x: _extract_module_number(x[0])):
        status = "[OK] MUTANT ACTIVE" if has_mutant else "[FAIL] No mutant"
        print(f"  {module:15} : {status}")
        if has_mutant:
            modules_with_mutants += 1
    
    print()
    print(f"Total: {modules_with_mutants}/{len(mutant_status)} modules with active mutants")
    print()
    
    # Load and display fault catalog
    faults = read_fault_catalog()
    
    if faults:
        # Group faults by module
        module_faults: Dict[str, List[Dict[str, str]]] = {}
        for fault in faults:
            module = fault["module"]
            if module not in module_faults:
                module_faults[module] = []
            module_faults[module].append(fault)
        
        print("FAULT CATALOG SUMMARY:")
        print("-"*70)
        print(f"Total faults documented: {len(faults)}")
        print(f"Modules covered: {len(module_faults)}")
        print()
        
        print("FAULTS PER MODULE:")
        print("-"*70)
        for module in sorted(module_faults.keys()):
            faults_in_module = module_faults[module]
            print(f"  {module}: {len(faults_in_module)} documented faults")
            for fault in faults_in_module[:2]:  # Show first 2
                desc = fault.get('description', 'No description')[:50]
                print(f"    - ID {fault['fault_id']}: {desc}...")
            if len(faults_in_module) > 2:
                print(f"    ... and {len(faults_in_module) - 2} more")
    else:
        print("No fault catalog found at:", FAULT_CATALOG_PATH)
    
    print()
    print("="*70)
    print("HOW FAULT DETECTION WORKS:")
    print("="*70)
    print()
    print("1. Source files contain hardcoded mutants:")
    print("   - Look for 'MUTANT ACTIVE' comments in source files")
    print("   - E.g., adcs_safe_mode.c, fdir_fault_isolate.c")
    print()
    print("2. Test files expect ORIGINAL logic behavior")
    print()
    print("3. When tests run:")
    print("   - Mutant produces wrong output")
    print("   - Test assertion fails")
    print("   - Return code = 1 (fault detected)")
    print()
    print("4. run_fault_injection.py measures:")
    print("   - Which test first detects each module's fault")
    print("   - TTFFD for baseline vs prioritized orders")
    print()


if __name__ == "__main__":
    main()
