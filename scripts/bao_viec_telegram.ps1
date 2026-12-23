# Task Scheduler "THOC_BaoViecBanHang" (hằng ngày 06:35, tự chạy bù khi bật máy) chạy file này.
Set-Location "C:\Users\Admin\Thehungorganic.com"
& "C:\Users\Admin\AppData\Local\Python\bin\python.exe" "scripts\bao_viec_telegram.py" *>> "data\bao_viec_telegram.log"
