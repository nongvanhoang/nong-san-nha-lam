#!/usr/bin/env python3
"""Danh sách khách cần nhắn tuần này, đọc từ sổ đơn (không có sổ riêng).

    python scripts/danh_sach_cham_soc.py                 -> in danh sách
    python scripts/danh_sach_cham_soc.py --da-nhan "Chị Lan" --loai cam_on   -> ghi đã nhắn

Nhóm:
  cam_on    : đơn Zalo/FB/điện thoại đã gửi/giao 3–10 ngày trước -> hỏi đã nhận chưa, cảm ơn, xin nhận xét.
  mua_lai   : khách sắn dây, đơn sắn dây gần nhất cách 30–75 ngày -> nhắc mua lại.
  mua_cam   : khách từng mua cam; chỉ hiện từ tháng 10 đến tháng 1 (mùa cam) -> mời đặt mùa này.
Đơn sàn không nằm trong danh sách: sàn cấm kéo khách ra ngoài, sàn tự nhắc đánh giá.
Khách đã nhắn trong 21 ngày qua (data/cham_soc_log.csv) bị bỏ qua để không làm phiền.
"""
import argparse
import csv
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nsn_core import DATA_DIR, ORDERS_CSV, load_rows, parse_date  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

LOG = DATA_DIR / "cham_soc_log.csv"
KENH_SAN = {"shopee", "tiktok", "lazada"}
LOAI = ("cam_on", "mua_lai", "mua_cam")


def da_nhan_gan(ten, today, so_ngay=21):
    for r in load_rows(LOG):
        if r.get("customer", "").lower() == ten.lower():
            d = parse_date(r.get("date"))
            if d and (today - d).days < so_ngay:
                return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--da-nhan", help="tên khách vừa nhắn")
    ap.add_argument("--loai", choices=LOAI)
    a = ap.parse_args()
    today = date.today()
    if a.da_nhan:
        moi = not LOG.exists()
        with LOG.open("a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["date", "customer", "loai"])
            if moi:
                w.writeheader()
            w.writerow({"date": today.isoformat(), "customer": a.da_nhan, "loai": a.loai or ""})
        print(f"Đã ghi: nhắn {a.da_nhan} ({a.loai or '-'}) ngày {today:%d/%m}")
        return

    khach = {}
    for r in load_rows(ORDERS_CSV):
        if r.get("status") == "da_huy" or r.get("channel") in KENH_SAN:
            continue
        d = parse_date(r.get("date"))
        if not d:
            continue
        k = khach.setdefault(r["customer"], {"phone": r.get("phone", ""), "san": None, "cam": None, "gui": []})
        if r["product"].startswith("Cam"):
            k["cam"] = max(k["cam"] or d, d)
        else:
            k["san"] = max(k["san"] or d, d)
        if r.get("status") in ("da_gui", "da_giao"):
            k["gui"].append(d)

    nhom = {x: [] for x in LOAI}
    for ten, k in khach.items():
        if da_nhan_gan(ten, today):
            continue
        if any(3 <= (today - d).days <= 10 for d in k["gui"]):
            nhom["cam_on"].append((ten, k["phone"], max(k["gui"])))
        elif k["san"] and 30 <= (today - k["san"]).days <= 75:
            nhom["mua_lai"].append((ten, k["phone"], k["san"]))
        elif k["cam"] and today.month in (10, 11, 12, 1) and (today - k["cam"]).days > 60:
            nhom["mua_cam"].append((ten, k["phone"], k["cam"]))

    tieu_de = {"cam_on": "Cảm ơn + hỏi đã nhận hàng, xin nhận xét", "mua_lai": "Nhắc mua lại sắn dây",
               "mua_cam": "Mời đặt cam mùa này"}
    if not khach:
        print("Sổ chưa có đơn Zalo/FB/điện thoại nào → chưa có ai để chăm sóc. Ghi đơn vào sổ trước.")
        return
    tong = 0
    for x in LOAI:
        print(f"\n## {tieu_de[x]} ({len(nhom[x])})")
        for ten, sdt, d in sorted(nhom[x], key=lambda t: t[2]):
            print(f"- {ten} · {sdt} · lần gần nhất {d:%d/%m/%Y}")
        tong += len(nhom[x])
    print(f"\nTổng {tong} khách. Nhắn xong: --da-nhan \"tên\" --loai <nhóm> để tuần sau không nhắn lại.")


if __name__ == "__main__":
    main()
