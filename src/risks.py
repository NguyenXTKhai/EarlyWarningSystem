"""Nguồn dữ liệu duy nhất cho Sổ đăng ký rủi ro (Risk Register).

- notebooks/03_pm_quant.ipynb import RISKS/to_frame() cho mô phỏng Monte Carlo và EMV.
- Chạy trực tiếp `python src/risks.py` (SAU khi chạy notebook 03) để sinh:
    report/sections/_generated/risk_register.tex   (bản sinh tự động, để đối chiếu)
    outputs/figures/20_risk_matrix.png
    outputs/tables/risk_register.csv
  Báo cáo dùng bản đã chỉnh tay report/sections/risk_register.tex; script KHÔNG ghi đè file đó.
  Khi đổi dữ liệu ở đây: chạy lại notebook 03 và script, so sánh bản trong _generated/ với bản
  chỉnh tay, rồi chép phần thay đổi sang bản chỉnh tay.

Quy ước:
  P       : xác suất xảy ra trong vòng đời dự án (0–1)
  task    : mã WBS bị ảnh hưởng (None = rủi ro vận hành/lợi ích, không đưa vào mô phỏng tiến độ)
  days    : (min, most likely, max) số ngày làm việc công việc bị kéo dài
  cost    : (min, most likely, max) chi phí trực tiếp phát sinh, triệu VND (ngoài nhân công do kéo dài)
  I_over  : điểm tác động gán trực tiếp cho rủi ro không định lượng được bằng ngày/chi phí dự án
"""
from pathlib import Path
import pandas as pd

