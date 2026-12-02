"""Tổng quan tài liệu: lấy siêu dữ liệu từ OpenAlex để sinh BibTeX và thống kê trích dẫn.

Chạy:  python src/literature.py      (cần Internet; truy vấn api.openalex.org, không gửi thông tin cá nhân)
Đầu ra:
    report/references.bib
    outputs/figures/24_citations_by_year.png
    outputs/tables/lit_citing_works.csv     (toàn bộ công trình trích dẫn bài báo tham chiếu)
    outputs/tables/lit_references.csv       (danh mục tài liệu bài báo tham chiếu trích dẫn)
Ngày truy vấn được ghi vào bảng để báo cáo nêu rõ thời điểm thống kê.
"""
import json, re, time, unicodedata, urllib.request
from collections import Counter
from datetime import date
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
TAB, FIG, REP = ROOT / "outputs" / "tables", ROOT / "outputs" / "figures", ROOT / "report"
UA = {"User-Agent": "lit-review-script"}
MAIN_DOI = "10.3390/data7110146"

# khóa BibTeX -> DOI (đã đối chiếu tiêu đề/tác giả/tóm tắt trước khi đưa vào tổng quan)
SELECTED = {
    "realinho2022": MAIN_DOI,
    # --- công trình được bài báo tham chiếu trích dẫn (backward)
    "martins2021": "10.1007/978-3-030-72657-7_16",
    "namoun2020":"10.3390/app11010237",
    "akcapinar2019": "10.1186/s41239-019-0172-z",
    "kehm2019": "10.1556/063.9.2019.1.18",
    "behr2021": "10.1111/ejed.12433",
    "abusaa2019": "10.1007/978-3-030-14118-9_23",
    "chawla2002": "10.1613/jair.953",
    "chen2016": "10.1145/2939672.2939785",
    # --- công trình trích dẫn bài báo tham chiếu (forward)
    "guanin2024": "10.3390/data9040060",
    "mduma2023": "10.3390/data8030049",
    "farooq2024": "10.1007/s11227-024-06087-9",
    "llauro2023": "10.1016/j.heliyon.2023.e17435",
    "skittou2023": "10.1109/access.2023.3348091",
    "cordova2025": "10.3390/info16040326",
    "quimiz2025": "10.3390/computation13080198",
    "liu2025": "10.1371/journal.pone.0317726",
    "noviandy2024": "10.60084/jeml.v2i1.191",
    "arthana2024": "10.18178/ijiet.2024.14.8.2133",
    "arslan2026": "10.3389/feduc.2025.1728070",
    # --- phương pháp
    "lundberg2017": "10.48550/arxiv.1705.07874",
    "wohlin2014": "10.1145/2601248.2601268",
    "malcolm1959": "10.1287/opre.7.5.646",   # PERT: t_e = (O+4M+P)/6, sigma = (P-O)/6
}


