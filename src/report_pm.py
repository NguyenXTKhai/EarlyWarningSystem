"""Sinh các mục LaTeX về WBS, lịch trình, ngân sách, EVM và phân tích tài chính.

Chạy SAU src/wbs.py và notebooks/03_pm_quant.ipynb:
    python src/report_pm.py
Đầu ra (bản sinh tự động, để đối chiếu):
    report/sections/_generated/schedule_cost.tex    (sec:wbs, sec:schedule, sec:cost, sec:finance)
    report/sections/_generated/monitoring_evm.tex   (sec:evm)
    outputs/figures/21_cost_baseline.png
Ảnh chụp MS Project (tùy chọn) đặt trong outputs/figures/ với tên ms_*.png; nếu chưa có, LaTeX hiện khung giữ chỗ.

Lưu ý: báo cáo dùng bản đã chỉnh tay report/sections/schedule_cost.tex và monitoring_evm.tex.
Script KHÔNG ghi đè hai file đó. Khi đổi dữ liệu nguồn: chạy lại script, so sánh bản trong
_generated/ với bản chỉnh tay, rồi chép phần số liệu thay đổi sang bản chỉnh tay.
"""
import re
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
# Bản .tex trong report/sections/ đã được chỉnh tay (đồng bộ từ dist ngày 26/11/2026).
# Script chỉ ghi bản sinh tự động vào report/sections/_generated/ để không ghi đè bản đã chỉnh;
# muốn cập nhật số liệu, so sánh hai bản rồi chép phần cần thiết sang file đã chỉnh.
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
L = [r"""% =====================================================================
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
     f"{(T.Dur > 0).sum()} công việc và {(T.Dur == 0).sum()} mốc" + r""" (Hình~\ref{fig:wbs}). Riêng gói 10 \textit{Quản lý dự án} là công việc dạng \textit{level of effort} (LoE), kéo dài liên tục từ M1 đến Go-live. Các công việc ở mức thấp nhất đều dài từ 1 đến 10 ngày làm việc, có người chịu trách nhiệm và sản phẩm đầu ra rõ ràng: đủ nhỏ để ước lượng và theo dõi nhưng không quá vụn, đúng với quy tắc 8/80. Toàn bộ WBS được lưu trong một nguồn dữ liệu duy nhất (\texttt{src/wbs.py}) rồi nhập vào Microsoft Project, nhờ đó số liệu trong báo cáo và trong file dự án luôn khớp nhau.

\begin{figure}[htbp]
\centering
\includegraphics[width=\textwidth]{14_wbs_tree.png}
\caption{Cấu trúc phân rã công việc của dự án EWS}
\label{fig:wbs}
\end{figure}

\section{Lịch trình dự án}
\label{sec:schedule}
\subsection{Ước lượng thời lượng và phương pháp đường găng}
Thời lượng của mỗi công việc được ước lượng theo ba điểm (lạc quan $O$, khả dĩ nhất $M$ và bi quan $P$) cùng với người phụ trách vai trò tương ứng. Lịch cơ sở dùng giá trị $M$, còn giá trị kỳ vọng và độ lệch chuẩn theo PERT
\[
t_e = \frac{O + 4M + P}{6}, \qquad \sigma = \frac{P - O}{6}
\]
được dùng cho phân tích rủi ro tiến độ (Mục~\ref{sec:risk}). Giá trị $P$ chỉ phản ánh biến động thông thường của công việc; những sự kiện bất thường như dữ liệu kém chất lượng hay nhà cung cấp chậm trễ được mô hình hóa riêng trong Sổ đăng ký rủi ro, để cùng một rủi ro không bị tính hai lần. Áp dụng phương pháp đường găng (CPM) với quan hệ kết thúc -- bắt đầu (FS) và lịch làm việc 5 ngày/tuần, 8 giờ/ngày, dự án kéo dài """ +
     f"\\textbf{{{T.EF.max():.0f} ngày làm việc}} từ {start_date(0):%d/%m/%Y} đến {end_date(T.EF.max()):%d/%m/%Y}, khớp với hạn trong Điều lệ dự án." + r"""

\begin{table}[htbp]
\centering
\caption{Tổng hợp lịch trình và chi phí theo gói công việc cấp 1}
\label{tab:phase-summary}
{\small
\begin{tabular}{c p{5.2cm} c c c r r}
\toprule
\textbf{WBS} & \textbf{Gói công việc} & \textbf{Số CV} & \textbf{Bắt đầu} & \textbf{Kết thúc} & \textbf{Ngày} & \textbf{Chi phí (tr)} \\
\midrule"""]
for ph, g in T.groupby("Phase", sort=False):
    es, ef = g.ES.min(), g.EF.max()
    L.append(f"{ph} & {esc(PHASE[ph])} & {(g.Dur > 0).sum()} & {start_date(es):%d/%m} & {end_date(ef):%d/%m} & {ef - es:.0f} & {num(g.Cost.sum() / 1e6)} \\\\")
L.append(r"\midrule")
L.append(f"& \\textbf{{Tổng}} & {(T.Dur > 0).sum()} & {start_date(0):%d/%m} & {end_date(T.EF.max()):%d/%m} & {T.EF.max():.0f} & \\textbf{{{num(BAC / 1e6)}}} \\\\")
L.append(r"""\bottomrule
\end{tabular}}
\end{table}

\begin{table}[htbp]
\centering
\caption{Các mốc chính của dự án}
\label{tab:milestones}
{\small
\begin{tabular}{c c p{7.5cm} c c}
\toprule
\textbf{Mốc} & \textbf{WBS} & \textbf{Nội dung} & \textbf{Ngày} & \textbf{Tuần} \\
\midrule""")
for r in T[T.Dur == 0].itertuples():
    code, name = r.Name.split(" – ", 1)
    L.append(f"{code} & {r.WBS} & {esc(name)} & {end_date(r.EF):%d/%m/%Y} & {int(np.ceil(r.EF / 5)) if r.EF else 1} \\\\")
crit = T[T.Critical & (T.Dur > 0)]
L.append(r"""\bottomrule
\end{tabular}}
\end{table}

\subsection{Đường găng}
""" + f"Đường găng gồm {len(crit)} công việc có thời gian dự trữ (float) bằng 0: " + ", ".join(crit.WBS) +
         ". Chỉ một số ít công việc còn thời gian dự trữ (số ngày ghi trong ngoặc): " +
         ", ".join(f"{w} ({s:.0f})" for w, s in T[~T.Critical & (T.Dur > 0) & (T.WBS != '10.1')][['WBS', 'Slack']].itertuples(index=False)) +
         r". Như vậy, ngoài nhánh thiết kế (3.x) và nhánh dashboard (6.1--6.2), hầu hết công việc nằm trên hoặc rất sát đường găng, nên chỉ cần một công việc găng trễ là cả dự án trễ theo. Đặc điểm này khiến việc theo dõi các công việc găng trở thành trọng tâm của kiểm soát tiến độ (Mục~\ref{sec:evm}). Bảng~\ref{tab:pert-cpm} trình bày đầy đủ ước lượng ba điểm và kết quả CPM của từng công việc."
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
\multicolumn{10}{l}{Công việc găng được in đậm. ES, EF tính theo ngày làm việc kể từ 07/09/2026; LoE: level of effort.}\\
\endlastfoot""")
for r in T[T.Dur > 0].itertuples():
    nm = esc(r.Name) + (" (LoE)" if r.WBS == "10.1" else "")
    w = f"\\textbf{{{r.WBS}}}" if r.Critical else r.WBS
    L.append(f"{w} & {nm} & {r.O:.0f} & {r.M:.0f} & {r.P:.0f} & {num(r.te, 2)} & {num(r.sd, 2)} & {r.ES:.0f} & {r.EF:.0f} & {r.Slack:.0f} \\\\")
