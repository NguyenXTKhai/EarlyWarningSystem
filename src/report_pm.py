"""Sinh các mục LaTeX về WBS, lịch trình, ngân sách, EVM và phân tích tài chính.

Chạy SAU src/wbs.py và notebooks/03_pm_quant.ipynb:
    python src/report_pm.py
Đầu ra (bản sinh tự động, để đối chiếu):
    report/sections/_generated/schedule_cost.tex    (sec:wbs, sec:schedule, sec:cost, sec:finance)
    report/sections/_generated/monitoring_evm.tex   (sec:evm)
    outputs/figures/21_cost_baseline.png
Ảnh chụp MS Project (tùy chọn) đặt trong outputs/figures/ với tên ms_*.png; nếu chưa có, LaTeX hiện khung giữ chỗ.

Lưu ý: báo cáo dùng report/sections/schedule_cost.tex và monitoring_evm.tex. Văn bản trong script
đã đồng bộ với hai file đó (01/12/2026): với dữ liệu hiện tại, bản trong _generated/ giống hệt.
Script KHÔNG ghi đè hai file đó. Khi đổi dữ liệu nguồn: chạy lại script, kiểm tra bằng
    diff report/sections/_generated/schedule_cost.tex report/sections/schedule_cost.tex
rồi chép bản _generated/ sang report/sections/. Nếu sửa câu chữ trong báo cáo, sửa cả trong script.

Chạy trực tiếp python.exe của env (không qua conda activate) trên Windows có thể bị crash DLL
(0xc06d007f) khi vẽ hình; khi đó thêm <env>, <env>\Library\bin vào PATH hoặc chạy qua `conda run -n ews-pm`.
"""
import re
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
# Script chỉ ghi vào report/sections/_generated/ để không ghi đè bản trong báo cáo;
# văn bản đã đồng bộ nên hai bản giống hệt khi dữ liệu không đổi (xem docstring).
TAB, FIG, SEC = ROOT / "outputs" / "tables", ROOT / "outputs" / "figures", ROOT / "report" / "sections" / "_generated"
SEC.mkdir(parents=True, exist_ok=True)
XLSX = ROOT / "msproject" / "EWS_MSProject_Import.xlsx"
START = np.datetime64("2026-09-07")
read = lambda f, **k: pd.read_csv(TAB / f, encoding="utf-8-sig", **k)


def num(v, d=1):
    s = f"{v:,.{d}f}"
    return s.replace(",", "X").replace(".", "{,}").replace("X", ".")


def esc(s):
    s = str(s)
    for a, b in [("&", r"\&"), ("%", r"\%"), ("→", r"$\rightarrow$"), ("−", "$-$"), ("·", r"$\cdot$"),
                 ("≤", r"$\leq$"), ("≥", r"$\geq$"), ("–", "--")]:
        s = s.replace(a, b)
    return s


def end_date(d):
    return pd.Timestamp(np.busday_offset(START, max(int(np.ceil(d - 1e-9)), 1) - 1, roll="forward"))


def start_date(d):
    return pd.Timestamp(np.busday_offset(START, int(round(d)), roll="forward"))


# ------------------------------------------------------------------ dữ liệu
cpm = read("wbs_cpm.csv", dtype={"WBS": str})
pert = read("wbs_pert.csv", dtype={"WBS": str})
asg = read("wbs_assignments.csv", dtype={"WBS": str})
xt = pd.read_excel(XLSX, sheet_name="Tasks", dtype={"WBS": str})
xr = pd.read_excel(XLSX, sheet_name="Resources")
evm = read("03_evm_status.csv")
wk = read("03_evm_weekly.csv")
crash = read("03_crash_plan.csv", dtype={"WBS": str})
cf = read("03_npv_cashflow.csv")
tor = read("03_npv_tornado.csv")
summ = read("03_summary.csv").set_index("Chỉ tiêu")["Kết quả"]
status = read("03_msproject_status_1311.csv", dtype={"WBS": str})

T = cpm.merge(pert[["WBS", "O", "M", "P", "PERT (O+4M+P)/6", "SD (P-O)/6"]], on="WBS").rename(
    columns={"PERT (O+4M+P)/6": "te", "SD (P-O)/6": "sd"})
T["Labor"] = T.WBS.map(asg.groupby("WBS")["Cost"].sum()).fillna(0)
T["Fixed"] = T.WBS.map(xt.set_index("WBS")["Fixed Cost"]).fillna(0)
T["Cost"] = T.Labor + T.Fixed
T["Phase"] = T.WBS.str.split(".").str[0]
PHASE = xt[xt["Outline Level"] == 1].set_index("WBS")["Name"]
BAC = T.Cost.sum()
CONT, BUDGET = 124.44e6, 900e6


def pv(t):
    f = np.where(T.Dur > 0, np.clip((t - T.ES) / T.Dur.where(T.Dur > 0, 1), 0, 1), (t >= T.ES).astype(float))
    return float((T.Cost * f).sum())


# ------------------------------------------------------------------ hình đường cơ sở chi phí
C = dict(blue="#2a78d6", ink="#0b0b0b", ink2="#52514e", muted="#898781", grid="#e1e0d9", surface="#fcfcfb")
plt.rcParams.update({"font.size": 10, "figure.facecolor": C["surface"], "axes.facecolor": C["surface"],
                     "savefig.facecolor": C["surface"], "axes.edgecolor": "#c3c2b7",
                     "xtick.color": C["ink2"], "ytick.color": C["ink2"], "axes.labelcolor": C["ink2"]})
weeks = np.arange(1, 17)
cum = np.array([pv(5 * w) for w in weeks]) / 1e6
inc = np.diff(np.r_[0, cum])
fig, (a1, a2) = plt.subplots(2, 1, figsize=(9.5, 6.4), sharex=True, gridspec_kw={"height_ratios": [1, 1.4]})
a1.bar(weeks, inc, color=C["blue"], width=0.7)
for w, v in zip(weeks, inc):
    a1.text(w, v + 1.5, f"{v:.0f}", ha="center", fontsize=8, color=C["ink2"])
