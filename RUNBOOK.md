# İşəsalma təlimatı (Windows, Git Bash)

```bash
python -m venv .venv && source .venv/Scripts/activate
pip install -r requirements.txt
export PYTHONUTF8=1
python gen_w1.py 2026201233
mkdir -p data && mv sales_2026201233.csv data/
python src/diagnose.py 2026201233
python src/step3_stream.py 2026201233
python src/step4_formats.py 2026201233
python src/step5_three_methods.py 2026201233
```