L.append(r"""\end{longtable}
}

\subsection{Phân bổ và cân bằng nguồn lực}
Đội dự án gồm 7 vai trò, mỗi vai trò do một người đảm nhận (Max Units 100\%); Nhà tài trợ tham gia các buổi phê duyệt nhưng không tính chi phí. Khi kiểm tra tải theo từng ngày, lịch ban đầu bị quá tải ở PM (có ngày tới 265\%), BA, Data Engineer, Data Scientist và Lập trình viên. Lịch cơ sở được cân bằng bằng ba cách: giảm mức phân bổ ở các công việc không găng, chuyển bớt công việc nghiệp vụ sang Chuyên viên CTSV, và điều chỉnh quan hệ phụ thuộc (chẳng hạn 2.7 bắt đầu sau 2.2, 6.1 bắt đầu sau 3.3 và 4.5), trong khi vẫn giữ nguyên ngày kết thúc. Sau khi cân bằng, không còn vai trò nào bị phân bổ quá 100\% trong bất kỳ ngày nào; điều này cũng được xác nhận trên Resource Graph của Microsoft Project.

\begin{figure}[htbp]
\centering
\msfig[0.95\textwidth]{ms_resource_graph.png}{View > Resource Graph, chọn một vai trò, ví dụ Data Engineer}
\caption{Biểu đồ tải nguồn lực trên Microsoft Project}
\label{fig:ms-resource}
\end{figure}

\section{Ngân sách và đường cơ sở chi phí}
\label{sec:cost}
\subsection{Ước tính chi phí}
Chi phí được ước tính từ dưới lên (bottom-up), bắt đầu từ từng công việc trong WBS. Chi phí nhân sự bằng số giờ công nhân với đơn giá đầy đủ (fully-loaded rate), tức đã gồm lương, bảo hiểm, phúc lợi và chi phí quản lý chung. Chi phí cố định gồm hạ tầng máy chủ (6.1), đào tạo (7.5), truyền thông Go-live (8.3) và công cụ quản lý dự án (10.1).

\begin{table}[htbp]
\centering
\caption{Đơn giá, khối lượng và chi phí nhân sự theo vai trò}
\label{tab:resource-cost}
{\small
\begin{tabular}{l l r r r r}
\toprule
\textbf{Vai trò} & \textbf{Nhóm} & \textbf{Đơn giá (nghìn/giờ)} & \textbf{Giờ công} & \textbf{Chi phí (tr)} & \textbf{Tỷ trọng} \\
\midrule""")
rc = asg.groupby("Resource")[["Work_h", "Cost"]].sum()
for r in xr.itertuples():
    if r.Name not in rc.index: continue
    w, c = rc.loc[r.Name]
    L.append(f"{esc(r.Name)} & {esc(r.Group)} & {num(r._6 / 1e3, 0)} & {num(w, 0)} & {num(c / 1e6)} & {num(100 * c / BAC)}\\% \\\\")
