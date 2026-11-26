"""WBS, lịch trình, tài nguyên, chi phí cho dự án EWS -> dữ liệu nhập MS Project.

Sinh ra:
  - msproject/EWS_MSProject_Import.xlsx  (sheet Tasks, Resources để nhập MS Project; sheet PERT, Assignments, CPM để tham khảo)
  - outputs/tables/wbs_cpm.csv           (lịch tính bằng CPM để đối chiếu với MS Project)
  - outputs/tables/wbs_pert.csv          (ước lượng 3 điểm cho notebook Monte Carlo)
  - outputs/figures/14_wbs_tree.png      (sơ đồ WBS cấp 1-2 cho báo cáo)

Chạy:  python src/wbs.py   (môi trường ews-pm)
Mọi thay đổi WBS/tài nguyên sửa ở đây rồi chạy lại.
"""
from pathlib import Path
from datetime import date, timedelta
import textwrap
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT_MSP, TAB, FIG = ROOT / "msproject", ROOT / "outputs" / "tables", ROOT / "outputs" / "figures"
for p in (OUT_MSP, TAB, FIG):
    p.mkdir(parents=True, exist_ok=True)

PROJECT_START = date(2026, 9, 7)      # thứ Hai
HOURS_PER_DAY = 8

# ------------------------------------------------------------------ Tài nguyên (VND / giờ)
# Đơn giá đầy đủ (fully-loaded): lương + bảo hiểm + chi phí quản lý chung của đơn vị.
RESOURCES = [
    # name, initials, group, max units, std rate (VND/h)
    ("Quản lý dự án", "PM", "Đội dự án", 1.0, 450_000),
    ("Business Analyst", "BA", "Đội dự án", 1.0, 350_000),
    ("Data Engineer", "DE", "Đội dự án", 1.0, 380_000),
    ("Data Scientist", "DS", "Đội dự án", 1.0, 400_000),
    ("Lập trình viên", "DEV", "Đội dự án", 1.0, 350_000),
    ("Kiểm thử viên", "QA", "Đội dự án", 1.0, 280_000),
    ("Chuyên viên CTSV", "CTSV", "Nghiệp vụ", 1.0, 230_000),
    ("Nhà tài trợ", "SP", "Ban chỉ đạo", 1.0, 0),
]
RATE = {r[1]: r[4] for r in RESOURCES}
NAME = {r[1]: r[0] for r in RESOURCES}

