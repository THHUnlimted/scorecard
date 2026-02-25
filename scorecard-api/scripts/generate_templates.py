#!/usr/bin/env python3
"""Generate canonical DOCX templates for dispute letter types.

Usage:
    python scripts/generate_templates.py

Creates one template per letter type in app/templates/disputes/.
"""

import sys
from pathlib import Path

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.templates.generate import generate_all_templates

if __name__ == "__main__":
    paths = generate_all_templates()
    print(f"Generated {len(paths)} templates:")
    for p in paths:
        print(f"  {p}")