L.append(r"\midrule")
L.append(f"\\textbf{{Tổng nhân sự}} & & & {num(rc.Work_h.sum(), 0)} & \\textbf{{{num(rc.Cost.sum() / 1e6)}}} & {num(100 * rc.Cost.sum() / BAC)}\\% \\\\")
for w, c in T[T.Fixed > 0][["WBS", "Fixed"]].itertuples(index=False):
    L.append(f"Chi phí cố định -- {w} {esc(T.set_index('WBS').Name[w])} & & & & {num(c / 1e6)} & {num(100 * c / BAC)}\\% \\\\")
L.append(r"\midrule")
L.append(f"\\textbf{{Cost baseline (BAC)}} & & & & \\textbf{{{num(BAC / 1e6, 2)}}} & 100\\% \\\\")
L.append(r"""\bottomrule
\end{tabular}}
\end{table}

\subsection{Cấu trúc ngân sách}
Ngân sách được duyệt gồm hai phần: đường cơ sở chi phí và dự phòng rủi ro (contingency reserve) dành cho các rủi ro đã nhận diện. Khoản dự phòng quản lý (management reserve) cho những rủi ro chưa biết do Nhà trường giữ và không nằm trong ngân sách dự án. Mức dự phòng """ +
         f"{num(CONT / 1e6)} triệu VND (≈{num(100 * CONT / BAC, 0)}\\% BAC)".replace("≈", r"$\approx$") +
         r""" được kiểm chứng bằng mô phỏng Monte Carlo, tương đương mức tin cậy """ + esc(summ["Mức tin cậy của ngân sách 900 tr"]) + r""" (Mục~\ref{sec:risk}).

\begin{table}[htbp]
\centering
\caption{Cấu trúc ngân sách dự án}
\label{tab:budget}
{\small
\begin{tabular}{l r r}
\toprule
\textbf{Thành phần} & \textbf{Triệu VND} & \textbf{Tỷ trọng} \\
\midrule
""" + "\n".join([
    f"Chi phí nhân sự & {num(T.Labor.sum() / 1e6, 2)} & {num(100 * T.Labor.sum() / BUDGET)}\\% \\\\",
    f"Chi phí cố định & {num(T.Fixed.sum() / 1e6, 2)} & {num(100 * T.Fixed.sum() / BUDGET)}\\% \\\\",
    f"\\textbf{{Đường cơ sở chi phí (BAC)}} & \\textbf{{{num(BAC / 1e6, 2)}}} & {num(100 * BAC / BUDGET)}\\% \\\\",
    f"Dự phòng rủi ro (contingency) & {num(CONT / 1e6, 2)} & {num(100 * CONT / BUDGET)}\\% \\\\",
    r"\midrule",
    f"\\textbf{{Ngân sách dự án được duyệt}} & \\textbf{{{num(BUDGET / 1e6, 2)}}} & 100\\% \\\\"]) + r"""
\bottomrule
\end{tabular}}
\end{table}

\subsection{Đường cơ sở chi phí theo thời gian và nhu cầu giải ngân}
Chi phí của mỗi công việc được phân bổ đều theo thời lượng, giống cách Microsoft Project phân bổ với work contour \textit{flat} và fixed cost accrual \textit{prorated}; cộng dồn theo thời gian, ta được đường cong S ở Hình~\ref{fig:cost-baseline}. Chi tiêu tăng vọt ở tuần 6, chủ yếu do khoản mua sắm hạ tầng của công việc 6.1. Từ đường cơ sở này, Bảng~\ref{tab:funding} tổng hợp nhu cầu giải ngân theo tháng để Phòng Kế hoạch -- Tài chính chủ động bố trí nguồn tiền.

\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth]{21_cost_baseline.png}
\caption{Đường cơ sở chi phí theo tuần và lũy kế}
\label{fig:cost-baseline}
\end{figure}

\begin{table}[htbp]
\centering
\caption{Nhu cầu giải ngân theo tháng (theo đường cơ sở)}
\label{tab:funding}
{\small
\begin{tabular}{l r r r}
\toprule
\textbf{Tháng} & \textbf{Trong tháng (tr)} & \textbf{Lũy kế (tr)} & \textbf{\% BAC} \\
\midrule""")
prev = 0
for lab, d in [("09/2026", "2026-10-01"), ("10/2026", "2026-11-01"), ("11/2026", "2026-12-01"), ("12/2026", "2026-12-26")]:
    t = float(np.busday_count(START, np.datetime64(d)))
    v = pv(t)
    L.append(f"{lab} & {num((v - prev) / 1e6)} & {num(v / 1e6)} & {num(100 * v / BAC)}\\% \\\\")
    prev = v
