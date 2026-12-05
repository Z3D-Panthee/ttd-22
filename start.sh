set -e
python -m pytest tests/test_feasibility.py -v
python main.py
python -m http.server $PORT