a1.set_ylabel("Chi phí trong tuần\n(triệu VND)")
a1.set_title("Đường cơ sở chi phí (cost baseline) theo tuần", loc="left", fontweight="bold")
a2.plot(weeks, cum, color=C["blue"], lw=2, marker="o", ms=5, mec=C["surface"], mew=1.5)
for y, lab, ls in [(BAC / 1e6, f"BAC {num(BAC / 1e6)}", "-"), (BUDGET / 1e6, "Ngân sách 900 (gồm dự phòng 124,4)", ":")]:
    a2.axhline(y, color=C["muted"], lw=1, ls=ls)
    a2.text(0.6, y + 12, lab.replace("{,}", ","), color=C["ink2"], fontsize=9)
a2.set_ylabel("Lũy kế (triệu VND)"); a2.set_ylim(0, 1000)
a2.set_xticks(weeks, [f"T{w}\n{end_date(5 * w):%d/%m}" for w in weeks], fontsize=8)
for a in (a1, a2):
    a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", color=C["grid"], lw=0.7); a.set_axisbelow(True)
fig.tight_layout(); fig.savefig(FIG / "21_cost_baseline.png", dpi=200)


# ------------------------------------------------------------------ LaTeX
# Văn bản dưới đây đồng bộ với bản đã chỉnh tay trong report/sections/ (01/12/2026):
# chạy script phải ra đúng nội dung hai file schedule_cost.tex và monitoring_evm.tex.
plain = lambda v, d=1: num(v, d).replace("{,}", ",")          # số dùng dấu phẩy thường (trong bảng tabularx)
NT = (T.Dur > 0).sum()
FINISH = T.EF.max()
PEAK_W = int(np.argmax(inc)) + 1                               # tuần có chi tiêu lớn nhất
PH_COST = T.groupby("Phase").Cost.sum()
TOP_PH = PH_COST.idxmax()

S = [r"""% =====================================================================
% WBS – LỊCH TRÌNH – NGÂN SÁCH – EVM – TÀI CHÍNH
% Sinh tự động bởi src/report_pm.py (không sửa tay)
% Gói cần có: booktabs, longtable, array, graphicx, amsmath, xcolor
% Ảnh MS Project: lưu vào outputs/figures/ms_*.png (đường dẫn tính từ thư mục report/)
% =====================================================================
\providecommand{\msfig}[3][\textwidth]{%
  \IfFileExists{../outputs/figures/#2}{\includegraphics[width=#1]{#2}}%
  {\fbox{\parbox{0.9\textwidth}{\centering\vspace{1.5cm}\textit{[Chèn ảnh chụp MS Project: #3 -- lưu thành outputs/figures/\detokenize{#2}]}\vspace{1.5cm}}}}}

\section{Cấu trúc phân rã công việc (WBS)}
\label{sec:wbs}
WBS là nền tảng của mọi kế hoạch còn lại, vì lịch trình, nguồn lực và chi phí đều được lập trên các công việc của WBS. WBS của dự án được phân rã theo các giai đoạn của vòng đời dự án, mỗi giai đoạn kết thúc bằng một sản phẩm bàn giao và một mốc phê duyệt, gồm 10 gói cấp 1, """ +
     f"{NT} công việc và {(T.Dur == 0).sum()} mốc" + r""" (Hình~\ref{fig:wbs}). Riêng gói 10 \textit{Quản lý dự án} là công việc dạng \textit{Level of Effort} (LoE), kéo dài liên tục từ mốc M1 đến khi Go-live. Các công việc ở mức thấp nhất đều dài từ 1 đến 10 ngày làm việc, có người chịu trách nhiệm và sản phẩm đầu ra rõ ràng: đủ nhỏ để ước lượng và theo dõi nhưng không quá vụn, đúng với quy tắc phân rã 8/80.

\begin{figure}[H]
\centering
\includegraphics[width=\textwidth]{14_wbs_tree.png}
\caption{Cấu trúc phân rã công việc của dự án EWS}
\label{fig:wbs}
\end{figure}

\section{Lịch trình dự án (Schedule)}
\label{sec:schedule}
\subsection{Ước lượng thời lượng và phương pháp đường găng}
Thời lượng của mỗi công việc được ước lượng theo ba điểm (lạc quan $O$, khả dĩ nhất $M$ và bi quan $P$) bằng đánh giá chuyên gia, cùng với người phụ trách vai trò tương ứng. Giá trị $M$ được đặt trước theo khối lượng công việc và số người tham gia; thông thường $O$ thấp hơn $M$ khoảng 25\% và $P$ cao hơn $M$ khoảng 50\%. Với """ +
     f"{((T.P - T.M) > (T.M - T.O))[T.Dur > 0].sum()}/{NT}" + r""" công việc, khoảng chênh về phía bi quan lớn hơn về phía lạc quan, chủ yếu là các công việc phụ thuộc vào chất lượng dữ liệu hoặc yếu tố bên ngoài, chẳng hạn công việc 4.2 \textit{Làm sạch và chuẩn hóa dữ liệu} có """ +
     "$O = {:.0f}$, $M = {:.0f}$, $P = {:.0f}$".format(*T.set_index("WBS").loc["4.2", ["O", "M", "P"]]) + r""" ngày; các công việc gần như chắc chắn như họp khởi động có $O = M = P$. Lịch cơ sở dùng giá trị $M$, còn giá trị kỳ vọng và độ lệch chuẩn theo PERT \cite{malcolm1959}
\[
t_e = \frac{O + 4M + P}{6}, \qquad \sigma = \frac{P - O}{6}
\]
được dùng cho phân tích rủi ro tiến độ (Mục~\ref{sec:risk}). Giá trị $P$ chỉ phản ánh biến động thông thường của công việc; những sự kiện bất thường như dữ liệu kém chất lượng hay nhà cung cấp chậm trễ được mô hình hóa riêng trong Sổ đăng ký rủi ro, để cùng một rủi ro không bị tính hai lần. Áp dụng phương pháp đường găng (CPM) với quan hệ hoàn thành để bắt đầu (FS) và lịch làm việc 5 ngày/tuần, 8 giờ/ngày, dự án kéo dài """ +
     f"{FINISH:.0f} ngày làm việc từ {start_date(0):%d/%m/%Y} đến {end_date(FINISH):%d/%m/%Y}, khớp với hạn trong Điều lệ dự án." + r"""



\begin{table}[H]
\centering
\caption{Tổng hợp lịch trình và chi phí theo gói công việc cấp 1}
\label{tab:phase-summary}

\small
\renewcommand{\arraystretch}{1.25}
\setlength{\tabcolsep}{4pt}

\begin{tabularx}{\textwidth}{
    >{\centering\arraybackslash}p{0.8cm}
    >{\raggedright\arraybackslash}X
    >{\centering\arraybackslash}p{0.85cm}
    >{\centering\arraybackslash}p{1.1cm}
    >{\centering\arraybackslash}p{1.1cm}
    >{\centering\arraybackslash}p{0.9cm}
    >{\raggedleft\arraybackslash}p{1.5cm}
}
\toprule
\textbf{WBS} &
\textbf{Gói công việc} &
\shortstack{\textbf{Số}\\\textbf{CV}} &
\textbf{Bắt đầu} &
\textbf{Kết thúc} &
\textbf{Ngày} &
\shortstack{\textbf{Chi phí}\\\textbf{(tr VNĐ)}} \\
\midrule
"""]
for ph, g in T.groupby("Phase", sort=False):
    es, ef = g.ES.min(), g.EF.max()
    S.append(f"{ph:<2} & {esc(PHASE[ph])} & {(g.Dur > 0).sum()} & {start_date(es):%d/%m} & {end_date(ef):%d/%m} & {f'{ef - es:.0f}':<2} & {plain(g.Cost.sum() / 1e6)} \\\\")