def get(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            err = e; time.sleep(2 + 2 * k)
    raise err


def tex(s):
    s = unicodedata.normalize("NFC", s or "")
    for a, b in [("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"), ("’", "'"), ("‘", "'"), ("–", "--"), ("—", "---"),
                 ("‐", "-"), ("ı", r"{\i}"), ("ş", r"\c{s}"), ("Ş", r"\c{S}"), ("ø", r"{\o}"),
                 ("ç", r"\c{c}"), ("ö", r"\"{o}"), ("ü", r"\"{u}"), ("ñ", r"\~{n}")]:
        s = s.replace(a, b)
    return s


# Sửa lỗi siêu dữ liệu OpenAlex đã phát hiện khi đối chiếu (tên tác giả, loại công bố)
OVERRIDES = {
    "guanin2024": {"author": "Jorge Humberto Guanin-Fajardo and Jorge Casillas and Javier Gua\\~{n}a-Moya"},
    "liu2025": {"author": "Helai Liu and Mao Mao and Xia Li and Jia Gao"},
    "lundberg2017": {"@": "inproceedings", "booktitle": "Advances in Neural Information Processing Systems 30 (NeurIPS 2017)",
                     "pages": "4765--4774", "author": "Scott M. Lundberg and Su-In Lee"},
}


def bib_entry(key, w):
    t = w.get("type")
    src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
    b = w.get("biblio") or {}
    authors = " and ".join(tex(a["author"]["display_name"]) for a in w.get("authorships", []))
    kind = {"article": "article", "review": "article", "conference-paper": "inproceedings",
            "book-chapter": "incollection", "preprint": "misc"}.get(t, "article")
    f = {"author": authors, "title": "{" + tex(w["display_name"]) + "}", "year": str(w["publication_year"])}
    if kind == "article": f["journal"] = tex(src)
    elif kind in ("inproceedings", "incollection"): f["booktitle"] = tex(src)
    else: f["howpublished"] = tex(src or "arXiv")
    if b.get("volume"): f["volume"] = b["volume"]
    if b.get("issue"): f["number"] = b["issue"]
    if b.get("first_page"):
        f["pages"] = b["first_page"] + (f"--{b['last_page']}" if b.get("last_page") and b["last_page"] != b["first_page"] else "")
    if w.get("doi"): f["doi"] = w["doi"].replace("https://doi.org/", "")
    ov = dict(OVERRIDES.get(key, {}))
    if "@" in ov:
        kind = ov.pop("@"); f.pop("howpublished", None)
    f.update(ov)
    body = ",\n".join(f"  {k} = {{{v}}}" if k != "title" else f"  {k} = {v}" for k, v in f.items())
    return f"@{kind}{{{key},\n{body}\n}}\n"


def slim(w):
    return dict(id=w["id"].split("/")[-1], doi=(w.get("doi") or "").replace("https://doi.org/", ""), title=w.get("display_name"),
                year=w.get("publication_year"), type=w.get("type"), cited_by=w.get("cited_by_count"),
                venue=((w.get("primary_location") or {}).get("source") or {}).get("display_name"),
                authors="; ".join(a["author"]["display_name"] for a in w.get("authorships", [])))


if __name__ == "__main__":
    today = date.today().isoformat()
    main = get(f"https://api.openalex.org/works/doi:{MAIN_DOI}")
    mid = main["id"].split("/")[-1]

    # backward: danh mục tham khảo của bài báo tham chiếu
    ids = [x.split("/")[-1] for x in main["referenced_works"]]
    refs = get("https://api.openalex.org/works?per-page=50&filter=openalex:" + "|".join(ids))["results"]
    pd.DataFrame([slim(r) for r in refs]).sort_values("cited_by", ascending=False).to_csv(
        TAB / "lit_references.csv", index=False, encoding="utf-8-sig")

    # forward: công trình trích dẫn
    citing = []
    for page in range(1, 10):
        q = get(f"https://api.openalex.org/works?filter=cites:{mid}&per-page=100&page={page}")
        citing += [slim(x) for x in q["results"]]
        if len(q["results"]) < 100: break
    cdf = pd.DataFrame(citing).sort_values("cited_by", ascending=False)
    cdf["queried"] = today
    cdf.to_csv(TAB / "lit_citing_works.csv", index=False, encoding="utf-8-sig")

    # BibTeX
    entries = []
    for key, doi in SELECTED.items():
        w = main if doi == MAIN_DOI else get(f"https://api.openalex.org/works/doi:{doi}")
        entries.append(bib_entry(key, w))
        time.sleep(0.3)
    hdr = f"% Sinh tự động bởi src/literature.py từ OpenAlex ngày {today}. Kiểm tra lại trước khi nộp.\n\n"
    (REP / "references.bib").write_text(hdr + "\n".join(entries), encoding="utf-8")

    # Hình: số công trình trích dẫn theo năm, tách theo loại
    plt.rcParams.update({"font.size": 10, "figure.facecolor": "#fcfcfb", "axes.facecolor": "#fcfcfb", "savefig.facecolor": "#fcfcfb"})
    grp = cdf.assign(kind=cdf.type.map(lambda t: "Bài báo tạp chí" if t in ("article", "review") else
                                       ("Bài hội thảo" if t == "conference-paper" else "Khác"))) \
             .groupby(["year", "kind"]).size().unstack(fill_value=0)
    grp = grp[[c for c in ["Bài báo tạp chí", "Bài hội thảo", "Khác"] if c in grp]]
    colors = {"Bài báo tạp chí": "#2a78d6", "Bài hội thảo": "#eb6834", "Khác": "#1baf7a"}
    fig, ax = plt.subplots(figsize=(8, 4.2))
    bottom = pd.Series(0, index=grp.index)
    for c in grp.columns:
        ax.bar(grp.index.astype(str), grp[c], bottom=bottom, color=colors[c], label=c, width=0.6, edgecolor="#fcfcfb", lw=2)
        bottom += grp[c]
    for x, v in zip(grp.index.astype(str), bottom):
        ax.text(x, v + 1.5, str(int(v)), ha="center", color="#0b0b0b", fontweight="bold")
    ax.set_ylabel("Số công trình"); ax.set_ylim(0, bottom.max() * 1.15)
    ax.set_title(f"Công trình trích dẫn Realinho et al. (2022) theo năm (OpenAlex, {date.today():%d/%m/%Y})", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", color="#e1e0d9"); ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout(); fig.savefig(FIG / "24_citations_by_year.png", dpi=200)

    print(f"Bài tham chiếu: cited_by={main['cited_by_count']} | refs={len(main['referenced_works'])} (lấy được {len(refs)})")
    print(f"Công trình trích dẫn lấy được: {len(cdf)} | theo năm: {dict(Counter(cdf.year))}")
    print(f"Theo loại: {dict(Counter(cdf.type))}")
    print(f"BibTeX: {len(entries)} mục -> {REP / 'references.bib'}")
