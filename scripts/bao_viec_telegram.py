#!/usr/bin/env python3
"""Tự báo việc bán hàng lên nhóm Telegram (task Windows chạy hằng ngày).

    python scripts/bao_viec_telegram.py           -> sáng: tóm tắt phiếu việc + lưu phiếu chi tiết trên máy
    python scripts/bao_viec_telegram.py --thu      -> in ra, không gửi

Chỉ gửi CON SỐ (số đơn, kg cần hái, đơn gấp, tiền thu hộ, số khách cần nhắn) — không gửi tên/SĐT/địa chỉ
khách lên Telegram. Phiếu chi tiết nằm trên máy: data/phieu_viec/YYYY-MM-DD.md.
Thứ Hai thêm dòng chăm sóc khách. Mùa cam (tháng 11–1) mà 3 ngày không có đơn mới trong sổ -> nhắc ghi đơn.
Token: biến môi trường TELEGRAM_BOT_TOKEN; nhóm: data/telegram_config.json (chat_id, thread_id) như gui_bai_telegram.js.
"""
import argparse
import json
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from keo_don_web import keo  # noqa: E402
from nsn_core import BASE_DIR, DATA_DIR, ORDERS_CSV, load_rows, parse_date  # noqa: E402
from phieu_viec_ngay import luu_phieu, tao_phieu  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

CHAT_MAC_DINH = -1004384456936  # giống gui_bai_telegram.js


def gui(text):
    import os
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("Thiếu TELEGRAM_BOT_TOKEN")
    cfg = {}
    p = DATA_DIR / "telegram_config.json"
    if p.exists():
        cfg = json.loads(p.read_text(encoding="utf-8"))
    body = {"chat_id": cfg.get("chat_id", CHAT_MAC_DINH), "text": text}
    if cfg.get("thread_id"):
        body["message_thread_id"] = cfg["thread_id"]
    data = urllib.parse.urlencode(body).encode()
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data, timeout=30) as r:
        if not json.loads(r.read()).get("ok"):
            raise SystemExit("Telegram từ chối tin")


def dem_cham_soc():
    out = subprocess.run([sys.executable, str(BASE_DIR / "scripts" / "danh_sach_cham_soc.py")],
                         capture_output=True, text=True, encoding="utf-8")
    dong = [l for l in out.stdout.splitlines() if l.startswith("## ")]
    return dong, out.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu", action="store_true")
    a = ap.parse_args()
    today = date.today()
    web = []
    try:  # chép đơn web vào sổ trước khi lập phiếu; lỗi mạng thì vẫn gửi tin việc như thường
        kq = keo(a.thu)
        if kq["cho_goi"]:
            web.append(f"🧾 {kq['cho_goi']} đơn web chưa gọi khách (xem bảng Đơn hàng web trong Notion)")
        if kq["cho_gia"]:
            web.append(f"🧾 {len(kq['cho_gia'])} đơn web chờ báo giá gói lớn, chưa vào sổ")
        if kq["loi"]:
            web.append(f"⚠️ {len(kq['loi'])} đơn web chưa vào sổ được, hỏi Claude \"kiểm tra đơn web\"")
    except Exception as e:
        print("Lỗi kéo đơn web:", e)
        web.append("⚠️ Sáng nay chưa đọc được đơn web, xem bảng Đơn hàng web trong Notion.")
    noi_dung, so = tao_phieu()
    duong_dan = luu_phieu(noi_dung)

    L = [f"📦 Việc bán hàng {today:%d/%m}"]
    if so["so_don"]:
        L.append(f"• {so['so_don']} đơn đang chờ đóng/gửi" + (f" — 🔴 {so['gap']} đơn sàn GẤP (quá hạn là bị phạt)" if so["gap"] else ""))
        for k, v in so["kg"].items():
            L.append(f"• Cần {'hái' if k == 'Cam' else 'lấy'} {k}: {v:g} kg")
        if so["thu_ho"]:
            L.append(f"• Tiền thu hộ đơn Zalo/web: {so['thu_ho']:,.0f}đ")
        L.append(f"• Chi tiết + địa chỉ: mở {duong_dan} trên máy, hoặc hỏi Claude \"phiếu việc hôm nay\"")
    else:
        L.append("• Sổ không có đơn chờ gửi.")
    L += web

    gan_nhat = max((parse_date(r.get("date")) for r in load_rows(ORDERS_CSV) if r.get("date")), default=None)
    if today.month in (11, 12, 1) and (gan_nhat is None or (today - gan_nhat).days >= 3):
        L.append("⚠️ Mùa cam mà 3 ngày nay sổ không có đơn mới. Có đơn thì dán tin nhắn đơn cho Claude để ghi, kẻo sót.")

    if today.weekday() == 0:
        dong, raw = dem_cham_soc()
        if dong:
            L.append("💬 Chăm sóc khách tuần này: " + " · ".join(d[3:] for d in dong))
            L.append("  Hỏi Claude \"tuần này nhắn ai\" để có tin soạn sẵn.")
    text = "\n".join(L)
    print(text)
    if not a.thu:
        gui(text)
        print("Đã gửi Telegram.")


if __name__ == "__main__":
    main()