S.append("\n\\midrule")
S.append(f"& \\textbf{{Tổng}} & \\textbf{{{NT}}} & \\textbf{{{start_date(0):%d/%m}}} & \\textbf{{{end_date(FINISH):%d/%m}}} & \\textbf{{{FINISH:.0f}}} & \\textbf{{{plain(BAC / 1e6)}}} \\\\")
S.append(r"""\bottomrule
\end{tabularx}
\end{table}

{\small
\renewcommand{\arraystretch}{1.3}
\setlength{\tabcolsep}{4pt}
\setlength{\LTleft}{\fill}
\setlength{\LTright}{\fill}

\begin{longtable}{
    >{\centering\arraybackslash}p{0.9cm}
    >{\centering\arraybackslash}p{1.1cm}
    >{\raggedright\arraybackslash}p{7.5cm}
    >{\centering\arraybackslash}p{2.2cm}
    >{\centering\arraybackslash}p{0.8cm}
}

\caption{Các mốc chính của dự án}
\label{tab:milestones}\\

\toprule
\textbf{Mốc} &
\textbf{WBS} &
\textbf{Nội dung} &
\textbf{Ngày} &
\textbf{Tuần} \\
\midrule
\endfirsthead

\toprule
\textbf{Mốc} &
\textbf{WBS} &
\textbf{Nội dung} &
\textbf{Ngày} &
\textbf{Tuần} \\
\midrule
\endhead

\midrule

\endfoot

\bottomrule
\endlastfoot
""")
for r in T[T.Dur == 0].itertuples():
    code, name = r.Name.split(" – ", 1)
    S.append(f"{code} & {r.WBS} & {esc(name)}\n& {end_date(r.EF):%d/%m/%Y} & {int(np.ceil(r.EF / 5)) if r.EF else 1} \\\\\n")
crit = T[T.Critical & (T.Dur > 0)]
S.append(r"""\end{longtable}
}

\subsection{Đường găng}
""" + f"Đường găng của dự án gồm {len(crit)} công việc có thời gian dự trữ (float) bằng 0. " +
         "Chỉ một số ít công việc còn thời gian dự trữ: " +
         ", ".join(f"{w} ({s:.0f})" for w, s in T[~T.Critical & (T.Dur > 0) & (T.WBS != '10.1')][['WBS', 'Slack']].itertuples(index=False)) +
         r". Như vậy, ngoài nhánh thiết kế (3.x) và nhánh dashboard (6.1--6.2), hầu hết công việc nằm trên hoặc rất sát đường găng, nên chỉ cần một công việc găng trễ là cả dự án trễ theo. Đặc điểm này khiến việc theo dõi các công việc găng trở thành trọng tâm của kiểm soát tiến độ (Mục~\ref{sec:evm}). Bảng~\ref{tab:pert-cpm} trình bày đầy đủ ước lượng ba điểm và kết quả phân tích CPM của từng công việc."
         + r"""

\begin{figure}[htbp]
\centering
\msfig{ms_gantt_critical.png}{Gantt Chart, bật Format > Critical Tasks}
\caption{Biểu đồ Gantt và đường găng trên Microsoft Project}
\label{fig:ms-gantt}
\end{figure}

{\footnotesize
\begin{longtable}{c p{6.4cm} c c c c c c c c}
\caption{Ước lượng 3 điểm (ngày làm việc) và kết quả CPM}\label{tab:pert-cpm}\\
\toprule
\textbf{WBS} & \textbf{Công việc} & \textbf{O} & \textbf{M} & \textbf{P} & $t_e$ & $\sigma$ & \textbf{ES} & \textbf{EF} & \textbf{Float} \\
\midrule
\endfirsthead
\toprule
\textbf{WBS} & \textbf{Công việc} & \textbf{O} & \textbf{M} & \textbf{P} & $t_e$ & $\sigma$ & \textbf{ES} & \textbf{EF} & \textbf{Float} \\
\midrule
\endhead
\bottomrule
\multicolumn{10}{l}{Công việc găng được in đậm. ES, EF tính theo ngày làm việc kể từ 07/09/2026; LoE: Level of Effort.}\\
\endlastfoot""")
for r in T[T.Dur > 0].itertuples():
    nm = esc(r.Name) + (" (LoE)" if r.WBS == "10.1" else "")
    w = f"\\textbf{{{r.WBS}}}" if r.Critical else r.WBS
    S.append(f"{w} & {nm} & {r.O:.0f} & {r.M:.0f} & {r.P:.0f} & {num(r.te, 2)} & {num(r.sd, 2)} & {r.ES:.0f} & {r.EF:.0f} & {r.Slack:.0f} \\\\")
