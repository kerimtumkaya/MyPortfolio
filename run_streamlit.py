"""Tahmin sayfasını açar: python run_streamlit.py"""
import subprocess
import sys
from pathlib import Path

PAGE = Path(__file__).with_name("pycaret_streamlit.py")

if __name__ == "__main__":
    sys.exit(subprocess.run([sys.executable, "-m", "streamlit", "run", str(PAGE)], check=False).returncode)
