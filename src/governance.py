"""Kế hoạch nguồn lực, ma trận RACI và ma trận truyền thông.

Chạy SAU src/wbs.py và src/stakeholders.py:
    python src/governance.py
Đầu ra:
    report/sections/_generated/resource_communication.tex   (bản sinh tự động, để đối chiếu)
    outputs/figures/22_org_chart.png, 23_resource_heatmap.png
    outputs/tables/raci.csv, communication_matrix.csv, resource_plan.csv

Lưu ý: báo cáo dùng bản đã chỉnh tay report/sections/resource_communication.tex; script KHÔNG ghi đè
file đó. Khi đổi dữ liệu ở đây: chạy lại script (hình và CSV cập nhật trực tiếp), so sánh bản trong
_generated/ với bản chỉnh tay, rồi chép phần thay đổi sang bản chỉnh tay.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
# Bản .tex trong report/sections/ đã được chỉnh tay (đồng bộ từ dist ngày 26/11/2026).
# Script chỉ ghi bản sinh tự động vào report/sections/_generated/ để không ghi đè bản đã chỉnh;
# muốn cập nhật số liệu, so sánh hai bản rồi chép phần cần thiết sang file đã chỉnh.
TAB, FIG, SEC = ROOT / "outputs" / "tables", ROOT / "outputs" / "figures", ROOT / "report" / "sections" / "_generated"
SEC.mkdir(parents=True, exist_ok=True)
START = np.datetime64("2026-09-07")
read = lambda f, **k: pd.read_csv(TAB / f, encoding="utf-8-sig", **k)


def esc(s):
    s = str(s)
    for a, b in [("&", r"\&"), ("%", r"\%"), ("→", r"$\rightarrow$"), ("≤", r"$\leq$"), ("–", "--")]:
        s = s.replace(a, b)
    return s


def num(v, d=1):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", "{,}").replace("X", ".")


day_date = lambda d: pd.Timestamp(np.busday_offset(START, int(d), roll="forward"))

# ====================================================================== 1. KẾ HOẠCH NGUỒN LỰC
# vai trò (khớp tên tài nguyên MS Project), viết tắt, nguồn nhân sự, trách nhiệm chính, năng lực yêu cầu
TEAM = [
    ("Quản lý dự án", "PM", "Trung tâm CNTT (Trưởng nhóm Chuyển đổi số)",
     "Lập và kiểm soát kế hoạch, ngân sách, rủi ro; báo cáo Nhà tài trợ; điều phối các bên",
     "PMP/kinh nghiệm quản lý dự án CNTT; MS Project; EVM"),
    ("Business Analyst", "BA", "Biệt phái từ Trung tâm CNTT",
     "Khảo sát, đặc tả yêu cầu (SRS); thiết kế UI/UX; tài liệu người dùng; điều phối UAT",
     "Phân tích nghiệp vụ giáo dục; BPMN; viết use case"),
    ("Data Engineer", "DE", "Trung tâm CNTT",
     "Trích xuất, làm sạch dữ liệu; ETL; hạ tầng; bảo mật và phân quyền dữ liệu",
     "SQL, Python, ETL; quản trị CSDL; an toàn thông tin"),
    ("Data Scientist", "DS", "Hợp đồng chuyên gia theo dự án",
     "EDA, xây dựng đặc trưng, mô hình, chọn ngưỡng, giải thích SHAP; API dự đoán",
     "Machine learning, xử lý mất cân bằng lớp, đánh giá mô hình"),
    ("Lập trình viên", "DEV", "Trung tâm CNTT",
     "Thiết kế kiến trúc; phát triển dashboard và API; tích hợp hệ thống; sửa lỗi",
     "Web full-stack; REST API; tích hợp hệ thống"),
    ("Kiểm thử viên", "QA", "Hợp đồng theo dự án",
     "Kế hoạch và kịch bản kiểm thử; kiểm thử chức năng, hiệu năng, bảo mật; đảm bảo chất lượng",
     "Kiểm thử phần mềm; tự động hóa; OWASP"),
    ("Chuyên viên CTSV", "CTSV", "Phòng Công tác Sinh viên",
     "Đại diện người dùng nghiệp vụ; thiết kế quy trình can thiệp; truyền thông; đào tạo",
     "Nghiệp vụ tư vấn, hỗ trợ sinh viên"),
]
asg = read("wbs_assignments.csv", dtype={"WBS": str})
cpm = read("wbs_cpm.csv", dtype={"WBS": str})
X = asg.merge(cpm[["WBS", "ES", "EF"]], on="WBS")
H = int(cpm.EF.max())
roles = [t[0] for t in TEAM]
daily = pd.DataFrame(0.0, index=roles, columns=range(H))
for r in X.itertuples():
    if r.Resource in daily.index and r.EF > r.ES:
        daily.loc[r.Resource, int(r.ES):int(r.EF) - 1] += r.Units
assert daily.values.max() <= 1 + 1e-9, "Có vai trò bị quá tải"
weekly = daily.T.groupby(np.arange(H) // 5).sum().T / 5          # mức sử dụng trung bình mỗi tuần (0–1)

plan = []
for name, ab, src, resp, skill in TEAM:
    d = daily.loc[name]; act = d[d > 0]
    g = asg[asg.Resource == name]
    plan.append(dict(Role=name, Abbr=ab, Source=src, Resp=resp, Skill=skill, Hours=g.Work_h.sum(), Cost=g.Cost.sum(),
                     From=day_date(act.index.min()), To=day_date(act.index.max()),
                     Util=d.sum() / H, Peak=d.max()))
plan = pd.DataFrame(plan)
plan.to_csv(TAB / "resource_plan.csv", index=False, encoding="utf-8-sig")

# ---- heatmap mức sử dụng
BLUES = ["#f4f8fd", "#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
from matplotlib.colors import LinearSegmentedColormap
cmap = LinearSegmentedColormap.from_list("blue", BLUES)
plt.rcParams.update({"font.size": 10, "figure.facecolor": "#fcfcfb", "savefig.facecolor": "#fcfcfb"})
fig, ax = plt.subplots(figsize=(10, 4.2))
ax.imshow(weekly.values, cmap=cmap, vmin=0, vmax=1, aspect="auto")
for i in range(weekly.shape[0]):
    for j in range(weekly.shape[1]):
        v = weekly.values[i, j]
        if v > 0:
            ax.text(j, i, f"{v * 100:.0f}", ha="center", va="center", fontsize=8, color="#ffffff" if v > 0.55 else "#0b0b0b")
ax.set_yticks(range(len(roles)), [f"{t[1]} – {t[0]}" for t in TEAM])
ax.set_xticks(range(weekly.shape[1]), [f"T{j + 1}\n{day_date(5 * j + 4):%d/%m}" for j in range(weekly.shape[1])], fontsize=8)
ax.tick_params(length=0, colors="#52514e")
for s in ax.spines.values(): s.set_visible(False)
ax.set_xticks(np.arange(-0.5, weekly.shape[1]), minor=True); ax.set_yticks(np.arange(-0.5, len(roles)), minor=True)
ax.grid(which="minor", color="#fcfcfb", lw=2); ax.tick_params(which="minor", length=0)
ax.set_title("Mức sử dụng nguồn lực theo tuần (% thời gian, trung bình tuần)", loc="left", fontweight="bold")
fig.tight_layout(); fig.savefig(FIG / "23_resource_heatmap.png", dpi=200); plt.close(fig)

# ---- sơ đồ tổ chức dự án
fig, ax = plt.subplots(figsize=(10, 5.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 6.2); ax.axis("off")
def box(x, y, w, h, text, fc="#ffffff", ec="#2a78d6", bold=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.4))
    ax.text(x, y, text, ha="center", va="center", fontsize=9, fontweight="bold" if bold else "normal", color="#0b0b0b")
def line(x1, y1, x2, y2, ls="-"):
    ax.plot([x1, x2], [y1, y2], color="#898781", lw=1.2, ls=ls, zorder=0)
box(5, 5.6, 4.4, 0.7, "Ban chỉ đạo dự án\nHiệu trưởng (chủ tịch) · NTT · P. Đào tạo · P. KH-TC", fc="#cde2fb", bold=True)
box(5, 4.5, 3.6, 0.6, "Nhà tài trợ: Phó Hiệu trưởng phụ trách Đào tạo", fc="#e6f0fc", bold=True)
box(5, 3.4, 2.6, 0.6, "Quản lý dự án (PM)", fc="#2a78d6", ec="#2a78d6", bold=True)
ax.texts[-1].set_color("#ffffff")
box(1.3, 4.5, 2.3, 0.75, "Tổ tư vấn\nPháp chế (DPIA, NĐ 13)", ec="#898781")
box(8.7, 4.5, 2.3, 0.75, "Đơn vị vận hành\nTrung tâm CNTT", ec="#898781")
line(5, 5.25, 5, 4.8); line(5, 4.2, 5, 3.7); line(2.45, 4.5, 3.2, 4.5, ":"); line(6.8, 4.5, 7.55, 4.5, ":")
groups = [(1.6, "Nhóm nghiệp vụ", ["BA – Business Analyst", "CTSV – Chuyên viên CTSV"]),
          (5.0, "Nhóm dữ liệu & mô hình", ["DE – Data Engineer", "DS – Data Scientist"]),
          (8.4, "Nhóm phát triển & kiểm thử", ["DEV – Lập trình viên", "QA – Kiểm thử viên"])]
line(1.6, 2.7, 8.4, 2.7); line(5, 3.1, 5, 2.7)
for x, title, members in groups:
    line(x, 2.7, x, 2.45)
    box(x, 2.2, 2.9, 0.5, title, fc="#f4f8fd", bold=True)
    for k, m in enumerate(members):
        line(x, 1.95 - 0.55 * k, x, 1.75 - 0.55 * k)
        box(x, 1.5 - 0.55 * k, 2.7, 0.45, m)
box(5, 0.25, 6.4, 0.42, "Người dùng chính: cố vấn học tập, Ban chủ nhiệm Khoa (tham gia khảo sát, UAT, thí điểm)", ec="#898781")
ax.set_title("Sơ đồ tổ chức dự án EWS", loc="left", fontweight="bold")
fig.tight_layout(); fig.savefig(FIG / "22_org_chart.png", dpi=200); plt.close(fig)

# ====================================================================== 2. MA TRẬN RACI
RCOLS = ["BCĐ", "NTT", "PM", "BA", "DE", "DS", "DEV", "QA", "CTSV", "PĐT", "CNTT", "PC"]
RACI = [  # sản phẩm/quyết định, WBS, chuỗi RACI theo thứ tự RCOLS
    ("Điều lệ dự án", "1.2", "I A R C - - - - C C - -"),
    ("Sổ đăng ký các bên liên quan", "1.3", "- I A R - - - - C - - -"),
    ("Kế hoạch dự án và đường cơ sở", "2.2–2.8", "I A R C C C C C C - - -"),
    ("DPIA và thỏa thuận chia sẻ dữ liệu", "2.7", "- A R R R - - - - C C C"),
    ("Đặc tả yêu cầu phần mềm (SRS)", "3.2", "- I A R C C C C C C - -"),
    ("Kiến trúc và phương án tích hợp", "3.3", "- - A I R C R - - - C -"),
    ("Quy trình can thiệp sinh viên", "3.5", "- A C C - - - - R C - -"),
    ("Bộ dữ liệu sạch và quy trình ETL", "4.1–4.5", "- - A I R C - - - C C -"),
    ("Mô hình dự đoán và ngưỡng cảnh báo", "5.1–5.5", "- I A C C R - C C - - -"),
    ("Phê duyệt mô hình (M3)", "5.6", "I A R C - R - C C - - -"),
    ("Dashboard và dịch vụ dự đoán (API)", "6.2–6.3", "- - A C C R R C - - - -"),
    ("Tích hợp hệ thống, phân quyền, bảo mật", "6.4–6.5", "- - A - R - R C - C C C"),
    ("Kiểm thử hệ thống", "7.1–7.3", "- - A C C C R R - - - -"),
    ("Tài liệu và đào tạo người dùng", "7.4–7.5", "- I A R - C - - R - - -"),
    ("Nghiệm thu người dùng (UAT, M5)", "7.6", "I A C R - - - R R C - -"),
    ("Thí điểm và Go-live (M6)", "8.1–8.3", "I A R C C C C - R C C -"),
    ("Chuyển giao vận hành", "8.5", "- I A - R R C - C - C -"),
    ("Báo cáo tình hình và EVM hằng tuần", "10.1", "I I A/R C C C C C C - - -"),
    ("Phê duyệt yêu cầu thay đổi vượt thẩm quyền PM", "10.1", "A R R C - - - - - - - -"),
    ("Nghiệm thu, đóng dự án, bài học kinh nghiệm", "9.1–9.3", "I A R R R R R R R C C -"),
]
rdf = pd.DataFrame([dict(zip(["Sản phẩm", "WBS"] + RCOLS, [n, w] + s.split())) for n, w, s in RACI])
for _, r in rdf.iterrows():
    vals = [r[c] for c in RCOLS]
    assert sum("A" in v for v in vals) == 1, f"RACI: '{r['Sản phẩm']}' phải có đúng 1 A"
    assert any("R" in v for v in vals), f"RACI: '{r['Sản phẩm']}' thiếu R"
rdf.to_csv(TAB / "raci.csv", index=False, encoding="utf-8-sig")

# ====================================================================== 3. MA TRẬN TRUYỀN THÔNG
st = read("stakeholder_register.csv")
COMM = [  # nội dung, mục đích, đối tượng (ID), kênh, tần suất/thời điểm, người phụ trách, sản phẩm lưu trữ
    ("Họp khởi động dự án", "Thống nhất mục tiêu, phạm vi, vai trò, cách làm việc", "S02 S03 S04 S05 S06 S11 S14",
     "Họp trực tiếp, slide", "Một lần, 14/09 (2.1)", "PM", "Biên bản, slide kick-off"),
    ("Họp nhanh đội dự án (stand-up)", "Đồng bộ công việc, phát hiện vướng mắc sớm", "S14",
     "Trực tuyến 15 phút", "Hằng ngày", "PM", "Bảng công việc (task board)"),
    ("Báo cáo tình hình dự án", "Tiến độ, chi phí (SPI, CPI, EAC), rủi ro, vấn đề, quyết định cần đưa ra", "S02 S14",
     "Email + dashboard dự án", "Hằng tuần, chiều thứ Sáu", "PM", "Báo cáo tuần, file .mpp cập nhật"),
    ("Họp Ban chỉ đạo", "Phê duyệt mốc, thay đổi vượt thẩm quyền, xử lý rủi ro mức Cao", "S01 S02 S03 S05",
     "Họp trực tiếp, báo cáo 1 trang", "Hằng tháng và tại M1, M3, M5", "Nhà tài trợ / PM", "Biên bản, nghị quyết"),
    ("Rà soát và phê duyệt mốc (phase gate)", "Nghiệm thu sản phẩm của giai đoạn, quyết định chuyển giai đoạn", "S02 S03 S04 S14",
     "Họp rà soát, demo", "Tại mỗi mốc M0–M7", "PM", "Phiếu nghiệm thu mốc"),
    ("Báo cáo tài chính dự án", "Giải ngân so với đường cơ sở, sử dụng dự phòng", "S05 S02",
     "Biểu mẫu tài chính", "Hằng tháng", "PM", "Báo cáo chi phí, EVM"),
    ("Hội thảo khảo sát yêu cầu", "Thu thập nhu cầu cảnh báo, quy trình can thiệp", "S03 S04 S07 S08",
     "Hội thảo, phỏng vấn, khảo sát trực tuyến", "Tuần 4 (3.1)", "BA", "Biên bản khảo sát, SRS"),
    ("Tham vấn bảo vệ dữ liệu cá nhân", "Đánh giá tác động (DPIA), điều khoản chia sẻ dữ liệu", "S11 S03 S05",
     "Văn bản, họp chuyên đề", "Tuần 2–3 (2.7) và trước Go-live", "PM", "Hồ sơ DPIA, thỏa thuận"),
    ("Họp kỹ thuật tích hợp", "Phạm vi API, lịch tích hợp, xử lý sự cố", "S06 S12 S14",
     "Trực tuyến, ticket", "Hằng tuần trong giai đoạn 6", "DE / DEV", "Biên bản, nhật ký vấn đề"),
    ("Bản tin dự án", "Thông báo tiến độ, lợi ích, lịch tham gia khảo sát/đào tạo", "S07 S08 S10",
     "Email, cổng thông tin nội bộ", "Hai tuần một lần", "CTSV", "Bản tin lưu trên cổng"),
    ("Đào tạo và hướng dẫn sử dụng", "Cố vấn dùng được dashboard, hiểu giải thích SHAP và quy trình can thiệp", "S07 S04 S08",
     "Lớp tập huấn, video, tài liệu", "Tuần 14 (7.5) và trước Go-live", "DS / CTSV", "Tài liệu, danh sách tham dự"),
    ("Truyền thông Go-live", "Giới thiệu chương trình hỗ trợ sớm, cam kết bảo mật, không gắn nhãn", "S09 S10 S13 S01",
     "Website, email sinh viên, fanpage, thư phụ huynh", "Tuần 15 (8.3)", "CTSV / Nhà tài trợ", "Thông cáo, FAQ"),
    ("Báo cáo vấn đề và leo thang", "Xử lý vấn đề vượt thẩm quyền theo quy trình leo thang", "S02 S14",
     "Điện thoại / email khẩn", "Khi phát sinh, trong 24 giờ", "PM", "Nhật ký vấn đề"),
    ("Báo cáo đóng dự án", "Kết quả so với mục tiêu, bài học kinh nghiệm, bàn giao", "S01 S02 S03 S04 S06 S14",
     "Báo cáo, họp tổng kết", "Một lần, 25/12 (9.2)", "PM", "Báo cáo đóng dự án"),
]
cdf = pd.DataFrame(COMM, columns=["Nội dung", "Mục đích", "Đối tượng", "Kênh", "Tần suất", "Phụ trách", "Lưu trữ"])
covered = set(" ".join(cdf["Đối tượng"]).split())
missing = sorted(set(st.ID) - covered)
assert not missing, f"Bên liên quan chưa có trong kế hoạch truyền thông: {missing}"
cdf.to_csv(TAB / "communication_matrix.csv", index=False, encoding="utf-8-sig")
n_team, n_st = 8, len(st)
ch = lambda n: n * (n - 1) // 2

# ====================================================================== LaTeX
L = [r"""% =====================================================================
% KẾ HOẠCH NGUỒN LỰC – RACI – TRUYỀN THÔNG
% Sinh tự động bởi src/governance.py (không sửa tay)
% Gói cần có: booktabs, longtable, array, graphicx, pdflscape (tùy chọn)
% =====================================================================
\section{Kế hoạch nguồn lực}
\label{sec:resource}
\subsection{Tổ chức dự án}
Dự án được tổ chức theo mô hình ma trận: các thành viên được biệt phái từ những đơn vị chức năng (Trung tâm CNTT, Phòng CTSV) hoặc ký hợp đồng theo dự án; họ vẫn thuộc đơn vị chủ quản nhưng nhận phân công công việc hằng ngày từ PM. PM báo cáo trực tiếp Nhà tài trợ, còn Ban chỉ đạo phê duyệt các mốc chính và những thay đổi vượt thẩm quyền của PM (Hình~\ref{fig:org-chart}). Đội gồm 7 vai trò, là cấu hình thường gặp của một dự án hệ thống thông tin cỡ vừa có thành phần học máy: mỗi chức năng quản lý, nghiệp vụ, dữ liệu, mô hình, phát triển, kiểm thử và đại diện người dùng do một người đảm nhận.

