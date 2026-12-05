set -e
python -m pytest tests/test_feasibility.py
python main.py
python -m http.server $PORT