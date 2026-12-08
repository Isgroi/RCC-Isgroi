import sys
from pathlib import Path

# Permite "from app ..." rodando o pytest de dentro da pasta backend.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
