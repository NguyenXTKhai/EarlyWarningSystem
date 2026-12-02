"""Stakeholder Register cho dự án EWS.

Nguồn dữ liệu duy nhất -> sinh ra:
  - report/sections/_generated/stakeholder_register.tex   (bản sinh tự động, để đối chiếu)
  - outputs/figures/13_stakeholder_power_interest.png
  - outputs/tables/stakeholder_register.csv

Chạy:  python src/stakeholders.py   (từ thư mục gốc dự án, môi trường ews-pm)
Lưu ý: báo cáo dùng bản đã chỉnh tay report/sections/stakeholder_register.tex; script KHÔNG ghi đè
file đó. Khi đổi dữ liệu ở đây: chạy lại script (hình và CSV cập nhật trực tiếp), so sánh bản trong
_generated/ với bản chỉnh tay, rồi chép phần thay đổi sang bản chỉnh tay.
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
# Bản .tex trong report/sections/ đã được chỉnh tay (đồng bộ từ dist ngày 26/11/2026).
# Script chỉ ghi bản sinh tự động vào report/sections/_generated/ để không ghi đè bản đã chỉnh;
# muốn cập nhật số liệu, so sánh hai bản rồi chép phần cần thiết sang file đã chỉnh.
FIG, TAB, SEC = ROOT / "outputs" / "figures", ROOT / "outputs" / "tables", ROOT / "report" / "sections" / "_generated"
SEC.mkdir(parents=True, exist_ok=True)
for p in (FIG, TAB, SEC):
    p.mkdir(parents=True, exist_ok=True)

# Mức độ tham gia (PMBOK): U=Không biết, R=Phản đối, N=Trung lập, S=Ủng hộ, L=Dẫn dắt
LEVELS = ["U", "R", "N", "S", "L"]
LEVEL_NAMES = {"U": "Không biết", "R": "Phản đối", "N": "Trung lập", "S": "Ủng hộ", "L": "Dẫn dắt"}

# id, tên/vai trò, short label (biểu đồ), nội bộ/bên ngoài, quyền lực(1-5), quan tâm(1-5),
# kỳ vọng/mối quan tâm chính, mức tham gia hiện tại, mong muốn
S = [
    ("S01", "Hiệu trưởng / Hội đồng trường", "Hiệu trưởng", "Nội bộ", 5, 3,
     "Nâng tỷ lệ giữ chân SV, chỉ số kiểm định; hiệu quả đầu tư", "N", "S"),
    ("S02", "Phó Hiệu trưởng phụ trách Đào tạo (Nhà tài trợ)", "Nhà tài trợ", "Nội bộ", 5, 5,
     "Dự án đúng tiến độ, ngân sách; giảm tỷ lệ bỏ học", "L", "L"),
    ("S03", "Phòng Đào tạo (chủ sở hữu dữ liệu học tập)", "P. Đào tạo", "Nội bộ", 4, 5,
     "Dữ liệu được dùng đúng mục đích; không tăng khối lượng công việc", "N", "L"),
    ("S04", "Phòng Công tác Sinh viên (chủ quy trình can thiệp)", "P. CTSV", "Nội bộ", 4, 5,
     "Danh sách cảnh báo chính xác, vừa năng lực xử lý; quy trình rõ ràng", "S", "L"),
    ("S05", "Phòng Kế hoạch -- Tài chính", "P. KH-TC", "Nội bộ", 4, 3,
     "Kiểm soát chi phí; dữ liệu học phí/công nợ được bảo mật", "N", "S"),
    ("S06", "Trung tâm Công nghệ Thông tin", "TT CNTT", "Nội bộ", 3, 4,
     "Hệ thống ổn định, dễ vận hành, tích hợp được hạ tầng sẵn có", "N", "S"),
    ("S07", "Cố vấn học tập / Giảng viên chủ nhiệm (người dùng cuối)", "Cố vấn HT", "Nội bộ", 2, 5,
     "Công cụ dễ dùng, giải thích được lý do cảnh báo; không thêm thủ tục", "U", "S"),
    ("S08", "Ban chủ nhiệm các Khoa", "Ban CN Khoa", "Nội bộ", 3, 3,
     "Thông tin tổng hợp theo ngành; hỗ trợ cải tiến chương trình", "U", "S"),
    ("S09", "Sinh viên", "Sinh viên", "Nội bộ", 2, 4,
     "Được hỗ trợ kịp thời; quyền riêng tư; không bị ``dán nhãn''", "U", "N"),
    ("S10", "Đoàn Thanh niên -- Hội Sinh viên", "Đoàn - Hội", "Nội bộ", 2, 3,
     "Phối hợp hỗ trợ SV khó khăn; truyền thông tích cực", "U", "S"),
    ("S11", "Bộ phận Pháp chế -- Thanh tra (bảo vệ dữ liệu)", "Pháp chế", "Nội bộ", 4, 2,
     "Tuân thủ Luật Bảo vệ dữ liệu cá nhân; có đánh giá tác động xử lý dữ liệu", "N", "S"),
    ("S12", "Nhà cung cấp phần mềm quản lý đào tạo", "NCC phần mềm", "Bên ngoài", 3, 2,
     "Phạm vi tích hợp rõ ràng; được thanh toán nếu phát sinh tùy biến", "N", "S"),
    ("S13", "Phụ huynh sinh viên", "Phụ huynh", "Bên ngoài", 1, 2,
     "Con em được quan tâm, hỗ trợ học tập", "U", "U"),
    ("S14", "Đội dự án (PM, BA, DE, DS, Dev, QA)", "Đội dự án", "Nội bộ", 3, 5,
     "Yêu cầu rõ ràng, nguồn lực đủ, dữ liệu sẵn sàng đúng hạn", "S", "L"),
]
cols = ["ID", "Bên liên quan", "Nhãn", "Phân loại", "Quyền lực", "Quan tâm", "Kỳ vọng", "Hiện tại", "Mong muốn"]
df = pd.DataFrame(S, columns=cols)


def quadrant(p, i):
    if p >= 3 and i >= 3:
        return "Quản lý chặt chẽ"
    if p >= 3:
        return "Giữ hài lòng"
    if i >= 3:
        return "Thông tin đầy đủ"
    return "Theo dõi"


STRATEGY = {
    "Quản lý chặt chẽ": "Tham gia ra quyết định; họp định kỳ; báo cáo trực tiếp",
    "Giữ hài lòng": "Báo cáo tóm tắt theo mốc; xin ý kiến ở các quyết định then chốt",
    "Thông tin đầy đủ": "Cập nhật thường xuyên; mời tham gia khảo sát, UAT, đào tạo",
    "Theo dõi": "Thông tin chung qua kênh truyền thông của Nhà trường",
}
df["Nhóm"] = [quadrant(p, i) for p, i in zip(df["Quyền lực"], df["Quan tâm"])]
df["Chiến lược"] = df["Nhóm"].map(STRATEGY)
# Hành động riêng để dịch chuyển mức tham gia
ACTIONS = {
    "S01": "Trình bày business case và kết quả thí điểm tại giao ban",
    "S03": "Ký thỏa thuận chia sẻ dữ liệu; mời làm đồng chủ trì nghiệm thu",
    "S04": "Đồng thiết kế quy trình can thiệp và ngưỡng cảnh báo",
    "S05": "Báo cáo EVM hằng tháng; minh bạch chi phí",
    "S06": "Tham gia thiết kế kiến trúc từ đầu; chuyển giao vận hành",
    "S07": "Khảo sát nhu cầu, mời tham gia UAT, đào tạo thực hành",
    "S08": "Dashboard tổng hợp theo khoa; demo cuối mỗi giai đoạn",
    "S09": "Công khai mục đích sử dụng dữ liệu; lấy ý kiến qua Hội SV",
    "S10": "Phối hợp truyền thông và kênh hỗ trợ đồng đẳng",
    "S11": "Thực hiện đánh giá tác động xử lý dữ liệu cá nhân (DPIA) trước go-live",
    "S12": "Thống nhất đặc tả giao diện tích hợp (API) bằng văn bản",
}
df["Hành động"] = df["ID"].map(ACTIONS).fillna("Duy trì theo chiến lược nhóm")
df.drop(columns="Nhãn").to_csv(TAB / "stakeholder_register.csv", index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------- Biểu đồ quyền lực – quan tâm
fig, ax = plt.subplots(figsize=(8, 6.5))
ax.axhline(2.75, color="gray", lw=1); ax.axvline(2.75, color="gray", lw=1)
# Trục x = quan tâm, trục y = quyền lực
for (x, y, t) in [(1.6, 5.35, "GIỮ HÀI LÒNG"), (4.2, 5.35, "QUẢN LÝ CHẶT CHẼ"),
                  (1.6, 0.55, "THEO DÕI"), (4.2, 0.55, "THÔNG TIN ĐẦY ĐỦ")]:
    ax.text(x, y, t, ha="center", fontsize=9, color="gray", weight="bold")
color = {"S": "#2ca02c", "L": "#1f77b4", "N": "#ff7f0e", "U": "#d62728", "R": "#7f0000"}
offsets = {}
for _, r in df.iterrows():
    key = (r["Quan tâm"], r["Quyền lực"])
    k = offsets.get(key, 0); offsets[key] = k + 1
    x, y = r["Quan tâm"] + 0.0, r["Quyền lực"] + 0.0
    dx, dy = [(0, 0), (0.18, -0.18), (-0.18, -0.18), (0.18, 0.18), (-0.18, 0.18)][k % 5]
    ax.scatter(x + dx, y + dy, s=160, color=color[r["Hiện tại"]], edgecolor="black", zorder=3)
    ax.annotate(f'{r["ID"]} {r["Nhãn"]}', (x + dx, y + dy), xytext=(7, 4), textcoords="offset points", fontsize=7.5)
ax.set(xlim=(0.5, 5.6), ylim=(0.3, 5.6), xlabel="Mức độ quan tâm", ylabel="Quyền lực / ảnh hưởng",
       title="Lưới Quyền lực – Quan tâm của các bên liên quan (màu = mức tham gia hiện tại)")
ax.set_xticks(range(1, 6)); ax.set_yticks(range(1, 6))
for lv in ["U", "N", "S", "L"]:
    ax.scatter([], [], color=color[lv], edgecolor="black", s=80, label=LEVEL_NAMES[lv])
ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.08), fontsize=8, title="Hiện tại", title_fontsize=8)
plt.savefig(FIG / "13_stakeholder_power_interest.png", dpi=200, bbox_inches="tight")


# ---------------------------------------------------------------- LaTeX
def esc(s: str) -> str:
    return s.replace("&", r"\&").replace("%", r"\%")


grp = df.groupby("Nhóm")["ID"].apply(list)
ids = lambda g: ", ".join(grp.get(g, []))
gap = df[[LEVELS.index(m) - LEVELS.index(c) >= 2 for c, m in zip(df["Hiện tại"], df["Mong muốn"])]]
gap_txt = "; ".join(f'{r["ID"]} {esc(r["Nhãn"])} (từ \\textit{{{LEVEL_NAMES[r["Hiện tại"]].lower()}}} lên \\textit{{{LEVEL_NAMES[r["Mong muốn"]].lower()}}})'
                    for _, r in gap.iterrows())
n_gap = int((df["Hiện tại"] != df["Mong muốn"]).sum())

L = []
L.append(r"""% =====================================================================
% STAKEHOLDER REGISTER – sinh tự động bởi src/stakeholders.py (không sửa tay)
% Gói cần có: booktabs, longtable, array, graphicx
% =====================================================================
\section{Sổ đăng ký các bên liên quan (Stakeholder Register)}
\label{sec:stakeholders}

