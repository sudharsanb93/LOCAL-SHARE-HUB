from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "netlify-dist"

(OUTPUT / "static").mkdir(parents=True, exist_ok=True)
shutil.copy2(ROOT / "templates" / "index.html", OUTPUT / "index.html")
shutil.copytree(ROOT / "static", OUTPUT / "static", dirs_exist_ok=True)