S.append(r"""\end{longtable}
}

\subsection{Phân bổ và cân bằng nguồn lực}
Đội dự án gồm 7 vai trò, mỗi vai trò do một người đảm nhận (Max Units 100\%); Nhà tài trợ tham gia các buổi phê duyệt nhưng không tính chi phí. Khi kiểm tra tải theo từng ngày, lịch ban đầu bị quá tải ở PM (có ngày tới 265\%), BA, Data Engineer, Data Scientist và Lập trình viên. Lịch cơ sở được cân bằng bằng ba cách: giảm mức phân bổ ở các công việc không găng, chuyển bớt công việc nghiệp vụ sang Chuyên viên CTSV, và điều chỉnh quan hệ phụ thuộc (chẳng hạn 2.7 bắt đầu sau 2.2, 6.1 bắt đầu sau 3.3 và 4.5), trong khi vẫn giữ nguyên ngày kết thúc. Sau khi cân bằng, không còn vai trò nào bị phân bổ quá 100\% trong bất kỳ ngày nào; điều này cũng được xác nhận trên Resource Graph của Microsoft Project.

\begin{figure}[htbp]
\centering
\msfig[0.95\textwidth]{ms_resource_graph.png}{View > Resource Graph, chọn một vai trò, ví dụ Data Engineer}
\caption{Biểu đồ tải nguồn lực (số giờ làm việc theo tháng của quản lý dự án) trên Microsoft Project}
\label{fig:ms-resource}
\end{figure}

\section{Ngân sách và đường cơ sở chi phí (Cost baseline)}
\label{sec:cost}
\subsection{Ước tính chi phí}
Chi phí được ước tính từ dưới lên (bottom-up), bắt đầu từ từng công việc trong WBS. Chi phí nhân sự bằng số giờ công nhân với đơn giá đầy đủ (fully-loaded rate), tức đã gồm lương, bảo hiểm, phúc lợi và chi phí quản lý chung. Chi phí cố định gồm hạ tầng máy chủ (6.1), đào tạo (7.5), truyền thông Go-live (8.3) và công cụ quản lý dự án (10.1).

{\small
\renewcommand{\arraystretch}{1.35}
\setlength{\tabcolsep}{3.5pt}
\setlength{\LTleft}{\fill}
\setlength{\LTright}{\fill}

\begin{longtable}{
    >{\raggedright\arraybackslash}p{6.7cm}
    >{\centering\arraybackslash}p{1.4cm}
    >{\centering\arraybackslash}p{1.6cm}
    >{\centering\arraybackslash}p{1.25cm}
    >{\raggedleft\arraybackslash}p{1.5cm}
    >{\raggedleft\arraybackslash}p{1.3cm}
}

\caption{Đơn giá, khối lượng và chi phí nhân sự theo vai trò}
\label{tab:resource-cost}\\

\toprule
\textbf{Vai trò / Khoản mục} &
\textbf{Nhóm} &
\shortstack{\textbf{Đơn giá}\\\textbf{(nghìn}\\\textbf{VNĐ/giờ)}} &
\shortstack{\textbf{Giờ}\\\textbf{công}} &
\shortstack{\textbf{Chi phí}\\\textbf{(tr VNĐ)}} &
\shortstack{\textbf{Tỷ}\\\textbf{trọng}} \\
\midrule
\endfirsthead

\midrule
\endhead

\midrule
\endfoot

\bottomrule
\endlastfoot
""")
rc = asg.groupby("Resource")[["Work_h", "Cost"]].sum()
for r in xr.itertuples():
    if r.Name not in rc.index: continue
    w, c = rc.loc[r.Name]
    S.append(f"{esc(r.Name)} & {esc(r.Group)} & {num(r._6 / 1e3, 0)} & {num(w, 0)} & {num(c / 1e6)} & {num(100 * c / BAC)}\\% \\\\")
S.append("\n\\midrule")
S.append(f"\\textbf{{Tổng nhân sự}} & & & {num(rc.Work_h.sum(), 0)} & \\textbf{{{num(rc.Cost.sum() / 1e6)}}} & {num(100 * rc.Cost.sum() / BAC)}\\% \\\\")
S.append("\n\\midrule\n")
for w, c in T[T.Fixed > 0][["WBS", "Fixed"]].itertuples(index=False):
    S.append("\\multicolumn{2}{>{\\raggedright\\arraybackslash}p{8.1cm}}{\n"
             f"    Chi phí cố định -- {w} {esc(T.set_index('WBS').Name[w])}\n"
             f"}} & & & {num(c / 1e6)} & {num(100 * c / BAC)}\\% \\\\\n")
S.append("\\midrule")
S.append(f"\\textbf{{Cost baseline (BAC)}} & & & & \\textbf{{{num(BAC / 1e6, 2)}}} & \\textbf{{100\\%}} \\\\")
S.append(r"""
\end{longtable}
}

\subsection{Cấu trúc ngân sách}
Ngân sách được duyệt gồm hai phần: đường cơ sở chi phí và dự phòng rủi ro (contingency reserve) dành cho các rủi ro đã nhận diện. Khoản dự phòng quản lý (management reserve) cho những rủi ro chưa biết do Nhà trường giữ và không nằm trong ngân sách dự án. Mức dự phòng """ +
         f"{num(CONT / 1e6)} triệu VNĐ ($\\approx${num(100 * CONT / BAC, 0)}\\% BAC)" +
         r""" được kiểm chứng bằng mô phỏng Monte Carlo, tương đương mức tin cậy """ + esc(summ["Mức tin cậy của ngân sách 900 tr"]) + r""" (Mục~\ref{sec:risk}).

\begin{table}[htbp]
\centering
\caption{Cấu trúc ngân sách dự án}
\label{tab:budget}
{\small
\begin{tabular}{l r r}
\toprule
\textbf{Thành phần} & \textbf{Triệu VNĐ} & \textbf{Tỷ trọng} \\
\midrule
""" + "\n".join([
    f"Chi phí nhân sự & {num(T.Labor.sum() / 1e6, 2)} & {num(100 * T.Labor.sum() / BUDGET)}\\% \\\\",
    f"Chi phí cố định & {num(T.Fixed.sum() / 1e6, 2)} & {num(100 * T.Fixed.sum() / BUDGET)}\\% \\\\",
    f"\\textbf{{Đường cơ sở chi phí (BAC)}} & \\textbf{{{num(BAC / 1e6, 2)}}} & {num(100 * BAC / BUDGET)}\\% \\\\",
    f"Dự phòng rủi ro (contingency) & {num(CONT / 1e6, 2)} & {num(100 * CONT / BUDGET)}\\% \\\\",
    r"\midrule",
    f"\\textbf{{Tổng ngân sách được duyệt}} & \\textbf{{{num(BUDGET / 1e6, 2)}}} & 100\\% \\\\"]) + r"""
\bottomrule
\end{tabular}}
\end{table}


\subsection{Đường cơ sở chi phí theo thời gian và nhu cầu giải ngân}
Chi phí của mỗi công việc được phân bổ đều theo thời lượng, giống cách Microsoft Project phân bổ với work contour \textit{flat} và fixed cost accrual \textit{prorated}; cộng dồn theo thời gian, ta được đường cong S ở Hình~\ref{fig:cost-baseline}. Chi tiêu tăng vọt ở tuần """ + f"{PEAK_W}" + r""", chủ yếu do khoản mua sắm hạ tầng của công việc 6.1. Từ đường cơ sở này, ta có Bảng~\ref{tab:funding} tổng hợp nhu cầu giải ngân theo tháng để Phòng Kế hoạch -- Tài chính chủ động bố trí nguồn tiền.

\begin{figure}[H]
\centering
\includegraphics[width=0.95\textwidth]{21_cost_baseline.png}
\caption{Đường cơ sở chi phí theo tuần và lũy kế}
\label{fig:cost-baseline}
\end{figure}

\begin{table}[H]
\centering
\caption{Nhu cầu giải ngân theo tháng (theo đường cơ sở)}
\label{tab:funding}
{\small
\begin{tabular}{l r r r}
\toprule
\textbf{Tháng} & \textbf{Trong tháng (tr VNĐ)} & \textbf{Lũy kế (tr VNĐ)} & \textbf{\% BAC} \\
\midrule""")
prev = 0
for lab, d in [("09/2026", "2026-10-01"), ("10/2026", "2026-11-01"), ("11/2026", "2026-12-01"), ("12/2026", "2026-12-26")]:
    t = float(np.busday_count(START, np.datetime64(d)))
    v = pv(t)
    S.append(f"{lab} & {num((v - prev) / 1e6)} & {num(v / 1e6)} & {num(100 * v / BAC)}\\% \\\\")
    prev = v
