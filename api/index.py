import sys
import os

# Ensure the root directory is on the path so main and other modules can be imported
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app
