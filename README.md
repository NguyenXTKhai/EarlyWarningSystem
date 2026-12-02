# Quản lý dự án xây dựng hệ thống cảnh báo sớm sinh viên có nguy cơ bỏ học (EWS)

Bài tập lớn cuối kỳ học phần **Quản lý dự án Hệ thống Thông tin**.

Dự án lập kế hoạch và kiểm soát việc triển khai một hệ thống cảnh báo sớm (Early Warning System – EWS) cho một trường đại học giả định khoảng 4.000 sinh viên. Thời gian thực hiện là 16 tuần (07/09 – 25/12/2026), ngân sách 900 triệu VNĐ. Phân tích dữ liệu và mô hình học máy là bằng chứng cho thấy dự án khả thi, đồng thời là căn cứ để xác định phạm vi, tiêu chí nghiệm thu và rủi ro.

> **Lưu ý:** bối cảnh tổ chức và tiến độ thực tế tại ngày báo cáo 13/11/2026 là **giả lập**, dùng để minh họa các kỹ thuật quản lý dự án. Dữ liệu sinh viên là dữ liệu thật, công khai.

---

## Mục lục

1. [Dữ liệu](#1-dữ-liệu)
2. [Cấu trúc thư mục](#2-cấu-trúc-thư-mục)
3. [Cài đặt](#3-cài-đặt)
4. [Tái lập quy trình quản lý dự án](#4-tái-lập-quy-trình-quản-lý-dự-án)
5. [Sơ đồ phụ thuộc](#5-sơ-đồ-phụ-thuộc)
6. [Kiểm tra kết quả](#6-kiểm-tra-kết-quả)
7. [Thay đổi giả định và chạy lại](#7-thay-đổi-giả-định-và-chạy-lại)
8. [Lỗi thường gặp](#8-lỗi-thường-gặp)

---

## 1. Dữ liệu

`data/data.csv` là bộ dữ liệu *Predict Students' Dropout and Academic Success* (UCI Machine Learning Repository): 4.424 sinh viên, 36 thuộc tính, phân cách bằng dấu `;`.

> Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). Predicting Student Dropout and Academic Success. *Data*, 7(11), 146. https://doi.org/10.3390/data7110146

## 2. Cấu trúc thư mục

```
├── data/data.csv                 Dữ liệu gốc
├── notebooks/
│   ├── 01_eda.ipynb              Phân tích khám phá
│   ├── 02_modeling.ipynb         Mô hình tại 3 mốc T0/T1/T2, chọn ngưỡng, SHAP
│   └── 03_pm_quant.ipynb         EMV, Monte Carlo, EVM, rút ngắn tiến độ, NPV
├── src/                          Script sinh dữ liệu kế hoạch, bảng và hình (mục 4)
├── msproject/
│   ├── EWS_MSProject_Import.xlsx      Dữ liệu nhập MS Project (do src/wbs.py sinh)
│   ├── EWSProject.mpp                 Kế hoạch đã lưu baseline
│   └── EWSProject_Status_1311.mpp     Bản sao đã cập nhật tiến độ tại 13/11/2026
├── outputs/
│   ├── figures/                  Hình dùng trong báo cáo (01–24, ms_*.png, MSProject/)
│   ├── tables/                   Bảng CSV trung gian và kết quả
│   └── models/                   Mô hình XGBoost đã huấn luyện (xgb_T0/T1/T2.joblib)
└── environment.yml               Môi trường conda ews-pm
```

## 3. Cài đặt

```bash
conda env create -f environment.yml
conda activate ews-pm
```

Ngoài ra cần:
- **Microsoft Project** (Windows) để nhập kế hoạch, lưu baseline và cập nhật tiến độ;
- **Internet** nếu muốn chạy lại `src/literature.py`.

Mọi lệnh bên dưới chạy từ **thư mục gốc dự án**, trong môi trường `ews-pm`.

---

## 4. Tái lập quy trình quản lý dự án

Các bước được xếp theo nhóm quy trình quản lý dự án: khởi tạo → lập kế hoạch → định lượng rủi ro → theo dõi và kiểm soát → tổng hợp. Mỗi bước dùng kết quả của bước trước, nên cần chạy **đúng thứ tự**.

### Bước 0. Bằng chứng khả thi: phân tích dữ liệu và mô hình

| Chạy | Đầu ra chính |
|---|---|
| `notebooks/01_eda.ipynb` | Hình 01–04: phân bố nhãn, các yếu tố, tương quan |
| `notebooks/02_modeling.ipynb` | `02_thresholds.csv` (ngưỡng, Recall, % cảnh báo tại T0/T1/T2), `02_summary.csv`, mô hình `outputs/models/`, hình 05–12 |

Kết quả mô hình T1 (Recall 0,824, cảnh báo 35,9% sinh viên) được dùng ở bước 5 để tính lợi ích tài chính.

### Bước 1. Khởi tạo: bên liên quan

```bash
python src/stakeholders.py
```
Đầu ra:
- `stakeholder_register.csv` (14 bên liên quan, điểm quyền lực và mức quan tâm, mức tham gia hiện tại và mong muốn);
- hình 13: lưới quyền lực – quan tâm.

Điều lệ dự án (mục tiêu, ngân sách 900 tr, các mốc M0–M7, thẩm quyền ±5% và ±1 tuần của PM) được viết trực tiếp trong báo cáo. Các số liệu trong điều lệ lấy từ bước 2 và bước 3.

### Bước 2. Lập kế hoạch: WBS, lịch, chi phí, đưa vào MS Project

**2a. Sinh WBS và tính CPM**
```bash
python src/wbs.py
```
- WBS gồm 10 gói, 47 công việc và 8 mốc, kèm ước lượng 3 điểm (O/M/P), quan hệ trước–sau, vai trò, đơn giá và chi phí cố định. Tất cả khai báo trong `src/wbs.py`.
- Script tính CPM, rồi xuất:
  - `msproject/EWS_MSProject_Import.xlsx`;
  - `wbs_cpm.csv`, `wbs_pert.csv`, `wbs_assignments.csv`;
  - hình 14 (cây WBS).

**2b. Nhập vào MS Project và lưu baseline** (thao tác tay). Các bước dưới đây cũng có trong sheet `HuongDan` của file Excel.
1. File > New > Blank Project. Project > Project Information: **Start date = 07/09/2026**.
2. File > Options > Display > Currency: ký hiệu `₫`, 0 chữ số thập phân.
3. Nhập **Resources** trước: File > Open > chọn file Excel > New map > *Append to active project* > sheet `Resources`. Ánh xạ các cột Name, Initials, Group, Type, Max Units, Std. Rate.
4. Nhập **Tasks**: làm lại như trên, chọn sheet `Tasks`. Ánh xạ Name, Outline Level, Duration, Predecessors, Resource Names, Fixed Cost, Milestone. **Bỏ** cột ID và WBS.
5. Kiểm tra:
   - Format > Critical Tasks: ngày kết thúc phải là **25/12/2026**;
   - Project Information > Statistics: Cost khớp với cost baseline trong sheet `CPM`.
6. Project > Set Baseline > *Entire project*, rồi lưu thành `msproject/EWSProject.mpp`.

> Max Units phải ghi dạng `100%`; nếu ghi số `1`, MS Project hiểu là 1%. Nhà tài trợ có đơn giá 0 nên không tính vào chi phí dự án.

**2c. Kế hoạch nguồn lực, RACI, truyền thông** (cần đầu ra của bước 1 và 2a)
```bash
python src/governance.py
```
Đầu ra:
- `resource_plan.csv`, `raci.csv`, `communication_matrix.csv`;
- hình 22 (sơ đồ tổ chức) và hình 23 (heatmap phân bổ nguồn lực).

Script tự kiểm tra ba điều, và dừng với thông báo lỗi nếu có điều nào sai:
- không vai trò nào bị phân bổ quá 100%;
- mỗi dòng RACI có đúng một vai A và ít nhất một vai R;
- mọi bên liên quan đều có trong ma trận truyền thông.

### Bước 3. Định lượng rủi ro, theo dõi tiến độ, phục hồi, tài chính

Chạy **toàn bộ** `notebooks/03_pm_quant.ipynb` từ đầu đến cuối (Kernel > Restart & Run All). Notebook đọc kết quả của bước 0 và 2a, cùng danh sách rủi ro trong `src/risks.py`.

| Mục | Nội dung | Đầu ra |
|---|---|---|
| 1 | Nạp baseline: thời lượng, chi phí theo công việc (BAC = 775,6 tr) | |
| 2 | EMV từng rủi ro: $P \times (\overline{C} + \overline{d} \times c_{ngày})$ | `03_risk_emv.csv` |
| 3 | Monte Carlo 10.000 lần (Beta-PERT, kèm sự kiện rủi ro), chỉ số găng, độ nhạy, kiểm tra mức dự phòng | `03_mc_summary.csv`, `03_sensitivity.csv`, hình 15–17 |
| 4 | EVM và Earned Schedule tại 13/11/2026, dựa trên kịch bản giả lập R01, R03, R05 | `03_evm_status.csv`, `03_evm_weekly.csv`, hình 18 |
| 5 | Phương án rút ngắn tiến độ: thuật toán tham lam, mỗi bước chọn công việc găng có chi phí/ngày thấp nhất, tính cho mốc còn trễ (Go-live trước, rồi đóng dự án) | `03_crash_plan.csv` |
| 6 | Dữ liệu tiến độ để nhập vào MS Project | `03_msproject_status_1311.csv`, `03_evm_expected_msproject.csv` |
| 7 | Phân tích lợi ích – chi phí: NPV, IRR, B/C, hoàn vốn, tornado | `03_npv_cashflow.csv`, `03_npv_tornado.csv`, hình 19 |
| 8 | Tổng hợp các chỉ tiêu | `03_summary.csv` |

Bộ sinh số ngẫu nhiên được khởi tạo một lần bằng `np.random.default_rng(42)`. Vì mọi lần rút ngẫu nhiên dùng chung bộ này theo thứ tự các cell, phải chạy cả notebook mới ra đúng các số ở mục 6. Nếu chạy lại riêng một cell, kết quả sẽ lệch.

### Bước 4. Theo dõi và kiểm soát: cập nhật tiến độ trong MS Project

**Đóng MS Project** trước, rồi chạy:
```powershell
powershell -ExecutionPolicy Bypass -File src\msproject_status_update.ps1
```
Script điều khiển MS Project qua COM:
1. sao chép `EWSProject.mpp` thành `EWSProject_Status_1311.mpp`; file baseline **không bị sửa**;
2. ghi ngày bắt đầu, ngày kết thúc thực tế, % hoàn thành và chi phí cố định thực tế của từng công việc, lấy từ `03_msproject_status_1311.csv`;
3. đặt Status Date = 13/11/2026, tính lại và lưu file;
4. in BCWS/BCWP/ACWP của MS Project cạnh giá trị tính trong notebook. Cột chênh lệch phải xấp xỉ 0.

Sau đó mở file `_Status_1311.mpp` để chụp các màn hình dùng trong báo cáo (thao tác tay):
- Gantt có đường găng: `ms_gantt_critical.png`;
- Report > Costs > Earned Value Report: `ms_evm_report.png`;
- Cash Flow: `ms_cash_flow.png`;
- Resource Graph và Resource Sheet: thư mục `outputs/figures/MSProject/`.

### Bước 5. Sổ rủi ro và bảng tổng hợp cho báo cáo

Hai script này cần đầu ra của notebook 03, nên phải chạy sau bước 3:
```bash
python src/risks.py
python src/report_pm.py
```
- `risks.py`:
  - `risk_register.csv` (10 rủi ro: xác suất, tác động, chiến lược, người theo dõi, dấu hiệu cảnh báo sớm);
  - hình 20 (ma trận rủi ro).
- `report_pm.py`:
  - các bảng lịch trình, đường cơ sở chi phí, EVM, rút ngắn tiến độ, dòng tiền;
  - hình 21 (đường cơ sở chi phí).

### Bước 6. Tổng quan tài liệu (tùy chọn, cần Internet)

```bash
python src/literature.py
```
Script truy vấn API công khai của OpenAlex, không cần tài khoản. Nó lấy:
- bài báo gốc theo DOI;
- các tài liệu bài báo trích dẫn (backward snowballing);
- các công trình trích dẫn bài báo (forward snowballing).

Đầu ra:
- `report/references.bib`;
- `lit_references.csv`, `lit_citing_works.csv`;
- hình 24 (số trích dẫn theo năm).

OpenAlex cập nhật liên tục, nên khi chạy lại, số lượt trích dẫn sẽ khác. Cần cập nhật con số và ngày truy vấn trong báo cáo cho khớp.

### Bước 7. Đóng gói báo cáo (chỉ khi có thư mục `report/`)

```bash
python src/pack_report.py
```
Script tạo `dist/report_overleaf/` và `dist/report_overleaf.zip`, chỉ gồm các hình được báo cáo dùng. Tải file zip lên Overleaf để biên dịch.

**Về các file `.tex`:** script chỉ ghi bản sinh tự động vào `report/sections/_generated/` để đối chiếu, không ghi đè `report/sections/`. Riêng `report_pm.py` đã được đồng bộ câu chữ với báo cáo, nên với dữ liệu hiện tại `_generated/schedule_cost.tex` và `_generated/monitoring_evm.tex` giống hệt bản trong `report/sections/` (kiểm tra bằng `diff`). Khi dữ liệu nguồn thay đổi, chạy lại script rồi chép hai file đó sang `report/sections/`; nếu sửa câu chữ trong báo cáo thì sửa cả trong script. Hình và bảng CSV trong `outputs/` thì được ghi đè trực tiếp.

### Tóm tắt lệnh

```bash
# Bước 0
jupyter nbconvert --to notebook --execute --inplace notebooks/01_eda.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/02_modeling.ipynb
# Bước 1–2
python src/stakeholders.py
python src/wbs.py              # rồi nhập vào MS Project và lưu baseline (bước 2b)
python src/governance.py
# Bước 3
jupyter nbconvert --to notebook --execute --inplace notebooks/03_pm_quant.ipynb
# Bước 4 (Windows, đã đóng MS Project)
powershell -ExecutionPolicy Bypass -File src\msproject_status_update.ps1
# Bước 5–7
python src/risks.py
python src/report_pm.py
python src/literature.py       # tùy chọn
python src/pack_report.py      # nếu có report/
```

---

## 5. Sơ đồ phụ thuộc

```
data.csv ─► 01_eda ─► 02_modeling ─► 02_thresholds.csv ─────────────────┐
                                                                       │
stakeholders.py ─► stakeholder_register.csv ─┐                         │
                                             ├─► governance.py         │
wbs.py ─► wbs_cpm / wbs_pert / wbs_assignments ┤                         │
      └─► EWS_MSProject_Import.xlsx ─► [MS Project] ─► EWSProject.mpp  │
                                             │                         │
risks.py (danh sách RISKS) ──────────────────┴─► 03_pm_quant ◄─────────┘
                                                    │
                      ┌─────────────────────────────┼──────────────────────┐
                      ▼                             ▼                      ▼
     03_msproject_status_1311.csv        03_mc_* / 03_risk_emv     03_evm_* / 03_crash_plan
                      │                             │                / 03_npv_* / 03_summary
                      ▼                             ▼                      ▼
     msproject_status_update.ps1           risks.py (sổ rủi ro)       report_pm.py
                      ▼
     EWSProject_Status_1311.mpp ─► ảnh chụp ms_*.png
```

## 6. Kiểm tra kết quả

Sau khi chạy lại, các giá trị sau phải khớp với báo cáo. Phần lớn có trong `outputs/tables/03_summary.csv`.

| Hạng mục | Giá trị mong đợi | Lấy ở đâu |
|---|---|---|
| Lịch CPM | 80 ngày làm việc, kết thúc 25/12/2026 | `wbs_cpm.csv`, MS Project |
| Đường cơ sở chi phí (BAC) | 775,6 tr; dự phòng rủi ro 124,4 tr; tổng 900 tr | `wbs.py`, MS Project |
| Mô hình T1 | ROC-AUC 0,911; Recall 0,824; Precision 0,736; cảnh báo 35,9% | `02_summary.csv` |
| Tổng EMV | 51,6 tr | `03_risk_emv.csv` |
| Monte Carlo, tiến độ | P(xong ≤ 25/12) 8% chỉ tính bất định, 1% khi thêm rủi ro; P80 = 15/01/2027 | `03_mc_summary.csv` |
| Monte Carlo, chi phí | Dự phòng cần ở P80 là 126,5 tr; ngân sách 900 tr đạt mức tin cậy 79% | `03_mc_summary.csv` |
| EVM tại 13/11 | PV 510,8; EV 492,8; AC 525,0 tr; SPI 0,965; CPI 0,939; SPI(t) 0,945 | `03_evm_status.csv` |
| Dự báo | EAC 826,2 tr; kết thúc 31/12/2026 theo CPM, 01/01/2027 theo Earned Schedule | `03_evm_status.csv` |
| Rút ngắn tiến độ | 4 bước (7.2, 6.5, 7.3, 6.3), chi phí 18 tr; Go-live 18/12/2026, đóng dự án 25/12/2026; EAC sau phục hồi 844,2 tr | `03_crash_plan.csv` |
| Tài chính | NPV 7.624 tr; IRR 120%; B/C 2,48; hoàn vốn 1,62 năm; hòa vốn khi can thiệp thành công 10,1% | `03_npv_cashflow.csv` |
| MS Project và notebook | Chênh lệch BCWS/BCWP/ACWP ≈ 0 | Kết quả in ra ở bước 4 |

## 7. Thay đổi giả định và chạy lại

| Muốn thay đổi | Sửa ở đâu | Chạy lại từ |
|---|---|---|
| Công việc, thời lượng, quan hệ trước–sau, đơn giá, chi phí cố định | `src/wbs.py` | Bước 2a (nhập lại MS Project và lưu baseline mới) |
| Bên liên quan | `src/stakeholders.py` | Bước 1, rồi 2c |
| Xác suất, tác động, chiến lược rủi ro | danh sách `RISKS` trong `src/risks.py` | Bước 3 |
| Kịch bản tiến độ thực tế (rủi ro nào xảy ra, trễ bao nhiêu) | biến `ACT` trong notebook 03, mục 4 | Bước 3, rồi 4 |
| Ngày báo cáo | `STATUS_DAY` (ngày làm việc thứ 50) trong notebook 03 và `StatusDate` trong `msproject_status_update.ps1` | Bước 3, rồi 4 |
| Giả định tài chính (quy mô khóa, học phí, tỷ lệ can thiệp thành công, suất chiết khấu) | `BASE = dict(...)` trong notebook 03, mục 7 | Bước 3, rồi 5 |
| Số lần lặp, seed Monte Carlo | `DEADLINE, STATUS_DAY, N = 80, 50, 10_000` và `default_rng(42)` ở đầu notebook 03 | Bước 3 |

Sau khi chạy lại, so sánh bản trong `report/sections/_generated/` với bản chỉnh tay, rồi cập nhật các con số trong báo cáo và slide.

## 8. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `UnicodeEncodeError: 'charmap'` khi in tiếng Việt trên Windows | Đặt `PYTHONIOENCODING=utf-8` (PowerShell: `$env:PYTHONIOENCODING="utf-8"`) |
| Lệnh `conda` không có trong PATH | Gọi trực tiếp Python của môi trường, ví dụ `<thư mục Miniconda>\envs\ews-pm\python.exe src/wbs.py` |
| Script PowerShell báo "Hay dong ... trong MS Project" | Đóng file `EWSProject_Status_1311.mpp` trong MS Project rồi chạy lại |
| Max Units trong MS Project hiển thị 1% | Ghi lại thành `100%` trong sheet Resources |
| Số Monte Carlo khác báo cáo | Chạy lại toàn bộ notebook 03 (Restart & Run All), không chạy riêng từng cell |
| Ngày tháng nhập vào MS Project bị sai | Script đã chuyển ngày sang dạng `M/d/yyyy`; kiểm tra định dạng ngày (Region) của Windows |