Một hệ thống cảnh báo sớm chạm tới nhiều đơn vị trong trường: dữ liệu thuộc về Phòng Đào tạo và Phòng Kế hoạch -- Tài chính, quy trình can thiệp do Phòng Công tác Sinh viên vận hành, người dùng hằng ngày là cố vấn học tập, còn đối tượng chịu tác động cuối cùng là sinh viên. Vì vậy các bên liên quan được xác định từ ba nguồn: phỏng vấn Nhà tài trợ, sơ đồ tổ chức của Nhà trường và phân tích luồng dữ liệu của hệ thống. Mỗi bên được đánh giá theo hai tiêu chí trên thang 1--5: \textbf{quyền lực} (khả năng ảnh hưởng tới quyết định và nguồn lực của dự án) và \textbf{mức độ quan tâm} (mức độ bị dự án tác động).

\subsection{Danh sách và đánh giá}
{\small
\begin{longtable}{p{0.8cm} p{4.0cm} p{1.4cm} c c p{5.6cm}}
\caption{Sổ đăng ký các bên liên quan}\label{tab:stakeholder-register}\\
\toprule
\textbf{ID} & \textbf{Bên liên quan} & \textbf{Phân loại} & \textbf{QL} & \textbf{QT} & \textbf{Kỳ vọng / mối quan tâm chính} \\
\midrule
\endfirsthead
\toprule
\textbf{ID} & \textbf{Bên liên quan} & \textbf{Phân loại} & \textbf{QL} & \textbf{QT} & \textbf{Kỳ vọng / mối quan tâm chính} \\
\midrule
\endhead
\bottomrule
\multicolumn{6}{l}{\footnotesize QL: quyền lực; QT: mức độ quan tâm (thang 1--5).}\\
\endlastfoot""")
for _, r in df.iterrows():
    L.append(f'{r["ID"]} & {esc(r["Bên liên quan"])} & {r["Phân loại"]} & {r["Quyền lực"]} & {r["Quan tâm"]} & {esc(r["Kỳ vọng"])} \\\\')
L.append(r"""\end{longtable}
}

