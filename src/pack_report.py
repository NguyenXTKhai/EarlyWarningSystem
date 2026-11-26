"""Đóng gói báo cáo LaTeX thành thư mục/zip tự chứa để tải lên Overleaf.

Chạy:  python src/pack_report.py
Đầu ra: dist/report_overleaf/  và  dist/report_overleaf.zip
  main.tex, references.bib, sections/, imgs/, figures/ (chỉ các hình được dùng)
Trên Overleaf: New Project > Upload Project > chọn file zip; Menu > Compiler: pdfLaTeX; main document: main.tex.
"""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC, FIG = ROOT / "report", ROOT / "outputs" / "figures"
OUT = ROOT / "dist" / "report_overleaf"

if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(SRC, OUT, ignore=shutil.ignore_patterns("_generated", "*.aux", "*.log", "*.pdf", "*.bbl", "*.bcf", "*.blg",
                                                          "*.out", "*.toc", "*.lof", "*.lot", "*.run.xml", "*.synctex.gz"))
used = set()
for f in [OUT / "main.tex", *(OUT / "sections").glob("*.tex")]:
    txt = f.read_text(encoding="utf-8")
    used |= set(re.findall(r"\\(?:includegraphics|msfig)(?:\[[^\]]*\])?\{([^}#]+)\}", txt))
(OUT / "figures").mkdir(exist_ok=True)
missing = []
for name in sorted(used):
    p = FIG / name
    if p.exists():
        shutil.copy2(p, OUT / "figures" / name)
    elif not (OUT / name).exists():
        missing.append(name)
zip_path = shutil.make_archive(str(OUT), "zip", OUT)
print(f"Đã đóng gói {len(used)} hình -> {OUT}")
print(f"Zip: {zip_path}")
if missing:
    print("Thiếu hình:", missing)