# ------------------------------------------------------------------ WBS
# (wbs, tên, M (ngày, ước lượng khả dĩ), O, P, predecessors (mã WBS), tài nguyên {initials: units}, fixed cost VND)
# Dòng có M=None là công việc tổng hợp (summary).
T = [
    ("1", "Khởi động dự án", None),
    ("1.1", "Xác định business case và phân tích sơ bộ dữ liệu", 3, 2, 4, [], {"PM": .5, "BA": 1}, 0),
    ("1.2", "Xây dựng điều lệ dự án (Project Charter)", 2, 1, 3, ["1.1"], {"PM": 1, "BA": .5}, 0),
    ("1.3", "Xác định và phân tích các bên liên quan", 2, 1, 3, ["1.1"], {"BA": .5}, 0),
    ("1.4", "M0 – Phê duyệt điều lệ dự án", 0, 0, 0, ["1.2", "1.3"], {"SP": 1}, 0),

    ("2", "Lập kế hoạch dự án", None),
    ("2.1", "Họp khởi động dự án (kick-off)", 1, 1, 1, ["1.4"],
     {"PM": 1, "BA": 1, "DE": 1, "DS": 1, "DEV": 1, "QA": 1, "CTSV": 1, "SP": 1}, 0),
    ("2.2", "Xác định phạm vi chi tiết và lập WBS", 3, 2, 4, ["2.1"], {"PM": 1, "BA": 1}, 0),
    ("2.3", "Lập lịch trình và phân bổ nguồn lực", 2, 1, 3, ["2.2"], {"PM": 1}, 0),
    ("2.4", "Lập ngân sách và đường cơ sở chi phí", 2, 1, 3, ["2.3"], {"PM": 1}, 0),
    ("2.5", "Lập kế hoạch quản lý rủi ro và chất lượng", 2, 1, 3, ["2.2"], {"BA": .5, "QA": .5}, 0),
    ("2.6", "Lập kế hoạch truyền thông và tham gia của các bên", 2, 1, 3, ["2.2"], {"CTSV": 1}, 0),
    ("2.7", "Đánh giá tác động dữ liệu cá nhân và thỏa thuận chia sẻ dữ liệu", 4, 3, 6, ["2.2"],
     {"BA": .5, "DE": .5}, 0),
    ("2.8", "Rà soát và phê duyệt kế hoạch dự án", 2, 1, 3, ["2.4", "2.5", "2.6", "2.7"], {"PM": 1, "SP": .5}, 0),
    ("2.9", "M1 – Phê duyệt kế hoạch dự án (baseline)", 0, 0, 0, ["2.8"], {"SP": 1}, 0),

    ("3", "Phân tích yêu cầu và thiết kế", None),
    ("3.1", "Khảo sát nhu cầu cố vấn học tập và Phòng CTSV", 4, 3, 6, ["2.9"], {"BA": 1, "CTSV": .5}, 0),
    ("3.2", "Đặc tả yêu cầu phần mềm (SRS)", 4, 3, 6, ["3.1"], {"BA": 1, "PM": .25}, 0),
    ("3.3", "Thiết kế kiến trúc và phương án tích hợp", 4, 3, 6, ["3.2"], {"DE": .25, "DEV": .5}, 0),
    ("3.4", "Thiết kế giao diện dashboard (UI/UX)", 4, 3, 6, ["3.2"], {"DEV": .5, "BA": .5}, 0),
    ("3.5", "Thiết kế quy trình can thiệp", 5, 4, 7, ["3.1"], {"CTSV": 1}, 0),

    ("4", "Chuẩn bị dữ liệu", None),
    ("4.1", "Thu thập và trích xuất dữ liệu đào tạo, tài chính", 4, 3, 6, ["2.9"], {"DE": 1}, 0),
    ("4.2", "Làm sạch và chuẩn hóa dữ liệu", 4, 3, 6, ["4.1"], {"DE": 1, "DS": .5}, 0),
    ("4.3", "Phân tích khám phá dữ liệu (EDA)", 3, 2, 4, ["4.2"], {"DS": 1}, 0),
    ("4.4", "Xây dựng đặc trưng theo 3 mốc T0, T1, T2", 3, 2, 4, ["4.3"], {"DS": 1}, 0),
    ("4.5", "Xây dựng quy trình ETL tự động", 5, 4, 7, ["4.2"], {"DE": .75}, 0),
    ("4.6", "Rà soát chất lượng dữ liệu", 1, 1, 2, ["4.4", "4.5"], {"DS": 1, "BA": .5, "QA": .5}, 0),
    ("4.7", "M2 – Hoàn tất dữ liệu và phân tích khám phá", 0, 0, 0, ["4.6"], {}, 0),

    ("5", "Xây dựng mô hình dự đoán", None),
    ("5.1", "Mô hình cơ sở và so sánh thuật toán", 4, 3, 6, ["4.7"], {"DS": 1}, 0),
    ("5.2", "Xử lý mất cân bằng lớp và tinh chỉnh siêu tham số", 4, 3, 6, ["5.1"], {"DS": 1}, 0),
    ("5.3", "Chọn ngưỡng cảnh báo theo chi phí – lợi ích", 2, 1, 3, ["5.2"], {"DS": .5, "CTSV": .5, "BA": .25}, 0),
    ("5.4", "Giải thích mô hình bằng SHAP", 2, 1, 3, ["5.2"], {"DS": .5}, 0),
    ("5.5", "Đánh giá độc lập và báo cáo mô hình", 3, 2, 4, ["5.3", "5.4"], {"DS": 1, "QA": .5}, 0),
    ("5.6", "Rà soát và phê duyệt mô hình", 2, 1, 3, ["5.5"], {"DS": .5, "PM": .5, "SP": .25}, 0),
    ("5.7", "M3 – Mô hình đạt tiêu chí nghiệm thu", 0, 0, 0, ["5.6"], {"SP": 1}, 0),

    ("6", "Xây dựng hệ thống", None),
    ("6.1", "Chuẩn bị hạ tầng máy chủ và môi trường", 3, 2, 4, ["3.3", "4.5"], {"DE": 1}, 80_000_000),
    ("6.2", "Phát triển dashboard cảnh báo", 10, 8, 13, ["3.4", "6.1"], {"DEV": 1}, 0),
    ("6.3", "Phát triển dịch vụ dự đoán (API)", 5, 4, 7, ["5.7", "6.1"], {"DEV": 1, "DS": .5}, 0),
    ("6.4", "Tích hợp với phần mềm quản lý đào tạo và tài chính", 6, 4, 8, ["6.2", "6.3", "4.5"],
     {"DE": 1, "DEV": 1}, 0),
    ("6.5", "Phân quyền và bảo mật dữ liệu", 3, 2, 4, ["6.4"], {"DEV": 1, "DE": .5}, 0),
    ("6.6", "Rà soát kỹ thuật hệ thống", 1, 1, 2, ["6.5"], {"PM": .5, "DE": .5, "DEV": .5, "QA": .5}, 0),
    ("6.7", "M4 – Hoàn tất hệ thống", 0, 0, 0, ["6.6"], {}, 0),

    ("7", "Kiểm thử và nghiệm thu", None),
    ("7.1", "Lập kế hoạch và kịch bản kiểm thử", 4, 3, 5, ["3.2"], {"QA": 1}, 0),
    ("7.2", "Kiểm thử chức năng, hiệu năng và bảo mật", 4, 3, 6, ["6.7", "7.1"], {"QA": 1, "DEV": .5}, 0),
    ("7.3", "Sửa lỗi", 2, 1, 3, ["7.2"], {"DEV": 1, "DE": .5}, 0),
    ("7.4", "Xây dựng tài liệu hướng dẫn sử dụng", 3, 2, 4, ["6.7"], {"BA": 1, "CTSV": .5}, 0),
    ("7.5", "Đào tạo cố vấn học tập", 2, 2, 3, ["7.3", "7.4"], {"CTSV": 1, "BA": 1, "DS": .5}, 20_000_000),
    ("7.6", "Nghiệm thu người dùng (UAT)", 2, 1, 3, ["7.5"], {"QA": 1, "BA": 1, "CTSV": 1}, 0),
    ("7.7", "M5 – Nghiệm thu người dùng đạt", 0, 0, 0, ["7.6"], {"SP": 1}, 0),

    ("8", "Triển khai", None),
    ("8.1", "Thí điểm tại một khoa", 3, 3, 4, ["7.7"], {"CTSV": 1, "DEV": .5, "DS": .5, "BA": .5}, 0),
    ("8.2", "Đánh giá kết quả thí điểm và điều chỉnh", 1, 1, 2, ["8.1"], {"DS": 1, "BA": 1, "PM": .5}, 0),
    ("8.3", "Go-live toàn trường và truyền thông", 1, 1, 2, ["8.2"],
     {"DE": 1, "DEV": 1, "PM": .5, "CTSV": 1}, 10_000_000),
    ("8.4", "M6 – Go-live toàn trường", 0, 0, 0, ["8.3"], {"SP": 1}, 0),
    ("8.5", "Chuyển giao vận hành và tài liệu vận hành", 3, 2, 4, ["8.4"], {"DE": 1, "DS": .5}, 0),

    ("9", "Kết thúc dự án", None),
    ("9.1", "Nghiệm thu và bàn giao sản phẩm", 1, 1, 2, ["8.5"], {"PM": 1, "BA": 1, "SP": .5}, 0),
    ("9.2", "Tổng kết bài học kinh nghiệm và báo cáo đóng dự án", 1, 1, 1, ["9.1"],
     {"PM": 1, "BA": .5, "DE": .5, "DS": .5, "DEV": .5, "QA": .5}, 0),
    ("9.3", "M7 – Đóng dự án", 0, 0, 0, ["9.2"], {"SP": 1}, 0),

    ("10", "Quản lý dự án", None),
    ("10.1", "Giám sát, kiểm soát và báo cáo dự án (theo tuần)", 60, 60, 60, ["2.9"], {"PM": .5}, 20_000_000),
]