\subsection{Lưới quyền lực -- quan tâm}
Đặt các bên liên quan lên lưới quyền lực -- quan tâm (Hình~\ref{fig:stakeholder-grid}) cho thấy dự án có nhiều bên cần \textbf{quản lý chặt chẽ} (""" + ids("Quản lý chặt chẽ") + r"""): đây là những đơn vị vừa có quyền quyết định vừa bị dự án tác động trực tiếp, nên cần tham gia vào các quyết định và nhận báo cáo thường xuyên. Nhóm \textbf{giữ hài lòng} (""" + ids("Giữ hài lòng") + r""") ít quan tâm tới công việc hằng ngày nhưng có thể chặn dự án ở những điểm then chốt như phê duyệt bảo vệ dữ liệu cá nhân hay tích hợp phần mềm. Nhóm \textbf{thông tin đầy đủ} (""" + ids("Thông tin đầy đủ") + r""") gồm người dùng cuối và sinh viên, có quyền lực thấp nhưng quyết định việc hệ thống có thực sự được sử dụng hay không; nhóm \textbf{theo dõi} (""" + ids("Theo dõi") + r""") chỉ cần thông tin chung.

\begin{figure}[htbp]
\centering
\includegraphics[width=0.85\textwidth]{13_stakeholder_power_interest.png}
\caption{Lưới quyền lực -- quan tâm của các bên liên quan}
\label{fig:stakeholder-grid}
\end{figure}