RISKS = [
    dict(id="R01", cat="Dữ liệu", name="Chất lượng dữ liệu đào tạo kém hơn dự kiến",
         cause="EDA cho thấy khoảng 12% bản ghi có 0 tín chỉ đạt ở HK1/HK2 (có thể là thiếu dữ liệu); mã hóa không thống nhất giữa các hệ thống",
         effect="Kéo dài làm sạch dữ liệu, làm trễ toàn bộ chuỗi mô hình trên đường găng",
         P=0.40, task="4.2", days=(2, 3, 6), cost=(0, 0, 0), owner="Data Engineer", strategy="Giảm thiểu",
         response="Profiling dữ liệu ngay từ 1.1; thống nhất quy tắc xử lý giá trị 0/thiếu với Phòng Đào tạo; kịch bản làm sạch tự động hóa, tái sử dụng cho ETL",
         trigger="Tỷ lệ bản ghi lỗi > 5% sau lần trích xuất đầu; 4.2 chưa đạt 50% sau 2 ngày",
         status="Đã xảy ra: 4.2 kéo dài 4 → 7 ngày"),
    dict(id="R02", cat="Pháp lý", name="Chậm phê duyệt DPIA / thỏa thuận chia sẻ dữ liệu cá nhân",
         cause="Luật Bảo vệ dữ liệu cá nhân yêu cầu đánh giá tác động xử lý dữ liệu cá nhân; nhiều đơn vị phải ký",
         effect="Chưa được trích xuất dữ liệu thật, trễ M1 và chuỗi dữ liệu",
         P=0.25, task="2.7", days=(2, 4, 8), cost=(0, 5, 15), owner="Quản lý dự án", strategy="Giảm thiểu",
         response="Nộp hồ sơ DPIA ngay sau M0; phát triển song song trên dữ liệu ẩn danh; Nhà tài trợ chủ trì ký kết",
         trigger="Chưa có ý kiến của Phòng Pháp chế sau 3 ngày làm việc",
         status="Đã đóng: DPIA phê duyệt đúng hạn"),
    dict(id="R03", cat="Kỹ thuật", name="Mô hình T1 không đạt tiêu chí nghiệm thu",
         cause="Mất cân bằng lớp; nhóm Enrolled khó phân biệt (F1 khoảng 0,55); phân phối dữ liệu thật khác dữ liệu mẫu",
         effect="Phải lặp lại tinh chỉnh mô hình, trễ M3",
         P=0.20, task="5.2", days=(2, 4, 7), cost=(0, 0, 0), owner="Data Scientist", strategy="Giảm thiểu",
         response="Bài toán nhị phân Dropout/không; chọn ngưỡng theo chi phí – lợi ích; tiêu chí nghiệm thu dựa trên Recall/PR-AUC thay vì Accuracy",
         trigger="ROC-AUC cross-validation < 0,85 hoặc Recall < 0,80 sau 5.1",
         status="Xảy ra một phần: 5.2 thêm 1 ngày"),
    dict(id="R04", cat="Tích hợp", name="Tích hợp với phần mềm quản lý đào tạo/tài chính chậm",
         cause="Phụ thuộc nhà cung cấp phần mềm hiện hữu; API thiếu tài liệu",
         effect="Trễ M4, phát sinh phí tùy chỉnh của nhà cung cấp",
         P=0.30, task="6.4", days=(3, 5, 10), cost=(10, 20, 40), owner="Lập trình viên", strategy="Chuyển giao",
         response="Ký phụ lục SLA và giá cố định với nhà cung cấp; phương án dự phòng nhập dữ liệu theo lô (CSV) hằng đêm",
         trigger="Nhà cung cấp chưa bàn giao tài liệu API trước 16/11",
         status="Đang theo dõi"),
    dict(id="R05", cat="Mua sắm", name="Mua sắm hạ tầng máy chủ chậm hoặc tăng giá",
         cause="Quy trình mua sắm công; biến động giá phần cứng",
         effect="Trễ môi trường triển khai, vượt chi phí cố định của 6.1",
         P=0.30, task="6.1", days=(1, 2, 5), cost=(5, 12, 25), owner="Data Engineer", strategy="Giảm thiểu",
         response="Khởi động thủ tục mua sắm ngay sau M1; phương án thuê cloud tạm thời",
         trigger="Báo giá vượt dự toán > 5% hoặc thời gian giao hàng > 5 ngày",
         status="Đã xảy ra: 6.1 trễ 1 ngày, phát sinh 12 tr"),
    dict(id="R06", cat="Bảo mật", name="Phát hiện lỗ hổng bảo mật nghiêm trọng khi kiểm thử",
         cause="Dữ liệu nhạy cảm (tài chính, học tập); phân quyền nhiều vai trò",
         effect="Kéo dài sửa lỗi trước UAT",
         P=0.20, task="7.3", days=(1, 3, 5), cost=(0, 0, 10), owner="Kiểm thử viên", strategy="Giảm thiểu",
         response="Rà soát bảo mật ngay ở 6.5; kiểm thử phân quyền sớm; checklist OWASP Top 10",
         trigger="Có lỗi mức Critical/High trong lần quét bảo mật đầu",
         status="Đang theo dõi"),
    dict(id="R07", cat="Con người", name="Cố vấn học tập tham gia đào tạo/UAT không đầy đủ",
         cause="Trùng lịch giảng dạy cuối học kỳ; e ngại thêm khối lượng công việc",
         effect="Phải tổ chức thêm buổi đào tạo, UAT kéo dài",
         P=0.35, task="7.5", days=(1, 2, 3), cost=(3, 5, 10), owner="Chuyên viên CTSV", strategy="Giảm thiểu",
         response="Lịch đào tạo do Phó Hiệu trưởng ban hành; video hướng dẫn; tích hợp vào quy trình cố vấn hiện có",
         trigger="Tỷ lệ đăng ký đào tạo < 70% một tuần trước 7.5",
         status="Đang theo dõi"),
    dict(id="R08", cat="Nhân sự", name="Mất nhân sự chủ chốt (Data Scientist)",
         cause="Thị trường nhân lực AI cạnh tranh; nhân sự kiêm nhiệm",
         effect="Gián đoạn giai đoạn mô hình, cần thời gian bàn giao",
         P=0.10, task="5.1", days=(3, 5, 10), cost=(5, 10, 20), owner="Quản lý dự án", strategy="Giảm thiểu",
         response="Tài liệu hóa notebook/pipeline; làm việc cặp DS – DE; hợp đồng có điều khoản bàn giao",
         trigger="Nhân sự xin nghỉ dài ngày hoặc báo nghỉ việc",
         status="Đã đóng: giai đoạn mô hình hoàn tất (M3)"),
    dict(id="R09", cat="Vận hành", name="Suy giảm hiệu năng mô hình sau triển khai (data drift)",
         cause="Thay đổi chính sách học phí, chương trình đào tạo; khóa tuyển sinh mới khác biệt",
         effect="Cảnh báo sai tăng, giảm niềm tin của cố vấn, giảm lợi ích kỳ vọng",
         P=0.30, task=None, days=(0, 0, 0), cost=(0, 0, 0), I_over=4, owner="Data Scientist", strategy="Giảm thiểu",
         response="Giám sát AUC/Recall theo học kỳ; huấn luyện lại hằng năm; quy trình ghi trong tài liệu vận hành 8.5",
         trigger="Recall trên học kỳ mới giảm > 5 điểm phần trăm",
         status="Đang theo dõi (chuyển giao cho vận hành)"),
    dict(id="R10", cat="Đạo đức", name="Thiên lệch mô hình / sinh viên phản đối bị gắn nhãn",
         cause="Đặc trưng nhạy cảm (tuổi, giới tính, hoàn cảnh tài chính); thiếu minh bạch",
         effect="Khiếu nại, rủi ro uy tín, vi phạm quyền của chủ thể dữ liệu",
         P=0.15, task=None, days=(0, 0, 0), cost=(0, 0, 0), I_over=5, owner="Nhà tài trợ", strategy="Tránh",
         response="Chỉ cố vấn thấy nhãn rủi ro; giải thích bằng SHAP; kiểm tra công bằng theo nhóm; không dùng cảnh báo cho xử lý kỷ luật",
         trigger="Chênh lệch tỷ lệ cảnh báo giữa các nhóm > 10 điểm phần trăm; có phản ánh của sinh viên",
         status="Đang theo dõi"),
]

