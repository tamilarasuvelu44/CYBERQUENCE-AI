# Phase 2 quick commands (from the backend folder, venv active)
pip install -r requirements.txt
python -m ml.make_synthetic     # (optional) regenerate synthetic data
python -m ml.train              # creates models/text_clf.joblib
python -m ml.evaluate           # prints the comparison table, saves ml/results/text_eval.json
pytest                          # runs all tests
uvicorn app.main:app --reload