S.append(r"""\bottomrule
\end{tabular}}
\end{table}

Báo cáo Cash Flow của Microsoft Project (Hình~\ref{fig:ms-cashflow}) cho cùng phân bổ chi phí theo tuần, kể cả đỉnh """ +
         f"{plain(inc.max())} triệu VNĐ ở tuần {PEAK_W}, và cùng tổng Baseline Cost {plain(BAC / 1e6, 2)} triệu VNĐ" +
         r""", xác nhận đường cơ sở ở Hình~\ref{fig:cost-baseline}. Bảng bên dưới biểu đồ cho thấy gói """ +
         f"{esc(PHASE[TOP_PH])} chiếm phần chi phí lớn nhất ({plain(PH_COST[TOP_PH] / 1e6, 2)} triệu VNĐ, gồm khoản {T.set_index('WBS').Fixed['6.1'] / 1e6:.0f} triệu VNĐ" +
         r""" mua sắm hạ tầng của công việc 6.1). Các cột ACWP, BCWP, BCWS là tên gọi cũ của AC, EV, PV; ở thời điểm vừa lưu đường cơ sở, AC và EV đều bằng 0, và báo cáo này được dùng lại để so sánh chi phí thực tế với đường cơ sở trong quá trình theo dõi (Mục~\ref{sec:evm}).

\begin{figure}[H]
\centering
\msfig[\textwidth]{ms_cash_flow.png}{Report > Costs > Cash Flow, timescale theo tuần}
\caption{Báo cáo Cash Flow trên Microsoft Project}
\label{fig:ms-cashflow}
\end{figure}
""")

# ------------------------------------------------------------------ tài chính
fin = esc(summ["NPV 5 năm / IRR / B/C"]).split(" / ")
pb, be = esc(summ["Hoàn vốn có chiết khấu / tỷ lệ thành công hòa vốn"]).split(" / ")
vnf = lambda s: re.sub(r"(\d)\.(\d)", r"\1{,}\2", s.replace(",", "."))
S.append(r"""\section{Phân tích lợi ích -- chi phí của dự án}
\label{sec:finance}
Lợi ích tài chính của hệ thống đến từ học phí mà Nhà trường tiếp tục thu được từ những sinh viên được giữ lại nhờ can thiệp sớm. Giả sử với mỗi khóa tuyển sinh 1.000 sinh viên, tỷ lệ bỏ học 32,1\%, Recall của mô hình T1 là 0,824 và giả định tỷ lệ can thiệp thành công là 25\%, khi đó mỗi khóa giữ lại được khoảng 66 sinh viên, mỗi sinh viên sẽ đóng thêm 25 triệu VNĐ/năm trong 3 năm còn lại. Về chi phí, ngoài khoản đầu tư ban đầu 900 triệu VNĐ còn có chi phí can thiệp 3 triệu VNĐ cho mỗi sinh viên bị cảnh báo (khoảng 36\% mỗi khóa) và chi phí vận hành 150 triệu VNĐ/năm; năm đầu tiên giả định hệ thống mới được áp dụng 60\%. Để thận trọng, phân tích chỉ tính 5 năm vận hành, bỏ qua lợi ích sau năm thứ 5 và dùng suất chiết khấu 10\%.

\begin{table}[htbp]
\centering
\caption{Dòng tiền của dự án (triệu VNĐ)}
\label{tab:cashflow}
{\small
\begin{tabular}{c r r r c r r}
\toprule
\textbf{Năm} & \textbf{Lợi ích} & \textbf{Chi phí} & \textbf{Ròng} & \textbf{Chiết khấu} & \textbf{PV ròng} & \textbf{PV lũy kế} \\
\midrule""")
for r in cf.itertuples(index=False):
    S.append(f"{r[0]} & {num(r[1])} & {num(r[2])} & {num(r[3])} & {num(r[4], 3)} & {num(r[5])} & {num(r[6])} \\\\")