L.append(r"""\bottomrule
\end{tabular}}
\end{table}

\begin{figure}[htbp]
\centering
\msfig[0.9\textwidth]{ms_cash_flow.png}{Report > Costs > Cash Flow, timescale theo tuần}
\caption{Báo cáo Cash Flow trên Microsoft Project}
\label{fig:ms-cashflow}
\end{figure}

\section{Theo dõi và kiểm soát dự án bằng EVM}
\label{sec:evm}
\subsection{Tình hình tại ngày báo cáo 13/11/2026}
Tiến độ thực tế được cập nhật vào một bản sao của file Microsoft Project (\texttt{EWSProject\_Status\_1311.mpp}) với ngày báo cáo (status date) 13/11/2026, tức cuối tuần 10. Trong 10 tuần đầu, ba rủi ro đã xảy ra: R01 khiến công việc 4.2 \textit{Làm sạch dữ liệu} kéo dài từ 4 lên 7 ngày, R03 khiến công việc 5.2 kéo dài thêm 1 ngày, còn R05 làm công việc 6.1 \textit{Hạ tầng} trễ 1 ngày và phát sinh thêm 12 triệu VND. Vì 4.2 và 5.2 nằm trên đường găng, mốc M2 trễ 3 ngày và mốc M3 trễ 4 ngày làm việc; đến ngày báo cáo, công việc 6.3 \textit{Phát triển API} mới bắt đầu và đạt 20\%.
""")
inprog = status[(status.PctComplete > 0) & (status.PctComplete < 100)]
done = status[status.PctComplete == 100]
L.append(f"Tính đến ngày báo cáo, {len(done)} công việc và mốc đã hoàn thành, {len(inprog)} công việc đang thực hiện (" +
         ", ".join(f"{w} đạt {p}\\%" for w, p in zip(inprog.WBS, inprog.PctComplete)) + "). Bảng~\\ref{tab:evm} tổng hợp các chỉ số EVM. Các chỉ số này được tính độc lập bằng notebook và khớp tuyệt đối với giá trị BCWS, BCWP, ACWP do Microsoft Project tính.\n")