P_BINS = [(0.10, 1), (0.20, 2), (0.30, 3), (0.50, 4), (1.00, 5)]
DAY_BINS = [(0, 1), (2, 2), (4, 3), (7, 4), (1e9, 5)]          # ngày trễ dự án (most likely)
COST_BINS = [(5, 1), (15, 2), (30, 3), (60, 4), (1e9, 5)]       # triệu VND (most likely), cận trên không bao gồm
LEVELS = [(4, "Thấp"), (9, "Trung bình"), (14, "Cao"), (25, "Rất cao")]


def to_frame() -> pd.DataFrame:
    df = pd.DataFrame(RISKS)
    if "I_over" not in df: df["I_over"] = None
    for k in ("days", "cost"):
        df[[f"{k}_min", f"{k}_ml", f"{k}_max"]] = pd.DataFrame(df[k].tolist(), index=df.index)
    df = df.drop(columns=["days", "cost"])
    df["days_mean"] = (df.days_min + df.days_ml + df.days_max) / 3
    df["cost_mean"] = (df.cost_min + df.cost_ml + df.cost_max) / 3
    return df


def score(df: pd.DataFrame, slack: dict) -> pd.DataFrame:
    """Điểm định tính P, I (1–5) suy ra từ dữ liệu định lượng; tác động tiến độ trừ đi float của công việc."""
    df = df.copy()
    df["Ps"] = df.P.map(lambda p: next(s for ub, s in P_BINS if p <= ub + 1e-9))
    eff = [max(0.0, d - slack.get(t, 0.0)) if t else 0.0 for d, t in zip(df.days_ml, df.task)]
    ds = [next(s for ub, s in DAY_BINS if d <= ub) for d in eff]
    cs = [next(s for ub, s in COST_BINS if c < ub) for c in df.cost_ml]
    df["Is"] = [int(o) if pd.notna(o) else max(a, b) for o, a, b in zip(df.I_over, ds, cs)]
    df["Score"] = df.Ps * df.Is
    df["Level"] = df.Score.map(lambda s: next(n for ub, n in LEVELS if s <= ub))
    return df.sort_values(["Score", "P"], ascending=False)