# ------------------------------------------------------------------ Chuẩn hóa thành bảng
rows = []
for t in T:
    if t[2] is None:
        rows.append(dict(WBS=t[0], Name=t[1], Level=1, Summary=True, M=None, O=None, P=None,
                         Preds=[], Res={}, Fixed=0))
    else:
        wbs, name, m, o, p, preds, res, fixed = t
        rows.append(dict(WBS=wbs, Name=name, Level=2, Summary=False, M=m, O=o, P=p,
                         Preds=preds, Res=res, Fixed=fixed))
df = pd.DataFrame(rows)
df.insert(0, "ID", range(1, len(df) + 1))
id_of = dict(zip(df["WBS"], df["ID"]))

# ------------------------------------------------------------------ CPM (ngày làm việc, quan hệ FS)
def workday(n: int) -> date:
    """Ngày làm việc thứ n (n=1 là PROJECT_START)."""
    d, k = PROJECT_START, 1
    while k < n:
        d += timedelta(days=1)
        if d.weekday() < 5:
            k += 1
    return d

leaf = df[~df["Summary"]].set_index("WBS")
ES, EF = {}, {}
for w, r in leaf.iterrows():                              # thứ tự đã là topo
    es = max([EF[p] for p in r["Preds"]], default=0)
    ES[w], EF[w] = es, es + r["M"]