S.append(r"""\bottomrule
\end{tabular}}
\end{table}

""" + f"Kết quả cho thấy dự án đáng đầu tư: NPV đạt {num(cf.iloc[-1, 6], 0)} triệu VNĐ, tỷ suất hoàn vốn nội bộ IRR đạt {fin[1]}, tỷ số lợi ích/chi phí (B/C) đạt {vnf(fin[2])} và thời gian hoàn vốn có chiết khấu {vnf(pb)}. Phân tích độ nhạy (Hình~\\ref{{fig:npv-tornado}}) cho thấy tỷ lệ can thiệp thành công là biến quyết định: NPV chỉ âm khi tỷ lệ này xuống dưới {vnf(be)}, thấp hơn nhiều so với giả định 25\\%. Do đó, giá trị của hệ thống phụ thuộc vào chất lượng can thiệp nhiều hơn là độ chính xác của mô hình; vì vậy mục tiêu lợi ích O5 trong Điều lệ (giảm 5 điểm phần trăm tỷ lệ bỏ học) cần được đo bằng thiết kế đánh giá có nhóm đối chứng ngay trong năm vận hành đầu tiên.\n" + r"""
\begin{figure}[H]
\centering
\includegraphics[width=0.75\textwidth]{19_npv_tornado.png}
\caption{Phân tích độ nhạy NPV theo các giả định chính}
\label{fig:npv-tornado}
\end{figure}
""")

# ------------------------------------------------------------------ EVM (Chương 4)
E = [r"""% EVM tại ngày báo cáo -- sinh tự động bởi src/report_pm.py (không sửa tay)
\section{Theo dõi và kiểm soát dự án bằng EVM}
\label{sec:evm}
\subsection{Tình hình tại ngày báo cáo 13/11/2026}
Tiến độ thực tế được cập nhật vào một bản sao của file Microsoft Project (\texttt{EWSProject\_Status\_1311.mpp}) với ngày báo cáo (status date) 13/11/2026, tức cuối tuần 10. Trong 10 tuần đầu, ba rủi ro đã xảy ra: R01 khiến công việc 4.2 \textit{Làm sạch dữ liệu} kéo dài từ 4 lên 7 ngày, R03 khiến công việc 5.2 kéo dài thêm 1 ngày, còn R05 làm công việc 6.1 \textit{Hạ tầng} trễ 1 ngày và phát sinh thêm 12 triệu VNĐ. Vì 4.2 và 5.2 nằm trên đường găng, mốc M2 trễ 3 ngày và mốc M3 trễ 4 ngày làm việc. Cũng đến ngày báo cáo, công việc 6.3 \textit{Phát triển API} mới bắt đầu và đạt 20\%.
"""]
inprog = status[(status.PctComplete > 0) & (status.PctComplete < 100)]
done = status[status.PctComplete == 100]
E.append(f"Tính đến ngày báo cáo, {len(done)} công việc và mốc đã hoàn thành, {len(inprog)} công việc đang thực hiện (" +
         ", ".join(f"{w} đạt {p}\\%" for w, p in zip(inprog.WBS, inprog.PctComplete)) + "). Bảng~\\ref{tab:evm} tổng hợp các chỉ số EVM. Các chỉ số này được tính độc lập bằng notebook và khớp tuyệt đối với giá trị BCWS, BCWP, ACWP do Microsoft Project tính.\n")
E.append(r"""
{\small
\renewcommand{\arraystretch}{1.25}
\setlength{\tabcolsep}{4pt}
\setlength{\LTleft}{\fill}
\setlength{\LTright}{\fill}

\begin{longtable}{
    >{\raggedright\arraybackslash}p{4.2cm}
    >{\centering\arraybackslash}p{2.1cm}
    >{\raggedright\arraybackslash}p{8.0cm}
}

\caption{Chỉ số quản lý giá trị thu được tại ngày 13/11/2026}
\label{tab:evm}\\

\toprule
\textbf{Chỉ số} & \textbf{Giá trị} & \textbf{Diễn giải} \\
\midrule
\endfirsthead


\toprule
\textbf{Chỉ số} & \textbf{Giá trị} & \textbf{Diễn giải} \\
\midrule
\endhead

\midrule

\endfoot

\bottomrule
\endlastfoot
""")
# Diễn giải đã chỉnh câu chữ trong báo cáo (thay cho cột Diễn giải của 03_evm_status.csv)
NOTE = {"PV (BCWS)": "Giá trị theo kế hoạch đến ngày 13/11",
        "SV = EV − PV": "$< 0$: chậm tiến độ", "CV = EV − AC": "$< 0$: vượt chi phí",
        "BAC": "Ngân sách khi hoàn thành", "EAC = BAC/CPI": "CPI giữ nguyên",
        "EAC = AC + (BAC − EV)/(CPI·SPI)": "Cả chi phí và tiến độ đều bị ảnh hưởng"}
for name, v, note in evm.itertuples(index=False):
    # chỉ số tỷ lệ (SPI, CPI, TCPI, IEAC theo ngày) lấy 3 chữ số; tiền (kể cả EAC) lấy 1 chữ số
    d = 3 if ("EAC =" not in name and any(k in name for k in ("SPI", "CPI", "TCPI"))) else 1
    val = num(v, d) + ("" if d == 3 or "(ngày)" in name else " tr")
    note = NOTE.get(name, esc(note) if isinstance(note, str) else "")
    E.append(f"{esc(name)} & {val} & {note} \\\\" if note else f"{esc(name)} & {val} & \\\\")