\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth]{22_org_chart.png}
\caption{Sơ đồ tổ chức dự án}
\label{fig:org-chart}
\end{figure}

\subsection{Vai trò, trách nhiệm và kế hoạch huy động}
{\small
\begin{longtable}{p{2.3cm} p{2.4cm} p{5.6cm} p{3.4cm}}
\caption{Vai trò, trách nhiệm và năng lực yêu cầu}\label{tab:roles}\\
\toprule
\textbf{Vai trò} & \textbf{Nguồn nhân sự} & \textbf{Trách nhiệm chính} & \textbf{Năng lực yêu cầu} \\
\midrule
\endfirsthead
\toprule
\textbf{Vai trò} & \textbf{Nguồn nhân sự} & \textbf{Trách nhiệm chính} & \textbf{Năng lực yêu cầu} \\
\midrule
\endhead
\bottomrule
\endlastfoot"""]
for r in plan.itertuples():
    L.append(f"{esc(r.Role)} ({r.Abbr}) & {esc(r.Source)} & {esc(r.Resp)} & {esc(r.Skill)} \\\\")
L.append(r"""\end{longtable}
}

\begin{table}[htbp]
\centering
\caption{Kế hoạch huy động và mức sử dụng nguồn lực}
\label{tab:resource-plan}
{\small
\begin{tabular}{l c c r r c c}
\toprule
\textbf{Vai trò} & \textbf{Tham gia từ} & \textbf{Giải phóng} & \textbf{Giờ công} & \textbf{Chi phí (tr)} & \textbf{Sử dụng TB} & \textbf{Đỉnh} \\
\midrule""")
for r in plan.itertuples():
    L.append(f"{r.Abbr} & {r.From:%d/%m} & {r.To:%d/%m} & {num(r.Hours, 0)} & {num(r.Cost / 1e6)} & {num(100 * r.Util, 0)}\\% & {num(100 * r.Peak, 0)}\\% \\\\")
L.append(r"\midrule")
L.append(f"\\textbf{{Tổng}} & & & {num(plan.Hours.sum(), 0)} & \\textbf{{{num(plan.Cost.sum() / 1e6)}}} & {num(100 * plan.Util.mean(), 0)}\\% & \\\\")
low = plan.sort_values("Util").head(2)
L.append(r"""\bottomrule
\multicolumn{7}{l}{\footnotesize Sử dụng TB: tổng phân bổ chia cho 80 ngày làm việc; Đỉnh: mức phân bổ cao nhất trong một ngày.}
\end{tabular}}
\end{table}