finish = max(EF.values())
succ = {w: [s for s, r in leaf.iterrows() if w in r["Preds"]] for w in leaf.index}
LS, LF = {}, {}
for w in reversed(leaf.index):
    lf = min([LS[s] for s in succ[w]], default=finish)
    LF[w], LS[w] = lf, lf - leaf.loc[w, "M"]
cpm = pd.DataFrame({
    "WBS": leaf.index, "Name": leaf["Name"], "Dur": leaf["M"],
    "ES": [ES[w] for w in leaf.index], "EF": [EF[w] for w in leaf.index],
    "Slack": [LS[w] - ES[w] for w in leaf.index],
})
cpm["Start"] = [workday(es + 1) if d > 0 else workday(max(es, 1)) for es, d in zip(cpm["ES"], cpm["Dur"])]
cpm["Finish"] = [workday(ef) if ef > 0 else PROJECT_START for ef in cpm["EF"]]
cpm["Critical"] = cpm["Slack"] == 0

# ------------------------------------------------------------------ Chi phí
assign = []
for w, r in leaf.iterrows():
    for ini, u in r["Res"].items():
        work_h = r["M"] * HOURS_PER_DAY * u
        assign.append(dict(WBS=w, Task=r["Name"], Resource=NAME[ini], Units=u, Work_h=work_h,
                           Cost=work_h * RATE[ini]))
asg = pd.DataFrame(assign)
labor = asg["Cost"].sum()
fixed = df["Fixed"].sum()

# ------------------------------------------------------------------ Kiểm tra quá tải tài nguyên theo ngày
load = {}
for w, r in leaf.iterrows():
    for ini, u in r["Res"].items():
        for d in range(int(ES[w]) + 1, int(EF[w]) + 1):
            load[(ini, d)] = load.get((ini, d), 0) + u
over = sorted((NAME[i], d, round(u, 2)) for (i, d), u in load.items() if u > 1.0001)
if over:
    print("CẢNH BÁO quá tải (tài nguyên, ngày, tải):", over)