g = {k: v for k, v in zip(evm.iloc[:, 0], evm.iloc[:, 1])}
gn = {k: v for k, v in zip(evm.iloc[:, 0], evm.iloc[:, 2])}
ES_t, EV_, AT = g["Earned Schedule ES(t) (ngày)"], g["EV (BCWP)"], 50
C = int(ES_t)
pc, pc1 = round(pv(C) / 1e6, 1), round(pv(C + 1) / 1e6, 1)
E.append(r"""
\end{longtable}
}

Ba chỉ số ES(t), SPI(t) và IEAC(t) trong Bảng~\ref{tab:evm} được tính theo phương pháp Earned Schedule \cite{lipke2003}, đo độ lệch tiến độ bằng thời gian thay vì bằng tiền. Thay vì so EV với PV tại cùng một ngày, phương pháp này tìm ngày mà đường PV đạt đúng giá trị EV hiện tại. """ +
    f"Với EV bằng {num(EV_)} triệu VNĐ, nằm giữa PV của ngày làm việc thứ {C} ({num(pc)} triệu VNĐ) và thứ {C + 1} ({num(pc1)} triệu VNĐ), nội suy tuyến tính cho\n\\[\n"
    f"ES = C + \\frac{{EV - PV_C}}{{PV_{{C+1}} - PV_C}} = {C} + \\frac{{{num(EV_)} - {num(pc)}}}{{{num(pc1)} - {num(pc)}}} \\approx {num(ES_t, 2)} \\text{{ ngày}},\n\\]\n"
    f"nghĩa là khối lượng đã làm được đến ngày 13/11 lẽ ra phải xong vào khoảng ngày {gn['Earned Schedule ES(t) (ngày)'].split()[-1]} theo kế hoạch. "
    f"Với thời gian đã trôi qua $AT = {AT}$ ngày, độ lệch tiến độ là $SV(t) = ES - AT \\approx {num(ES_t - AT, 2)}$ ngày làm việc, hiệu suất tiến độ là $SPI(t) = ES/AT = {num(g['SPI(t) = ES/AT'], 3)}$; "
    f"nếu giữ tốc độ này, thời lượng dự báo là $IEAC(t) = SAC/SPI(t) = {FINISH:.0f}/{num(g['SPI(t) = ES/AT'], 3)} \\approx {num(g['IEAC(t) = SAC/SPI(t) (ngày)'], 1)}$ ngày, tức dự án kết thúc ngày {gn['IEAC(t) = SAC/SPI(t) (ngày)'].split()[-1]}. " +
    r"""Khác với SPI truyền thống, vốn luôn quay về 1 khi dự án hoàn thành vì lúc đó $EV = PV = BAC$, SPI(t) vẫn phản ánh độ trễ cho đến cuối dự án vì AT tiếp tục tăng. Tuy vậy, Earned Schedule chỉ xét tiến độ tổng thể và không phân biệt công việc găng, nên báo cáo dùng thêm dự báo bằng mạng CPM để đối chiếu. Microsoft Project không tính các chỉ số Earned Schedule; chúng được tính bằng notebook.

\begin{figure}[htbp]
\centering
\includegraphics[width=\textwidth]{18_evm_scurve.png}
\caption{Đường cong S: PV, EV, AC và dự báo EAC tại ngày báo cáo}
\label{fig:evm-scurve}
\end{figure}

\begin{table}[H]
\centering
\caption{Diễn biến chỉ số EVM theo tuần}
\label{tab:evm-weekly}
{\small
\begin{tabular}{c c r r r c c}
\toprule
\textbf{Tuần} & \textbf{Ngày} & \textbf{PV (tr)} & \textbf{EV (tr)} & \textbf{AC (tr)} & \textbf{SPI} & \textbf{CPI} \\
\midrule""")
for r in wk[(wk["Tuần"] >= 1) & wk["EV (tr)"].notna()].itertuples(index=False):
    E.append(f"{r[0]} & {r[1]} & {num(r[2])} & {num(r[3])} & {num(r[4])} & {num(r[5], 3)} & {num(r[6], 3)} \\\\")
g = {k: v for k, v in zip(evm.iloc[:, 0], evm.iloc[:, 1])}
fc_cpm, fc_es = esc(summ['Dự báo kết thúc (CPM / Earned Schedule)']).split(' / ')
E.append(r"""\bottomrule
\end{tabular}}
\end{table}

\subsection{Phân tích}
\begin{itemize}
""" +
    f"  \\item \\textbf{{Tiến độ:}} SPI đạt {num(g['SPI = EV/PV'], 3)} và SV là {num(g['SV = EV − PV'])} triệu VNĐ, nghĩa là dự án đang chậm so với kế hoạch. Theo Earned Schedule, khối lượng đã hoàn thành chỉ tương đương với kế hoạch của ngày làm việc thứ {num(g['Earned Schedule ES(t) (ngày)'], 1)}, trong khi đã trôi qua 50 ngày (SPI(t) bằng {num(g['SPI(t) = ES/AT'], 3)}); từ đó dự báo dự án kết thúc ngày {fc_es}, nhất quán với dự báo theo mạng CPM ({fc_cpm}). SPI theo tuần giảm mạnh ở tuần 6, khi công việc 4.2 bị trễ, rồi hồi phục dần; tuy nhiên phần trễ trên đường găng không tự mất đi. Đó là lý do SPI(t) phản ánh tiến độ đúng hơn SPI truyền thống ở giai đoạn sau của dự án.\n  \n"
    f"  \\item \\textbf{{Chi phí:}} CPI đạt {num(g['CPI = EV/AC'], 3)} và CV là {num(g['CV = EV − AC'])} triệu VNĐ, do phải làm thêm ngày công ở các công việc 4.2, 5.2 và giá hạ tầng tăng. Nếu hiệu suất chi phí giữ nguyên đến cuối dự án, EAC là {num(g['EAC = BAC/CPI'])} triệu VNĐ (VAC {num(g['VAC = BAC − EAC'])} triệu VNĐ); nếu coi sai lệch chỉ là đột xuất, EAC là {num(g['EAC = AC + (BAC − EV)'])} triệu VNĐ. Trong cả hai kịch bản, tổng chi phí vẫn nằm trong ngân sách 900 triệu VNĐ.\n  \n"
    f"  \\item \\textbf{{Hiệu suất cần đạt:}} TCPI tính theo BAC là {num(g['TCPI (BAC)'], 3)}, nghĩa là muốn hoàn thành đúng BAC thì phần việc còn lại phải đạt hiệu suất chi phí {num(g['TCPI (BAC)'], 3)}, cao hơn ngưỡng 1,1 thường được coi là còn khả thi. Vì vậy, dự án nên được quản lý theo EAC thay vì cố giữ BAC ban đầu.\n"
    "\\end{itemize}\n")
wkv = wk[(wk["Tuần"] >= 1) & wk["EV (tr)"].notna()]
sv_w = wkv["EV (tr)"] - wkv["PV (tr)"]
cv_w = wkv["EV (tr)"] - wkv["AC (tr)"]
E.append(f"Báo cáo Earned Value của Microsoft Project (Hình~\\ref{{fig:ms-evm}}) được lập trên file cập nhật tiến độ và cho cùng kết quả với notebook: "
         f"ACWP = {num(g['AC (ACWP)'], 2)} triệu VNĐ, BCWP = {num(g['EV (BCWP)'])} triệu VNĐ và EAC = {num(g['EAC = BAC/CPI'])} triệu VNĐ (tính theo BAC/CPI). "
         "Ba biểu đồ lần lượt biểu diễn PV, EV, AC, độ lệch CV, SV, và các chỉ số SPI, CPI theo tuần. "
         f"SV giảm sâu nhất, khoảng ${sv_w.min():.0f}$ triệu VNĐ, ở tuần {wkv['Tuần'][sv_w.idxmin()]} khi công việc 4.2 bị trễ, rồi thu hẹp dần; "
         f"trong khi đó CV giảm dần tới khoảng ${cv_w.min():.0f}$ triệu VNĐ và không hồi phục. "
         "Như vậy, phần chậm tiến độ còn có thể bù lại, còn phần chi phí vượt là khoản đã mất. "
         "Các đường rơi về 0 sau ngày 13/11 không phản ánh chỉ số giảm mà do Microsoft Project không tính giá trị thu được sau ngày báo cáo.\n\n")