""" + f"Bản đồ nhiệt ở Hình~\\ref{{fig:resource-heatmap}} cho thấy nhu cầu nguồn lực dịch chuyển rõ theo giai đoạn: BA bận nhất ở giai đoạn khởi động và phân tích yêu cầu, Data Engineer và Data Scientist ở giai đoạn dữ liệu và mô hình, Lập trình viên ở giai đoạn xây dựng hệ thống, còn Kiểm thử viên và Chuyên viên CTSV tập trung chủ yếu vào kiểm thử, đào tạo và triển khai. Không vai trò nào bị phân bổ quá 100\\% trong bất kỳ ngày nào. Mức sử dụng trung bình thấp của {low.Abbr.iloc[0]} ({num(100 * low.Util.iloc[0], 0)}\\%) và {low.Abbr.iloc[1]} ({num(100 * low.Util.iloc[1], 0)}\\%) phản ánh tính chất công việc theo đợt, vì vậy hai vai trò này được huy động bán thời gian hoặc theo hợp đồng từng đợt; thời gian không tham gia dự án được trả về đơn vị chủ quản.\n" + r"""
\begin{figure}[htbp]
\centering
\includegraphics[width=\textwidth]{23_resource_heatmap.png}
\caption{Mức sử dụng nguồn lực theo tuần}
\label{fig:resource-heatmap}
\end{figure}