L.append(r"""
\begin{table}[htbp]
\centering
\caption{Chỉ số quản lý giá trị thu được tại ngày 13/11/2026}
\label{tab:evm}
{\small
\begin{tabular}{l r p{6cm}}
\toprule
\textbf{Chỉ số} & \textbf{Giá trị} & \textbf{Diễn giải} \\
\midrule""")
for r in evm.itertuples(index=False):
    name, v, note = r
    if any(k in name for k in ("SPI", "CPI", "TCPI")): val = num(v, 3)
    elif "(ngày)" in name: val = num(v, 1)
    else: val = num(v, 1) + " tr"
    L.append(f"{esc(name)} & {val} & {esc(note) if isinstance(note, str) else ''} \\\\")
L.append(r"""\bottomrule
\end{tabular}}
\end{table}

\begin{figure}[htbp]
\centering
\includegraphics[width=\textwidth]{18_evm_scurve.png}
\caption{Đường cong S: PV, EV, AC và dự báo EAC tại ngày báo cáo}
\label{fig:evm-scurve}
\end{figure}

\begin{table}[htbp]
\centering
\caption{Diễn biến chỉ số EVM theo tuần}
\label{tab:evm-weekly}
{\small
\begin{tabular}{c c r r r c c}
\toprule
\textbf{Tuần} & \textbf{Ngày} & \textbf{PV (tr)} & \textbf{EV (tr)} & \textbf{AC (tr)} & \textbf{SPI} & \textbf{CPI} \\
\midrule""")
for r in wk[(wk["Tuần"] >= 1) & wk["EV (tr)"].notna()].itertuples(index=False):
    L.append(f"{r[0]} & {r[1]} & {num(r[2])} & {num(r[3])} & {num(r[4])} & {num(r[5], 3)} & {num(r[6], 3)} \\\\")
g = {k: v for k, v in zip(evm.iloc[:, 0], evm.iloc[:, 1])}
L.append(r"""\bottomrule
\end{tabular}}
\end{table}

\subsection{Phân tích}
""" + "\\begin{itemize}\n" +
    f"  \\item \\textbf{{Tiến độ:}} SPI đạt {num(g['SPI = EV/PV'], 3)} và SV là {num(g['SV = EV − PV'])} triệu VND, nghĩa là dự án đang chậm so với kế hoạch. Theo Earned Schedule, khối lượng đã hoàn thành chỉ tương đương kế hoạch của ngày làm việc thứ {num(g['Earned Schedule ES(t) (ngày)'], 1)}, trong khi đã trôi qua 50 ngày (SPI(t) bằng {num(g['SPI(t) = ES/AT'], 3)}); từ đó dự báo dự án kết thúc ngày {esc(summ['Dự báo kết thúc (CPM / Earned Schedule)']).split(' / ')[1]}, nhất quán với dự báo theo mạng CPM ({esc(summ['Dự báo kết thúc (CPM / Earned Schedule)']).split(' / ')[0]}). SPI theo tuần giảm mạnh ở tuần 6, khi công việc 4.2 bị trễ, rồi hồi phục dần; tuy nhiên phần trễ trên đường găng không tự mất đi. Đó là lý do SPI(t) phản ánh tiến độ đúng hơn SPI truyền thống ở giai đoạn sau của dự án.\n"
    f"  \\item \\textbf{{Chi phí:}} CPI đạt {num(g['CPI = EV/AC'], 3)} và CV là {num(g['CV = EV − AC'])} triệu VND, do phải làm thêm ngày công ở các công việc 4.2, 5.2 và giá hạ tầng tăng. Nếu hiệu suất chi phí giữ nguyên đến cuối dự án, EAC là {num(g['EAC = BAC/CPI'])} triệu VND (VAC {num(g['VAC = BAC − EAC'])} triệu VND); nếu coi sai lệch chỉ là đột xuất, EAC là {num(g['EAC = AC + (BAC − EV)'])} triệu VND. Trong cả hai kịch bản, tổng chi phí vẫn nằm trong ngân sách 900 triệu VND.\n"
    f"  \\item \\textbf{{Hiệu suất cần đạt:}} TCPI tính theo BAC là {num(g['TCPI (BAC)'], 3)}, nghĩa là muốn hoàn thành đúng BAC thì phần việc còn lại phải đạt hiệu suất chi phí {num(g['TCPI (BAC)'], 3)}, cao hơn ngưỡng 1,1 thường được coi là còn khả thi. Vì vậy, dự án nên được quản lý theo EAC thay vì cố giữ BAC ban đầu.\n"
    "\\end{itemize}\n")
