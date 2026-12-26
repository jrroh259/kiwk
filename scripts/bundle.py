"""Check the data, rebuild the chart and pack the files to upload to GitHub.

Run from the repository folder:  python scripts/bundle.py
Writes  github_upload.zip  whose folders match the repository, so its
contents can be dragged onto GitHub's "Add file > Upload files" page.
"""
import pathlib, subprocess, sys, zipfile, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
for step in ("validate.py", "build.py"):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / step)])
    if r.returncode:
        sys.exit(f"{step} failed: fix the errors above before uploading")

FILES = ["README.md", "data/*.csv", "data/vocab.json", "reports/*.md",
         "docs/index.html", "docs/chart_offline.html", "docs/data/graph.json", "docs/images/*.png",
         "scripts/*.py", ".github/workflows/check.yml"]
out = ROOT / "github_upload.zip"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    n = 0
    for pat in FILES:
        for f in sorted(ROOT.glob(pat)):
            z.write(f, f.relative_to(ROOT).as_posix()); n += 1
print(f"{out.name}: {n} files, {datetime.date.today()}")