\section{Ma trận phân công trách nhiệm (RACI)}
\label{sec:raci}
Ma trận RACI làm rõ ai làm gì đối với từng sản phẩm bàn giao và quyết định chính, tránh tình trạng việc chung không ai chịu trách nhiệm. Trong mỗi dòng, \textbf{R} là người thực hiện, \textbf{A} là người chịu trách nhiệm giải trình (chỉ có một người), \textbf{C} là người được tham vấn và \textbf{I} là người được thông báo; ma trận được kiểm tra tự động để bảo đảm mỗi dòng có đúng một A và ít nhất một R. Bảng~\ref{tab:raci} cho thấy một sự phân vai nhất quán: PM chịu trách nhiệm giải trình với phần lớn sản phẩm chuyên môn, Nhà tài trợ là người giải trình cho các văn bản nền tảng và các mốc phê duyệt, còn Ban chỉ đạo chỉ đóng vai trò A đối với các thay đổi vượt thẩm quyền của PM.

\begin{table}[htbp]
\centering
\caption{Ma trận RACI của các sản phẩm và quyết định chính}
\label{tab:raci}
{\footnotesize
\setlength{\tabcolsep}{3pt}
\begin{tabular}{p{4.6cm} c """ + "c " * len(RCOLS) + r"""}
\toprule
\textbf{Sản phẩm / quyết định} & \textbf{WBS} & """ + " & ".join(f"\\textbf{{{c}}}" for c in RCOLS) + r""" \\
\midrule""")
for _, r in rdf.iterrows():
    cells = [("\\textbf{" + r[c] + "}") if "A" in r[c] else ("" if r[c] == "-" else r[c]) for c in RCOLS]
    L.append(f"{esc(r['Sản phẩm'])} & {esc(r['WBS'])} & " + " & ".join(cells) + " \\\\")
L.append(r"""\bottomrule
\multicolumn{""" + str(len(RCOLS) + 2) + r"""}{p{15cm}}{\footnotesize BCĐ: Ban chỉ đạo; NTT: Nhà tài trợ; PĐT: Phòng Đào tạo (chủ sở hữu dữ liệu); CNTT: Trung tâm CNTT (đơn vị vận hành); PC: Pháp chế. Các vai trò còn lại như Bảng~\ref{tab:roles}.}
\end{tabular}}
\end{table}