L.append(r"""
\begin{figure}[htbp]
\centering
\msfig[0.95\textwidth]{ms_evm_report.png}{Report > Costs > Earned Value Report trên file EWSProject\_Status\_1311.mpp}
\caption{Báo cáo Earned Value trên Microsoft Project}
\label{fig:ms-evm}
\end{figure}

\subsection{Hành động khắc phục: rút ngắn tiến độ (crashing)}
Mốc M7 gắn với kế hoạch năm học nên không thể dời (Mục~\ref{sec:risk}). Vì vậy dự án chọn cách rút ngắn (crashing) các công việc găng chưa thực hiện. Phương án được xây dựng theo từng bước: mỗi bước chọn công việc găng có chi phí rút ngắn một ngày thấp nhất, rồi tính lại mạng CPM, vì sau khi rút ngắn, đường găng có thể chuyển sang một nhánh khác.

\begin{table}[htbp]
\centering
\caption{Kế hoạch rút ngắn tiến độ}
\label{tab:crash}
{\small
\begin{tabular}{c c p{4.2cm} p{4.6cm} r c}
\toprule
\textbf{Bước} & \textbf{WBS} & \textbf{Công việc} & \textbf{Biện pháp} & \textbf{Chi phí (tr)} & \textbf{Kết thúc mới} \\
\midrule""")
for r in crash.itertuples(index=False):
    L.append(f"{r[0]} & {r[1]} & {esc(r[2])} & {esc(r[3])} & {num(r[4])} & {r[5]} \\\\")
vnf = lambda s: re.sub(r"(\d)\.(\d)", r"\1{,}\2", s.replace(",", "."))
cc, eac_rec = esc(summ["Chi phí rút ngắn để kịp 25/12 / EAC sau phục hồi"]).split(" / ")
L.append(r"\midrule")
L.append(f"\\multicolumn{{4}}{{l}}{{\\textbf{{Tổng chi phí rút ngắn}}}} & \\textbf{{{num(crash.iloc[:, 4].sum())}}} & \\\\")
L.append(r"""\bottomrule
\end{tabular}}
\end{table}

""")
crash["Phase"] = crash.iloc[:, 1].str.split(".").str[0]
pkg = crash.groupby("Phase").agg(cost=(crash.columns[4], "sum"))
pkg["base"] = T.groupby("Phase").Cost.sum().reindex(pkg.index) / 1e6
pkg["pct"] = 100 * pkg.cost / pkg.base
over = pkg[pkg.pct > 5]
L.append(f"Với tổng chi phí {num(crash.iloc[:, 4].sum())} triệu VND, phương án đưa ngày hoàn thành về đúng 25/12/2026. Mức tăng chi phí theo từng gói lần lượt là "
         + ", ".join(f"gói {p} +{num(r.cost)} tr ({num(r.pct)}\\%)" for p, r in pkg.iterrows())
         + (f". Vì mức tăng ở gói {', '.join(over.index)} vượt ngưỡng $\\pm 5\\%$ mà Điều lệ cho phép PM tự quyết, PM lập \\textbf{{yêu cầu thay đổi}} (change request) trình Ban chỉ đạo phê duyệt trong báo cáo tình hình tuần 10, với nguồn chi lấy từ dự phòng rủi ro"
            if len(over) else ". Các mức tăng nằm trong thẩm quyền $\\pm 5\\%$ của PM, nguồn chi từ dự phòng rủi ro")
         + f". Sau khi phục hồi, EAC là {vnf(eac_rec).replace(' tr', ' triệu VND')} và dự phòng còn lại khoảng {num((BUDGET - BAC / g['CPI = EV/AC'] - crash.iloc[:, 4].sum() * 1e6) / 1e6)} triệu VND để ứng phó các rủi ro còn mở (R04, R06, R07, R09, R10). Khi được phê duyệt, thay đổi sẽ được ghi vào nhật ký thay đổi và đường cơ sở tiến độ được cập nhật tương ứng.\n")

