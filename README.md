# Quản lý dự án xây dựng hệ thống cảnh báo sớm sinh viên có nguy cơ bỏ học (EWS)

Bài tập lớn cuối kỳ học phần **Quản lý dự án Hệ thống Thông tin** (INT2045E 1), Trường Đại học Công nghệ – ĐHQGHN.

Dự án lập kế hoạch và kiểm soát việc triển khai một hệ thống cảnh báo sớm (Early Warning System – EWS) cho một trường đại học giả định khoảng 4.000 sinh viên, trong 16 tuần (07/09 – 25/12/2026) với ngân sách 900 triệu VNĐ. Phân tích dữ liệu và mô hình học máy được dùng làm bằng chứng khả thi, rồi chuyển thành phạm vi, tiêu chí nghiệm thu và rủi ro của dự án.

> Bối cảnh tổ chức và số liệu tiến độ thực tế (ngày báo cáo 13/11/2026) là **giả lập** để minh họa các kỹ thuật quản lý dự án.

## Dữ liệu

`data/data.csv`: bộ dữ liệu *Predict Students' Dropout and Academic Success* (UCI Machine Learning Repository), 4.424 sinh viên, 36 thuộc tính, phân cách bằng dấu `;`.

> Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). Predicting Student Dropout and Academic Success. *Data*, 7(11), 146.

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `data/` | Dữ liệu gốc |
| `notebooks/` | `01_eda` phân tích khám phá · `02_modeling` mô hình tại 3 mốc T0/T1/T2, ngưỡng, SHAP · `03_pm_quant` Monte Carlo, EMV, EVM, rút ngắn tiến độ, NPV |
| `src/` | Script sinh dữ liệu MS Project, bảng LaTeX và hình cho báo cáo (xem bên dưới) |
| `msproject/` | `EWSProject.mpp` (kế hoạch, đã lưu baseline) · `EWSProject_Status_1311.mpp` (đã cập nhật tiến độ tại 13/11) · `EWS_MSProject_Import.xlsx` (dữ liệu nhập) |
| `outputs/` | `figures/` hình, `tables/` bảng CSV, `models/` mô hình XGBoost đã huấn luyện |

Báo cáo LaTeX (`report/`), bản đóng gói cho Overleaf (`dist/`), bộ slide (`slides_deck/`) và bản sao lưu (`backups/`) chỉ lưu trên máy cá nhân, **không đưa lên repo** (đã khai báo trong `.gitignore`). Repo chứa dữ liệu, mã nguồn, notebook, file MS Project và các kết quả (hình, bảng, mô hình) dùng cho báo cáo.

## Các script trong `src/`

| File | Chức năng |
|---|---|
| `wbs.py` | WBS (10 gói, 47 công việc), ước lượng 3 điểm, vai trò, đơn giá; tính CPM; xuất file Excel để nhập MS Project |
| `stakeholders.py` | Sổ đăng ký 14 bên liên quan, lưới quyền lực – quan tâm, ma trận mức tham gia |
| `risks.py` | Sổ đăng ký 10 rủi ro; dữ liệu dùng chung với notebook 03 cho Monte Carlo và EMV |
| `governance.py` | Kế hoạch nguồn lực, RACI, ma trận truyền thông, sơ đồ tổ chức |
| `report_pm.py` | Bảng lịch trình, chi phí, EVM, phân tích tài chính cho báo cáo |
| `literature.py` | Lấy siêu dữ liệu tài liệu từ OpenAlex, sinh `references.bib` và thống kê trích dẫn |
| `msproject_status_update.ps1` | Điều khiển MS Project qua COM để nhập tiến độ thực tế tại 13/11 vào bản sao của file baseline |
| `pack_report.py` | Đóng gói báo cáo và các hình được dùng thành thư mục/zip cho Overleaf |

**Lưu ý về file `.tex`** (chỉ áp dụng trên máy có thư mục `report/`): báo cáo trong `report/sections/` đã được chỉnh tay. Các script chỉ ghi bản sinh tự động vào `report/sections/_generated/` để đối chiếu, không ghi đè bản chỉnh tay. Khi đổi dữ liệu nguồn, chạy lại script rồi chép phần số liệu thay đổi sang bản chỉnh tay. Hình (`outputs/figures/`) và bảng CSV (`outputs/tables/`) được cập nhật trực tiếp.

## Cài đặt

```bash
conda env create -f environment.yml
conda activate ews-pm
```

Cần thêm Microsoft Project (Windows) để mở file `.mpp` và chạy `msproject_status_update.ps1`.

## Quy trình chạy lại

Chạy từ thư mục gốc dự án, trong môi trường `ews-pm`:

1. `notebooks/01_eda.ipynb`, `notebooks/02_modeling.ipynb`: phân tích dữ liệu và huấn luyện mô hình.
2. `python src/wbs.py`: sinh dữ liệu WBS, nhập `msproject/EWS_MSProject_Import.xlsx` vào MS Project, lưu baseline.
3. `python src/stakeholders.py`
4. `notebooks/03_pm_quant.ipynb`: Monte Carlo, EMV, EVM, rút ngắn tiến độ, NPV.
5. `python src/risks.py`, `python src/governance.py`, `python src/report_pm.py`
6. `powershell -ExecutionPolicy Bypass -File src\msproject_status_update.ps1` (đóng MS Project trước khi chạy).
7. `python src/literature.py` (cần Internet; chỉ khi muốn cập nhật thống kê trích dẫn).
8. `python src/pack_report.py`: tạo `dist/report_overleaf.zip` (cần thư mục `report/` trên máy).

Trên Windows, nếu lệnh in ra lỗi mã hóa tiếng Việt, đặt `PYTHONIOENCODING=utf-8` trước khi chạy.

## Sản phẩm quản lý dự án

Báo cáo và slide (không có trong repo) trình bày đủ các tài liệu theo yêu cầu: Project Charter, Scope Statement, Stakeholder Register, WBS, lịch trình và biểu đồ Gantt (CPM/PERT), Cost Baseline, kế hoạch nguồn lực và RACI, Risk Register (định tính, EMV, Monte Carlo), Communication Matrix, EVM có Earned Schedule, phương án rút ngắn tiến độ, Project Dashboard và phân tích NPV/IRR.
