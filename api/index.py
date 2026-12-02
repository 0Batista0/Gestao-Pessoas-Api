import os
import sys

# A função roda a partir de api/; coloca a raiz do projeto no caminho de importação.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.wsgi import app  # noqa: E402,F401