if __name__ == "__main__":
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    ROOT = Path(__file__).resolve().parents[1]
    # Bản .tex trong report/sections/ đã được chỉnh tay (đồng bộ từ dist ngày 26/11/2026).
    # Script chỉ ghi bản sinh tự động vào report/sections/_generated/ để không ghi đè bản đã chỉnh;
    # muốn cập nhật số liệu, so sánh hai bản rồi chép phần cần thiết sang file đã chỉnh.
    TAB, FIG, SEC = ROOT / "outputs" / "tables", ROOT / "outputs" / "figures", ROOT / "report" / "sections" / "_generated"
    SEC.mkdir(parents=True, exist_ok=True)
    cpm = pd.read_csv(TAB / "wbs_cpm.csv", encoding="utf-8-sig", dtype={"WBS": str})
    emv = pd.read_csv(TAB / "03_risk_emv.csv", encoding="utf-8-sig", dtype={"task": str})
    mc = pd.read_csv(TAB / "03_mc_summary.csv", encoding="utf-8-sig")
    sens = pd.read_csv(TAB / "03_sensitivity.csv", encoding="utf-8-sig", dtype={"WBS": str})
    summ = pd.read_csv(TAB / "03_summary.csv", encoding="utf-8-sig").set_index("Chỉ tiêu")["Kết quả"]

    R = score(to_frame(), dict(zip(cpm.WBS, cpm.Slack)))
    R = R.merge(emv[["id", "EMV_days", "EMV_cost_tr", "Critical"]], on="id", how="left")
    R.drop(columns=["I_over"]).to_csv(TAB / "risk_register.csv", index=False, encoding="utf-8-sig")

    # ------------------------------------------------------------ Ma trận xác suất – tác động
    ZONE = {"Thấp": "#dff1df", "Trung bình": "#fdf0c8", "Cao": "#fbdccd", "Rất cao": "#f4c7c7"}
    plt.rcParams.update({"font.size": 10, "figure.facecolor": "#fcfcfb", "savefig.facecolor": "#fcfcfb"})
    fig, ax = plt.subplots(figsize=(7.6, 6.2))
    for p in range(1, 6):
        for i in range(1, 6):
            lv = next(n for ub, n in LEVELS if p * i <= ub)
            ax.add_patch(Rectangle((i - 0.5, p - 0.5), 1, 1, facecolor=ZONE[lv], edgecolor="#fcfcfb", lw=3))
            ax.text(i + 0.42, p - 0.42, str(p * i), ha="right", va="bottom", fontsize=8, color="#898781")
    for (p, i), g in R.groupby(["Ps", "Is"]):
        ax.text(i, p, "\n".join(g.id), ha="center", va="center", fontsize=10, fontweight="bold", color="#0b0b0b")
    ax.set_xlim(0.5, 5.5); ax.set_ylim(0.5, 5.5)
    ax.set_xticks(range(1, 6), ["1\nRất thấp", "2\nThấp", "3\nTrung bình", "4\nCao", "5\nRất cao"])
    ax.set_yticks(range(1, 6), ["1 (≤10%)", "2 (≤20%)", "3 (≤30%)", "4 (≤50%)", "5 (>50%)"])
    ax.set_xlabel("Tác động"); ax.set_ylabel("Xác suất")
    ax.set_title("Ma trận xác suất – tác động của các rủi ro", loc="left", fontweight="bold")
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0, colors="#52514e")
    handles = [Rectangle((0, 0), 1, 1, facecolor=c) for c in ZONE.values()]
    ax.legend(handles, [f"{k} ({lo}–{hi})" for k, (lo, hi) in zip(ZONE, [(1, 4), (5, 9), (10, 14), (15, 25)])],
              loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=4, frameon=False, fontsize=9)
    fig.tight_layout(); fig.savefig(FIG / "20_risk_matrix.png", dpi=200)

    # ------------------------------------------------------------ LaTeX
    esc = lambda s: str(s).replace("&", r"\&").replace("%", r"\%").replace("→", r"$\rightarrow$").replace("–", "--")
    import re
    vn = lambda s: re.sub(r"(\d)\.(\d)", r"\1{,}\2", esc(s))   # dấu thập phân kiểu Việt Nam
    num = lambda v, d=1: f"{v:,.{d}f}".replace(",", " ").replace(".", "{,}")
    A, B = mc.iloc[0], mc.iloc[1]
    pct = lambda v: f"{v * 100:.0f}\\%"
    top = sens.head(3)
    L = [r"""% =====================================================================
% RISK REGISTER – sinh tự động bởi src/risks.py (không sửa tay)
% Gói cần có: booktabs, longtable, array, graphicx, amsmath
% =====================================================================
\section{Quản lý rủi ro (Risk Register)}
\label{sec:risk}

Rủi ro của dự án được nhận diện từ ba nguồn. Thứ nhất là kết quả phân tích dữ liệu ở Chương~\ref{chap:data}, vốn đã chỉ ra các vấn đề về chất lượng dữ liệu, mất cân bằng lớp và khả năng phân biệt nhóm \textit{Enrolled}. Thứ hai là hội thảo nhận diện rủi ro với đội dự án theo danh mục kiểm tra gồm dữ liệu, pháp lý, kỹ thuật, tích hợp, mua sắm và con người. Thứ ba là các ràng buộc pháp lý về bảo vệ dữ liệu cá nhân theo Luật số 91/2025/QH15 và Nghị định 356/2025/NĐ-CP. Sau đó, mỗi rủi ro được phân tích \textbf{định tính} bằng ma trận xác suất -- tác động và \textbf{định lượng} bằng giá trị kỳ vọng (EMV) và mô phỏng Monte Carlo.

\subsection{Thang đo xác suất và tác động}
Chấm điểm rủi ro theo cảm tính dễ dẫn tới đánh giá thiếu nhất quán. Vì vậy, điểm tác động ở đây được suy ra từ chính các ước lượng định lượng theo thang ở Bảng~\ref{tab:risk-scale}: lấy mức cao hơn giữa tác động tiến độ và tác động chi phí, trong đó số ngày trễ đã được trừ đi thời gian dự trữ (float) của công việc bị ảnh hưởng. Riêng hai rủi ro vận hành và đạo đức (R09, R10) không đo được bằng ngày hay chi phí của dự án, nên được chấm điểm trực tiếp theo mức ảnh hưởng tới lợi ích và uy tín của Nhà trường.

\begin{table}[htbp]
\centering
\caption{Thang đo xác suất và tác động}
\label{tab:risk-scale}
{\small
\begin{tabular}{c l l l}
\toprule
\textbf{Điểm} & \textbf{Xác suất} & \textbf{Tác động tiến độ} & \textbf{Tác động chi phí} \\
\midrule
1 & $\leq 10\%$ & Không trễ dự án & $< 5$ triệu VND \\
2 & $10\text{--}20\%$ & $\leq 2$ ngày & $5\text{--}15$ triệu VND \\
3 & $20\text{--}30\%$ & $3\text{--}4$ ngày & $15\text{--}30$ triệu VND \\
4 & $30\text{--}50\%$ & $5\text{--}7$ ngày & $30\text{--}60$ triệu VND \\
5 & $> 50\%$ & $> 7$ ngày & $\geq 60$ triệu VND \\
\midrule
\multicolumn{4}{l}{Mức rủi ro = Xác suất $\times$ Tác động: Thấp 1--4; Trung bình 5--9; Cao 10--14; Rất cao 15--25.} \\
\bottomrule
\end{tabular}}
\end{table}

\subsection{Sổ đăng ký rủi ro}
{\small
\begin{longtable}{p{0.7cm} p{6.2cm} p{1.5cm} c c c p{1.6cm}}
\caption{Sổ đăng ký rủi ro -- đánh giá định tính}\label{tab:risk-register}\\
\toprule
\textbf{ID} & \textbf{Rủi ro (nguyên nhân $\rightarrow$ hệ quả)} & \textbf{Nhóm} & \textbf{P} & \textbf{I} & \textbf{Điểm} & \textbf{Mức} \\
\midrule
\endfirsthead
\toprule
\textbf{ID} & \textbf{Rủi ro (nguyên nhân $\rightarrow$ hệ quả)} & \textbf{Nhóm} & \textbf{P} & \textbf{I} & \textbf{Điểm} & \textbf{Mức} \\
\midrule
\endhead
\bottomrule
\multicolumn{7}{l}{\footnotesize P: điểm xác suất; I: điểm tác động (thang 1--5, Bảng~\ref{tab:risk-scale}). Sắp xếp theo điểm giảm dần.}\\
\endlastfoot"""]
    for r in R.itertuples():
        L.append(f"{r.id} & \\textbf{{{esc(r.name)}}}. {esc(r.cause)} $\\rightarrow$ {esc(r.effect)}. & {esc(r.cat)} & {r.Ps} & {r.Is} & {r.Score} & {r.Level} \\\\")
    L.append(r"""\end{longtable}
}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.75\textwidth]{20_risk_matrix.png}
\caption{Ma trận xác suất -- tác động của các rủi ro}
\label{fig:risk-matrix}
\end{figure}

""" + f"Ma trận ở Hình~\\ref{{fig:risk-matrix}} cho thấy {'không có rủi ro nào' if (R.Level == 'Rất cao').sum() == 0 else str((R.Level == 'Rất cao').sum()) + ' rủi ro'} ở mức Rất cao, nhưng có {(R.Level == 'Cao').sum()} rủi ro ở mức Cao cần được ưu tiên ({', '.join(R[R.Level == 'Cao'].id)}). Trong đó, R01 và R04 đe dọa trực tiếp đường găng của dự án, còn R09 và R10 là rủi ro của giai đoạn vận hành: chúng không làm dự án trễ hạn nhưng có thể làm mất đi chính lợi ích mà dự án hướng tới, nên vẫn phải được xử lý ngay trong thiết kế hệ thống.\n" + r"""

\subsection{Kế hoạch ứng phó và theo dõi rủi ro}
Mỗi rủi ro được giao cho một chủ sở hữu, là người theo dõi dấu hiệu cảnh báo sớm (trigger) và kích hoạt biện pháp ứng phó khi dấu hiệu xuất hiện. Chiến lược ứng phó chủ yếu là giảm thiểu; riêng rủi ro tích hợp được chuyển giao một phần cho nhà cung cấp qua điều khoản hợp đồng, còn rủi ro thiên lệch mô hình được tránh bằng cách giới hạn ngay từ đầu cách sử dụng kết quả cảnh báo. Trạng thái rủi ro được cập nhật trong báo cáo tình hình hằng tuần; cột cuối của Bảng~\ref{tab:risk-response} ghi trạng thái tại ngày báo cáo 13/11/2026 (Mục~\ref{sec:evm}).

{\small
\begin{longtable}{p{0.7cm} p{1.5cm} p{5.0cm} p{3.4cm} p{1.6cm} p{2.2cm}}
\caption{Kế hoạch ứng phó rủi ro}\label{tab:risk-response}\\
\toprule
\textbf{ID} & \textbf{Chiến lược} & \textbf{Biện pháp ứng phó} & \textbf{Dấu hiệu cảnh báo} & \textbf{Chủ sở hữu} & \textbf{Trạng thái 13/11} \\
\midrule
\endfirsthead
\toprule
\textbf{ID} & \textbf{Chiến lược} & \textbf{Biện pháp ứng phó} & \textbf{Dấu hiệu cảnh báo} & \textbf{Chủ sở hữu} & \textbf{Trạng thái 13/11} \\
\midrule
\endhead
\bottomrule
\endlastfoot""")
    for r in R.itertuples():
        L.append(f"{r.id} & {esc(r.strategy)} & {esc(r.response)} & {esc(r.trigger)} & {esc(r.owner)} & {esc(r.status)} \\\\")
    L.append(r"""\end{longtable}
}

\subsection{Phân tích định lượng}
\paragraph{Giá trị kỳ vọng (EMV).} Với rủi ro gắn với công việc WBS, chi phí kỳ vọng gồm chi phí trực tiếp và chi phí nhân công do công việc kéo dài:
\[
EMV_{\text{chi phí}} = P \times \left(\overline{C}_{\text{trực tiếp}} + \overline{d} \times c_{\text{ngày}}\right), \qquad EMV_{\text{tiến độ}} = P \times \overline{d},
\]
trong đó $\overline{C}$ và $\overline{d}$ là giá trị trung bình của phân phối tam giác (min, most likely, max), $c_{\text{ngày}}$ là chi phí nhân công một ngày của công việc.

\begin{table}[htbp]
\centering
\caption{Giá trị kỳ vọng của các rủi ro dự án}
\label{tab:risk-emv}
{\small
\begin{tabular}{c c c c c c c}
\toprule
\textbf{ID} & \textbf{Công việc} & \textbf{P} & \textbf{Trễ (ngày)} & \textbf{Chi phí trực tiếp (tr)} & \textbf{EMV tiến độ (ngày)} & \textbf{EMV chi phí (tr)} \\
\midrule""")
    Q = R[R.task.notna()].sort_values("EMV_cost_tr", ascending=False)
    for r in Q.itertuples():
        crit = "" if r.Critical else r"$^{*}$"
        L.append(f"{r.id} & {r.task}{crit} & {num(r.P, 2)} & {r.days_min}/{r.days_ml}/{r.days_max} & {r.cost_min}/{r.cost_ml}/{r.cost_max} & {num(r.EMV_days, 2)} & {num(r.EMV_cost_tr)} \\\\")
    L.append(r"\midrule")
    L.append(f"\\multicolumn{{5}}{{l}}{{\\textbf{{Tổng}}}} & {num(Q.EMV_days.sum(), 2)} & \\textbf{{{num(Q.EMV_cost_tr.sum())}}} \\\\")
    L.append(r"""\bottomrule
\multicolumn{7}{l}{\footnotesize $^{*}$ Công việc không nằm trên đường găng (6.1 có float 9 ngày). Trễ và chi phí ghi theo min/most likely/max.}
\end{tabular}}
\end{table}
""")
    top_emv = Q.iloc[0]
    L.append(
        f"Tổng EMV chi phí của các rủi ro dự án là {num(Q.EMV_cost_tr.sum())} triệu VND, trong đó {top_emv.id} \\textit{{{esc(top_emv['name'])}}} lớn nhất ({num(top_emv.EMV_cost_tr)} triệu VND) vì vừa có thể kéo dài một công việc găng, vừa kèm theo phí tùy chỉnh của nhà cung cấp. "
        f"Tổng EMV thấp hơn nhiều so với mức dự phòng 124,4 triệu VND; tuy nhiên EMV chỉ là giá trị trung bình, nên để biết mức dự phòng đủ đến đâu cần xét toàn bộ phân phối kết quả bằng mô phỏng Monte Carlo.\n\n")
    L.append(
        f"\\paragraph{{Mô phỏng Monte Carlo.}} Thời lượng các công việc được mô phỏng 10.000 lần bằng phân phối Beta-PERT từ ước lượng ba điểm, kết hợp với các sự kiện rủi ro ở Bảng~\\ref{{tab:risk-emv}}. "
        f"Kết quả (Hình~\\ref{{fig:mc-schedule}}, \\ref{{fig:mc-cost}}) đáng lo ngại về tiến độ: "
        f"xác suất hoàn thành trước 25/12/2026 chỉ là {pct(A['P(hoàn thành ≤ 25/12)'])} khi chỉ xét biến động ước lượng, và còn {pct(B['P(hoàn thành ≤ 25/12)'])} khi tính cả các sự kiện rủi ro. "
        f"Ngày hoàn thành ở mức tin cậy 80\\% là {B['P80 – ngày']}, nghĩa là dự án cần khoảng {vn(summ['Dự trữ tiến độ cần để đạt P80'])} dự trữ tiến độ. "
        f"Nguyên nhân nằm ở chính cách lập lịch tất định: lịch dùng thời lượng khả dĩ nhất ($M$) cho một đường găng dài 30 công việc nối tiếp, với nhiều nhánh song song hội tụ vào nhau, nên bỏ qua cả độ lệch phải của các ước lượng lẫn thiên lệch hợp nhánh (merge bias). "
        f"Các công việc tác động mạnh nhất tới ngày hoàn thành (Hình~\\ref{{fig:mc-tornado}}) là "
        + ", ".join(f"{w} \\textit{{{esc(nm)}}}" for w, nm in zip(top.WBS, top.Name)) + ".\n")
    L.append(
        f"\nNgược lại, bức tranh chi phí khả quan hơn. Tổng chi phí ở mức tin cậy 80\\% là {num(B['Chi phí P80 (tr)'])} triệu VND, tức cần dự phòng {vn(summ['Dự phòng cần ở P80 / đã duyệt']).split(' / ')[0]} triệu VND, rất sát với mức {num(124.44)} triệu VND đã phê duyệt; "
        f"nói cách khác, ngân sách 900 triệu VND đạt mức tin cậy {esc(summ['Mức tin cậy của ngân sách 900 tr'])}. Mức dự phòng vì vậy được đánh giá là \\textbf{{phù hợp}}, và điểm yếu chính của kế hoạch nằm ở tiến độ chứ không phải chi phí.\n")
    L.append(r"""
\paragraph{Quyết định quản lý.} Vì mốc M7 (25/12/2026) gắn với kế hoạch năm học nên không thể dời, Ban chỉ đạo chọn cách giữ nguyên mốc và bù lại bằng ba biện pháp: (i) áp dụng chủ động các biện pháp ứng phó cho R01, R02 và R04 ngay từ đầu thay vì chờ rủi ro xảy ra; (ii) chuẩn bị sẵn danh sách phương án rút ngắn tiến độ (crashing), kích hoạt khi SPI xuống dưới 0,95 hoặc một công việc găng trễ quá 2 ngày (Mục~\ref{sec:evm}); (iii) cho phép PM dùng dự phòng rủi ro để chi trả chi phí rút ngắn trong phạm vi thẩm quyền đã quy định ở Điều lệ dự án.

\begin{figure}[htbp]
\centering
\includegraphics[width=0.9\textwidth]{15_mc_schedule_cdf.png}
\caption{Phân phối tích lũy ngày hoàn thành dự án (Monte Carlo)}
\label{fig:mc-schedule}
\end{figure}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.9\textwidth]{16_mc_tornado.png}
\caption{Biểu đồ tornado -- độ nhạy của ngày hoàn thành theo từng công việc}
\label{fig:mc-tornado}
\end{figure}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.85\textwidth]{17_mc_cost_cdf.png}
\caption{Phân phối tích lũy chi phí dự án và kiểm chứng dự phòng}
\label{fig:mc-cost}
\end{figure}
""")
    (SEC / "risk_register.tex").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(R[["id", "Ps", "Is", "Score", "Level", "EMV_cost_tr"]].to_string(index=False))
    print("Đã sinh:", SEC / "risk_register.tex", "|", FIG / "20_risk_matrix.png")