# ------------------------------------------------------------------ tài chính
fin = esc(summ["NPV 5 năm / IRR / B/C"]).split(" / ")
pb, be = esc(summ["Hoàn vốn có chiết khấu / tỷ lệ thành công hòa vốn"]).split(" / ")
vnf = lambda s: re.sub(r"(\d)\.(\d)", r"\1{,}\2", s.replace(",", "."))
L.append(r"""
\section{Phân tích lợi ích -- chi phí của dự án}
\label{sec:finance}
Lợi ích tài chính của hệ thống đến từ học phí mà Nhà trường tiếp tục thu được từ những sinh viên được giữ lại nhờ can thiệp sớm. Với khóa tuyển sinh 1.000 sinh viên, tỷ lệ bỏ học 32,1\%, Recall của mô hình T1 là 0,824 và tỷ lệ can thiệp thành công 25\%, mỗi khóa giữ lại được khoảng 66 sinh viên, mỗi sinh viên đóng thêm 25 triệu VND/năm trong 3 năm còn lại. Về chi phí, ngoài khoản đầu tư ban đầu 900 triệu VND còn có chi phí can thiệp 3 triệu VND cho mỗi sinh viên bị cảnh báo (khoảng 36\% mỗi khóa) và chi phí vận hành 150 triệu VND/năm; năm đầu tiên giả định hệ thống mới được áp dụng 60\%. Để thận trọng, phân tích chỉ tính 5 năm vận hành, bỏ qua lợi ích sau năm thứ 5 và dùng suất chiết khấu 10\%.

\begin{table}[htbp]
\centering
\caption{Dòng tiền của dự án (triệu VND)}
\label{tab:cashflow}
{\small
\begin{tabular}{c r r r c r r}
\toprule
\textbf{Năm} & \textbf{Lợi ích} & \textbf{Chi phí} & \textbf{Ròng} & \textbf{Hệ số CK} & \textbf{PV ròng} & \textbf{PV lũy kế} \\
\midrule""")
for r in cf.itertuples(index=False):
    L.append(f"{r[0]} & {num(r[1])} & {num(r[2])} & {num(r[3])} & {num(r[4], 3)} & {num(r[5])} & {num(r[6])} \\\\")
L.append(r"""\bottomrule
\end{tabular}}
\end{table}

""" + f"Kết quả cho thấy dự án đáng đầu tư: \\textbf{{NPV đạt {num(cf.iloc[-1, 6], 0)} triệu VND}}, IRR {fin[1]}, tỷ số lợi ích/chi phí (B/C) {vnf(fin[2])} và thời gian hoàn vốn có chiết khấu {vnf(pb)}. Phân tích độ nhạy (Hình~\\ref{{fig:npv-tornado}}) cho thấy \\textbf{{tỷ lệ can thiệp thành công}} là biến quyết định: NPV chỉ âm khi tỷ lệ này xuống dưới {vnf(be)}, thấp hơn nhiều so với giả định 25\\%. Nói cách khác, giá trị của hệ thống phụ thuộc vào chất lượng can thiệp nhiều hơn là độ chính xác của mô hình; vì vậy mục tiêu lợi ích O5 trong Điều lệ (giảm 5 điểm phần trăm tỷ lệ bỏ học) cần được đo bằng thiết kế đánh giá có nhóm đối chứng ngay trong năm vận hành đầu tiên.\n" + r"""
\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth]{19_npv_tornado.png}
\caption{Phân tích độ nhạy NPV theo các giả định chính}
\label{fig:npv-tornado}
\end{figure}
""")

# Tách thành 2 file: kế hoạch (WBS, lịch, chi phí, tài chính) -> Chương 3; EVM -> Chương 4
text = "\n".join(L) + "\n"
i_evm = text.index(r"\section{Theo dõi và kiểm soát dự án bằng EVM}")
i_fin = text.index(r"\section{Phân tích lợi ích -- chi phí của dự án}")
(SEC / "schedule_cost.tex").write_text(text[:i_evm] + text[i_fin:], encoding="utf-8")
(SEC / "monitoring_evm.tex").write_text(
    "% EVM tại ngày báo cáo -- sinh tự động bởi src/report_pm.py (không sửa tay)\n" + text[i_evm:i_fin], encoding="utf-8")
old = SEC / "schedule_cost_evm.tex"
if old.exists(): old.unlink()
print("Đã sinh:", SEC / "schedule_cost.tex", "|", SEC / "monitoring_evm.tex", "|", FIG / "21_cost_baseline.png")