else:
    print("Không có tài nguyên quá tải (tải tối đa mỗi ngày ≤ 100%).")

# ------------------------------------------------------------------ Báo cáo kiểm tra
print(f"Kết thúc dự án: ngày làm việc {finish} -> {workday(finish):%d/%m/%Y}")
print("\nCác mốc:")
for _, r in cpm[cpm["Dur"] == 0].iterrows():
    print(f"  {r['WBS']:5s} {r['Name'][:45]:45s} {r['Finish']:%d/%m/%Y} (ngày {r['EF']})")
print("\nĐường găng:", " → ".join(cpm.loc[cpm["Critical"] & (cpm["Dur"] > 0), "WBS"]))
print("\nChi phí nhân sự theo vai trò (triệu VND):")
print((asg.groupby("Resource")[["Work_h", "Cost"]].sum().assign(Cost=lambda x: x.Cost / 1e6)).round(1).to_string())
print(f"\nNhân sự: {labor/1e6:.1f} tr | Chi phí cố định: {fixed/1e6:.1f} tr | Cost baseline: {(labor+fixed)/1e6:.1f} tr")

# ------------------------------------------------------------------ Xuất Excel cho MS Project
def res_str(res):
    # Luôn ghi đơn vị rõ ràng: tên trần sẽ bị MS Project gán theo Max Units của tài nguyên
    return ",".join(f"{NAME[i]}[{int(round(u*100))}%]" for i, u in res.items())

tasks_sheet = pd.DataFrame({
    "ID": df["ID"],
    "WBS": df["WBS"],
    "Name": df["Name"],
    "Outline Level": df["Level"],
    "Duration": [None if s else m for s, m in zip(df["Summary"], df["M"])],
    "Predecessors": [",".join(str(id_of[p]) for p in pr) for pr in df["Preds"]],
    "Resource Names": [res_str(r) for r in df["Res"]],
    "Fixed Cost": [None if f == 0 else f for f in df["Fixed"]],
    "Milestone": ["Yes" if (m == 0 and not s) else "No" for s, m in zip(df["Summary"], df["M"])],
})
res_sheet = pd.DataFrame([dict(Name=n, Initials=i, Group=g, Type="Work", **{"Max Units": f"{int(round(mu*100))}%", "Std. Rate": r})
                          for n, i, g, mu, r in RESOURCES])
pert = df.loc[~df["Summary"], ["ID", "WBS", "Name", "O", "M", "P"]].copy()
pert["PERT (O+4M+P)/6"] = ((pert["O"] + 4 * pert["M"] + pert["P"]) / 6).round(2)
pert["SD (P-O)/6"] = ((pert["P"] - pert["O"]) / 6).round(2)
pert["Preds"] = df.loc[~df["Summary"], "Preds"].map(lambda x: ",".join(x))

guide = pd.DataFrame({"Hướng dẫn": [
    "1. Mở MS Project > File > New > Blank Project. Project > Project Information: Start date = 07/09/2026.",
    "2. File > Options > Display > Currency: Symbol = ₫ (hoặc VND), Decimal digits = 0.",
    "3. Nhập Resources trước: File > Open > chọn file này (Excel Workbook) > New map > Append to active project > chỉ chọn 'Resources' > sheet Resources.",
    "   Map: Name→Name, Initials→Initials, Group→Group, Type→Type, Max Units→Max Units, Std. Rate→Standard Rate.",
    "4. Nhập Tasks: mở lại file > New map > Append > chọn 'Tasks' > sheet Tasks.",
    "   Map: Name→Name, Outline Level→Outline Level, Duration→Duration, Predecessors→Predecessors, Resource Names→Resource Names, Fixed Cost→Fixed Cost, Milestone→Milestone. (BỎ cột ID, WBS.)",
    "5. Kiểm tra: Format > Critical Tasks; ngày kết thúc phải là 25/12/2026; Project > Project Information > Statistics: Cost ≈ Cost baseline trong sheet CPM.",
    "6. Project > Set Baseline > Baseline (Entire project) để lưu đường cơ sở trước khi nhập tiến độ thực tế.",
    "Ghi chú: Max Units ghi dạng '100%' (nếu ghi số 1 MS Project hiểu là 1%); mỗi vai trò là 1 người; Nhà tài trợ có đơn giá 0 (không tính vào chi phí dự án).",
]})