\subsection{Ma trận đánh giá mức độ tham gia}
Ma trận ở Bảng~\ref{tab:stakeholder-engagement} so sánh mức tham gia hiện tại (\textbf{C}) với mức mong muốn (\textbf{D}) của từng bên liên quan. """ + f"Có {n_gap}/{len(df)} bên cần được nâng mức tham gia; khoảng cách lớn nhất (từ hai bậc trở lên) thuộc về " + gap_txt + r""". Những khoảng cách này quyết định nơi dự án cần đầu tư công sức truyền thông nhiều nhất, và là cơ sở cho các hành động ở Bảng~\ref{tab:stakeholder-strategy} cũng như kế hoạch truyền thông (Mục~\ref{sec:communication}).

\begin{table}[htbp]
\centering
\caption{Ma trận đánh giá mức độ tham gia của các bên liên quan}
\label{tab:stakeholder-engagement}
{\small
\begin{tabular}{l l c c c c c}
\toprule
\textbf{ID} & \textbf{Bên liên quan} & \textbf{Không biết} & \textbf{Phản đối} & \textbf{Trung lập} & \textbf{Ủng hộ} & \textbf{Dẫn dắt} \\
\midrule""")
for _, r in df.iterrows():
    cells = []
    for lv in LEVELS:
        mark = ("C" if r["Hiện tại"] == lv else "") + ("D" if r["Mong muốn"] == lv else "")
        cells.append(mark.replace("CD", "C, D"))
    L.append(f'{r["ID"]} & {esc(r["Nhãn"])} & ' + " & ".join(cells) + r" \\")
L.append(r"""\bottomrule
\end{tabular}
}
\end{table}

\subsection{Chiến lược quản lý các bên liên quan}
Mỗi nhóm trên lưới có một chiến lược chung; với những bên có khoảng cách tham gia, dự án bổ sung hành động cụ thể nhằm đưa họ tới mức mong muốn, chẳng hạn mời Phòng Công tác Sinh viên đồng thiết kế quy trình can thiệp và ngưỡng cảnh báo, hay mời cố vấn học tập tham gia khảo sát và nghiệm thu người dùng ngay từ đầu.

{\small
\begin{longtable}{p{0.8cm} p{2.6cm} p{5.2cm} p{5.6cm}}
\caption{Chiến lược và hành động quản lý từng bên liên quan}\label{tab:stakeholder-strategy}\\
\toprule
\textbf{ID} & \textbf{Nhóm} & \textbf{Chiến lược chung} & \textbf{Hành động cụ thể} \\
\midrule
\endfirsthead
\toprule
\textbf{ID} & \textbf{Nhóm} & \textbf{Chiến lược chung} & \textbf{Hành động cụ thể} \\
\midrule
\endhead
\bottomrule
\endlastfoot""")
for _, r in df.iterrows():
    L.append(f'{r["ID"]} & {r["Nhóm"]} & {esc(r["Chiến lược"])} & {esc(r["Hành động"])} \\\\')
L.append(r"""\end{longtable}
}""")
(SEC / "stakeholder_register.tex").write_text("\n".join(L) + "\n", encoding="utf-8")
print(df.groupby("Nhóm")["ID"].apply(list).to_string())
print("Đã sinh:", SEC / "stakeholder_register.tex")
