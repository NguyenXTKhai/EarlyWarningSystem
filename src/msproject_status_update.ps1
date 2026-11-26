# Cap nhat tien do thuc te tai ngay bao cao 13/11/2026 vao ban sao cua file MS Project.
# Dau vao : outputs/tables/03_msproject_status_1311.csv (sinh boi notebooks/03_pm_quant.ipynb)
# Dau ra  : msproject/EWSProject_Status_1311.mpp (file baseline EWSProject.mpp giu nguyen)
# Chay    : powershell -ExecutionPolicy Bypass -File src\msproject_status_update.ps1   (dong MS Project truoc)
$ErrorActionPreference = "Stop"
$root   = Split-Path -Parent $PSScriptRoot
$base   = Join-Path $root "msproject\EWSProject.mpp"
$target = Join-Path $root "msproject\EWSProject_Status_1311.mpp"
$csv    = Join-Path $root "outputs\tables\03_msproject_status_1311.csv"
$expect = Join-Path $root "outputs\tables\03_evm_expected_msproject.csv"
$inv    = [Globalization.CultureInfo]::InvariantCulture

function Get-ProjectApp {
    if (-not (Get-Process WINPROJ -ErrorAction SilentlyContinue)) {
        $exe = (Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\WINPROJ.EXE").'(default)'
        Start-Process $exe
    }
    for ($i = 0; $i -lt 60; $i++) {
        try { $a = New-Object -ComObject MSProject.Application; $a.DisplayAlerts = $false; return $a }
        catch { Start-Sleep -Seconds 2 }
    }
    throw "Khong ket noi duoc MS Project"
}
function To-ProjDate([string]$iso, [string]$time) {
    # MS Project nhan chuoi ngay theo dinh dang M/d/yyyy cua may
    ([datetime]::ParseExact($iso, "yyyy-MM-dd", $inv)).ToString("M/d/yyyy", $inv) + " " + $time
}

$app = Get-ProjectApp
foreach ($pj in @($app.Projects)) {
    if ($pj.FullName -eq $target) { throw "Hay dong $target trong MS Project truoc khi chay" }
}
Copy-Item $base $target -Force
$null = $app.FileOpenEx($target, $false)
$p = $app.ActiveProject
if ($p.FullName -ne $target) { throw "Mo file that bai" }

$byWbs = @{}
foreach ($t in $p.Tasks) { if ($t) { $byWbs[$t.WBS] = $t } }

$rows = Import-Csv $csv -Encoding UTF8
foreach ($r in $rows) {
    $t = $byWbs[$r.WBS]
    if (-not $t) { throw "Khong tim thay WBS $($r.WBS)" }
    $fc = [double]::Parse($r.FixedCost, $inv)
    if ([math]::Abs($t.FixedCost - $fc) -gt 1) { $t.FixedCost = $fc }
    if ($t.Milestone) { $t.PercentComplete = 100; continue }
    $t.ActualStart = To-ProjDate $r.ActualStart "8:00 AM"
    if ($r.ActualFinish) { $t.ActualFinish = To-ProjDate $r.ActualFinish "5:00 PM" }
    else { $t.PercentComplete = [int]$r.PctComplete }
}
$p.StatusDate = "11/13/2026 5:00 PM"
$app.CalculateAll()
$app.FileSave()

# Doi chieu voi notebook
$s = $p.ProjectSummaryTask
$exp = @{}; Import-Csv $expect -Encoding UTF8 | ForEach-Object { $exp[$_.PSObject.Properties.Value[0]] = [double]$_.VND }
"{0,-6} {1,16} {2,16} {3,10}" -f "Chi so", "MS Project", "Notebook", "Lech"
foreach ($k in "BCWS", "BCWP", "ACWP") {
    $v = [double]$s.$k
    "{0,-6} {1,16:N0} {2,16:N0} {3,10:N0}" -f $k, $v, $exp[$k], ($v - $exp[$k])
}
"SPI = {0:N3} | CPI = {1:N3} | EAC = {2:N0} | % Complete = {3}% | Finish du bao = {4:dd/MM/yyyy}" -f `
    ($s.BCWP / $s.BCWS), ($s.BCWP / $s.ACWP), [double]$s.EAC, $s.PercentComplete, $p.ProjectFinish
"Da luu: $target"