\section{Kế hoạch truyền thông}
\label{sec:communication}
""" + f"Kế hoạch truyền thông được xây dựng trực tiếp từ kết quả phân tích các bên liên quan (Mục~\\ref{{sec:stakeholders}}). Nhóm \\textit{{quản lý chặt chẽ}} tham gia các cuộc họp ra quyết định, nhóm \\textit{{giữ hài lòng}} nhận báo cáo tóm tắt theo mốc, còn nhóm \\textit{{thông tin đầy đủ}} nhận bản tin định kỳ và được mời tham gia khảo sát, đào tạo. Theo công thức $n(n-1)/2$, chỉ riêng đội dự án ({n_team} người, tính cả Nhà tài trợ) đã có {ch(n_team)} kênh trao đổi tiềm năng, và con số này lên tới {ch(n_st)} kênh giữa {n_st} nhóm bên liên quan. Với ngần ấy kênh, thông tin rất dễ bị sai lệch nếu không được kiểm soát; vì vậy mọi thông tin chính thức đều đi qua PM và qua các kênh đã được chuẩn hóa ở Bảng~\\ref{{tab:communication}}. Cả {n_st} bên liên quan đều được bao phủ bởi ít nhất một hoạt động truyền thông.\n" + r"""
{\footnotesize
\begin{longtable}{p{2.5cm} p{3.6cm} p{1.6cm} p{2.4cm} p{2.2cm} p{1.5cm} p{1.9cm}}
\caption{Ma trận truyền thông}\label{tab:communication}\\
\toprule
\textbf{Nội dung} & \textbf{Mục đích} & \textbf{Đối tượng} & \textbf{Kênh / hình thức} & \textbf{Tần suất} & \textbf{Phụ trách} & \textbf{Lưu trữ} \\
\midrule
\endfirsthead
\toprule
\textbf{Nội dung} & \textbf{Mục đích} & \textbf{Đối tượng} & \textbf{Kênh / hình thức} & \textbf{Tần suất} & \textbf{Phụ trách} & \textbf{Lưu trữ} \\
\midrule
\endhead
\bottomrule
\multicolumn{7}{l}{\footnotesize Mã đối tượng theo Sổ đăng ký các bên liên quan (Bảng~\ref{tab:stakeholder-register}).}\\
\endlastfoot""")
for r in cdf.itertuples(index=False):
    L.append(" & ".join(esc(v).replace(" S", ", S") if i == 2 else esc(v) for i, v in enumerate(r)) + " \\\\")
L.append(r"""\end{longtable}
}