E.append(r"""\begin{figure}[H]
\centering
\msfig[\textwidth]{ms_evm_report.png}{Report > Costs > Earned Value Report trên file EWSProject\_Status\_1311.mpp}
\caption{Báo cáo Earned Value đến ngày 13/11/2026 trên Microsoft Project}
\label{fig:ms-evm}
\end{figure}

\subsection{Hành động khắc phục: rút ngắn tiến độ (crashing)}
Cả hai mốc cuối đều không thể dời: M6 Go-live (18/12/2026) là mục tiêu O1 trong Điều lệ, còn M7 (25/12/2026) gắn với kế hoạch năm học (Mục~\ref{sec:risk}). Vì vậy dự án chọn cách rút ngắn (crashing) các công việc găng chưa thực hiện. Phương án được xây dựng theo từng bước: mỗi bước chọn, trong các công việc găng nằm trước Go-live, công việc có chi phí rút ngắn một ngày thấp nhất, rồi tính lại mạng CPM, vì sau khi rút ngắn, đường găng có thể chuyển sang một nhánh khác.

\begin{table}[htbp]
\centering
\caption{Kế hoạch rút ngắn tiến độ}
\label{tab:crash}

\small
\renewcommand{\arraystretch}{1.35}
\setlength{\tabcolsep}{5pt}

\begin{tabularx}{\textwidth}{
    >{\centering\arraybackslash}p{0.7cm}
    >{\centering\arraybackslash}p{0.9cm}
    >{\raggedright\arraybackslash}X
    >{\raggedright\arraybackslash}X
    >{\centering\arraybackslash}p{1.6cm}
    >{\centering\arraybackslash}p{1.85cm}
    >{\centering\arraybackslash}p{1.85cm}
}
\toprule
\textbf{Bước} &
\textbf{WBS} &
\textbf{Công việc} &
\textbf{Biện pháp} &
\shortstack{\textbf{Chi phí}\\\textbf{(tr VNĐ)}} &
\shortstack{\textbf{Go-live}\\\textbf{mới}} &
\shortstack{\textbf{Kết thúc}\\\textbf{mới}} \\
\midrule
""")
for r in crash.itertuples(index=False):
    E.append(f"{r[0]} & {r[1]} & {esc(r[2])}\n  & {esc(r[3]).replace('DEV', 'Dev')}\n  & {num(r[4])} & {r[5]} & {r[6]} \\\\\n")
cc, eac_rec = esc(summ["Chi phí rút ngắn để kịp 18/12 và 25/12 / EAC sau phục hồi"]).split(" / ")
E.append(r"\midrule")
E.append(f"\\multicolumn{{4}}{{r}}{{\\textbf{{Tổng chi phí rút ngắn}}}}\n& \\textbf{{{num(crash.iloc[:, 4].sum())}}} & & \\\\")
E.append(r"""
\bottomrule
\end{tabularx}
\end{table}

""")
crash["Phase"] = crash.iloc[:, 1].str.split(".").str[0]
pkg = crash.groupby("Phase").agg(cost=(crash.columns[4], "sum"))
pkg["base"] = T.groupby("Phase").Cost.sum().reindex(pkg.index) / 1e6
pkg["pct"] = 100 * pkg.cost / pkg.base
over = list(pkg[pkg.pct > 5].index)
over_txt = (f"gói {over[0]}" if len(over) == 1 else
            f"hai gói {over[0]} và {over[1]}" if len(over) == 2 else
            "các gói " + ", ".join(over[:-1]) + f" và {over[-1]}")
E.append(f"Với tổng chi phí {num(crash.iloc[:, 4].sum())} triệu VNĐ, phương án đưa Go-live về đúng 18/12/2026 và ngày hoàn thành về đúng 25/12/2026. Công việc 8.5 có chi phí rút ngắn thấp hơn (3{{,}}5 triệu VNĐ/ngày) nhưng không được chọn vì nằm sau Go-live: rút ngắn 8.5 chỉ kéo được ngày đóng dự án, còn Go-live vẫn trễ một ngày làm việc so với mục tiêu O1. Mức tăng chi phí theo từng gói lần lượt là "
         + ", ".join(f"gói {p} +{num(r.cost)} tr ({num(r.pct)}\\%)" for p, r in pkg.iterrows())
         + (f". Vì mức tăng ở {over_txt} vượt ngưỡng $\\pm 5\\%$ mà Điều lệ cho phép PM tự quyết, PM phải lập yêu cầu thay đổi (change request) trình Ban chỉ đạo phê duyệt trong báo cáo tình hình tuần 10, với nguồn chi lấy từ dự phòng rủi ro"
            if over else ". Các mức tăng nằm trong thẩm quyền $\\pm 5\\%$ của PM, nguồn chi từ dự phòng rủi ro")
         + f". Sau khi phục hồi, EAC là {vnf(eac_rec).replace(' tr', ' triệu VNĐ')} và dự phòng còn lại khoảng {num((BUDGET - BAC / g['CPI = EV/AC'] - crash.iloc[:, 4].sum() * 1e6) / 1e6)} triệu VNĐ để ứng phó các rủi ro còn mở (R04, R06, R07, R09, R10). Khi được phê duyệt, thay đổi sẽ được ghi vào nhật ký thay đổi và đường cơ sở tiến độ được cập nhật tương ứng.\n\n\n")

# Chương 3: WBS, lịch, chi phí, tài chính; Chương 4: EVM
for name, parts in [("schedule_cost.tex", S), ("monitoring_evm.tex", E)]:
    with open(SEC / name, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(parts) + ("\n" if name == "schedule_cost.tex" else ""))
old = SEC / "schedule_cost_evm.tex"
if old.exists(): old.unlink()
print("Đã sinh:", SEC / "schedule_cost.tex", "|", SEC / "monitoring_evm.tex", "|", FIG / "21_cost_baseline.png")
