import sys
from pathlib import Path

# Ensure the project root (which contains the `monitor` package) is importable
# even if pytest is invoked from a different working directory.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