xlsx = OUT_MSP / "EWS_MSProject_Import.xlsx"
with pd.ExcelWriter(xlsx, engine="openpyxl") as xw:
    tasks_sheet.to_excel(xw, sheet_name="Tasks", index=False)
    res_sheet.to_excel(xw, sheet_name="Resources", index=False)
    pert.to_excel(xw, sheet_name="PERT", index=False)
    asg.to_excel(xw, sheet_name="Assignments", index=False)
    cpm.to_excel(xw, sheet_name="CPM", index=False)
    guide.to_excel(xw, sheet_name="HuongDan", index=False)
    for ws in xw.book.worksheets:                         # độ rộng cột cho dễ đọc
        for col in ws.columns:
            width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
            ws.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 70)
cpm.to_csv(TAB / "wbs_cpm.csv", index=False, encoding="utf-8-sig")
pert.to_csv(TAB / "wbs_pert.csv", index=False, encoding="utf-8-sig")
asg.to_csv(TAB / "wbs_assignments.csv", index=False, encoding="utf-8-sig")
print("\nĐã sinh:", xlsx)

# ------------------------------------------------------------------ Sơ đồ WBS cấp 1-2
phases = df[df["Summary"]]
n = len(phases)
fig, ax = plt.subplots(figsize=(22, 12))
ax.axis("off"); ax.set_xlim(0, n)
min_y = 10
root = FancyBboxPatch((n/2 - 1.6, 9.0), 3.2, 0.75, boxstyle="round,pad=0.05", fc="#1f4e79", ec="black")
ax.add_patch(root)
ax.text(n/2, 9.375, "0. Dự án Hệ thống cảnh báo sớm (EWS)", ha="center", va="center", color="white", fontsize=12, weight="bold")
ax.plot([0.5, n - 0.5], [8.6, 8.6], color="black", lw=1); ax.plot([n/2, n/2], [9.0, 8.6], color="black", lw=1)
for k, (_, ph) in enumerate(phases.iterrows()):
    x = k + 0.5
    ax.plot([x, x], [8.6, 8.3], color="black", lw=1)
    ax.add_patch(FancyBboxPatch((x - 0.45, 7.55), 0.9, 0.75, boxstyle="round,pad=0.03", fc="#9dc3e6", ec="black"))
    ax.text(x, 7.92, "\n".join(textwrap.wrap(f'{ph["WBS"]}. {ph["Name"]}', 16)), ha="center", va="center", fontsize=8.5, weight="bold")
    kids = df[df["WBS"].str.startswith(ph["WBS"] + ".")]
    y = 7.2
    for _, c in kids.iterrows():
        label = "\n".join(textwrap.wrap(f'{c["WBS"]} {c["Name"]}', 22))
        h = 0.28 * (label.count("\n") + 1) + 0.12
        fc = "#fde9d9" if c["M"] == 0 else "white"
        ax.add_patch(FancyBboxPatch((x - 0.44, y - h), 0.88, h, boxstyle="round,pad=0.01", fc=fc, ec="gray", lw=0.6))
        ax.text(x - 0.41, y - h / 2, label, ha="left", va="center", fontsize=6.3)
        y -= h + 0.08
    min_y = min(min_y, y)
ax.set_ylim(min_y - 0.2, 10)
ax.set_title("Cấu trúc phân rã công việc (WBS) – Dự án EWS   (ô hồng: mốc)", fontsize=13)
plt.savefig(FIG / "14_wbs_tree.png", dpi=200, bbox_inches="tight")
print("Đã sinh:", FIG / "14_wbs_tree.png")