\subsection{Quy trình leo thang}
Không phải vấn đề nào cũng cần đến Ban chỉ đạo. Quy trình leo thang dưới đây phân cấp người xử lý theo mức độ nghiêm trọng của vấn đề, với các ngưỡng gắn với thẩm quyền đã quy định trong Điều lệ dự án và với các chỉ số EVM được theo dõi hằng tuần (Mục~\ref{sec:evm}).

\begin{table}[htbp]
\centering
\caption{Quy trình leo thang vấn đề}
\label{tab:escalation}
{\small
\begin{tabular}{c p{2.6cm} p{7.4cm} p{1.8cm}}
\toprule
\textbf{Cấp} & \textbf{Người xử lý} & \textbf{Điều kiện} & \textbf{Thời hạn} \\
\midrule
1 & Thành viên phụ trách & Vấn đề trong phạm vi công việc, không ảnh hưởng ngày kết thúc của công việc & 1 ngày \\
2 & Quản lý dự án & Công việc găng trễ $\leq 2$ ngày; thay đổi $\leq \pm 5\%$ chi phí hoặc $\leq \pm 1$ tuần của một gói công việc; SPI hoặc CPI trong khoảng 0,90--0,95 & 2 ngày \\
3 & Nhà tài trợ & Thay đổi vượt thẩm quyền PM; SPI hoặc CPI $< 0{,}90$; rủi ro mức Cao xảy ra; cần sử dụng trên 50\% dự phòng & 3 ngày \\
4 & Ban chỉ đạo & Thay đổi mốc chính, phạm vi hoặc tổng ngân sách 900 triệu VND; vấn đề pháp lý về dữ liệu cá nhân & Phiên họp gần nhất \\
\bottomrule
\end{tabular}}
\end{table}
""")
(SEC / "resource_communication.tex").write_text("\n".join(L) + "\n", encoding="utf-8")
print(plan[["Abbr", "Hours", "Cost", "From", "To", "Util", "Peak"]].round(2).to_string(index=False))
print(f"RACI: {len(rdf)} dòng hợp lệ | Truyền thông: {len(cdf)} hoạt động, phủ {len(covered & set(st.ID))}/{len(st)} bên liên quan")
print("Đã sinh:", SEC / "resource_communication.tex")
