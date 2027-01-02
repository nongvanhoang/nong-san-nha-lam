#!/usr/bin/env python3
"""Ghi 1 đơn (nhiều món) vào sổ đơn data/orders.csv, dùng chung nsn_core.add_order.

Dùng cho agent "thoc-nhan-don": đọc tin nhắn Zalo/ảnh chụp -> dựng JSON -> chạy script này.

    python scripts/ghi_don.py --json "{...}"      (hoặc --file don.json)
    python scripts/ghi_don.py --json "{...}" --thu   (chỉ in ra, KHÔNG ghi)

JSON:
{
  "customer": "Chị Lan", "phone": "09xx", "address": "số nhà, xã/phường, tỉnh",
  "channel": "zalo",                 # facebook|zalo|shopee|lazada|tiktok|offline|web
  "date": "2026-12-24",              # bỏ trống = hôm nay
  "thanh_toan": "cod",               # cod|chuyen_khoan|da_tra|san
  "phi_ship": "khach_tra",           # khach_tra|shop_tra|freeship_san (không bắt buộc)
  "hen_giao": "trước 26/1",          # không bắt buộc
  "note": "biếu Tết, gói kỹ",
  "items": [
    {"san_pham": "cam", "goi": "thùng 10kg", "so_goi": 2, "gia_moi_goi": 500000},
    {"san_pham": "san_day", "goi": "hộp 500g", "so_goi": 1}
  ]
}
- Sổ luôn quy ra kg: 2 thùng 10kg -> qty 20 kg, đơn giá = giá mỗi gói / 10.
- Thiếu gia_moi_goi: kênh zalo/facebook/offline/web lấy giá trong data/products.json;
  kênh sàn (shopee/tiktok/lazada) BẮT BUỘC ghi giá (giá sàn khác giá web).
- Trùng (cùng khách + cùng ngày + cùng món) thì dừng, trừ khi thêm --cho-trung.
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nsn_core import CHANNELS, ORDERS_CSV, add_order, load_products, load_rows, next_order_code  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SAN_PHAM = {
    "cam": ("cam-duong-canh", "Cam Đường Canh"),
    "san_day": ("tinh-bot-san-day", "Tinh Bột Sắn Dây Thế Hưng Bắc Sơn"),
}
KENH_SAN = {"shopee", "tiktok", "lazada"}
THANH_TOAN = {"cod", "chuyen_khoan", "da_tra", "san"}


def kg_cua_goi(goi: str) -> float:
    s = goi.lower().replace(",", ".")
    m = re.search(r"(\d+(?:\.\d+)?)\s*kg", s)
    if m:
        return float(m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\s*g\b", s)
    if m:
        return float(m.group(1)) / 1000
    raise ValueError(f"Không đọc được số kg trong gói '{goi}' (cần dạng 'thùng 10kg', 'hộp 500g')")


def gia_web(product_id: str, goi: str):
    kg = kg_cua_goi(goi)
    loai = goi.lower().split()[0]  # túi / hộp / thùng
    for p in load_products().get("products", []):
        if p["id"] != product_id:
            continue
        for v in p.get("variants", []):
            pk = v.get("package", "")
            if ("quả bi" in pk.lower()) != ("bi" in goi.lower().split()):  # cam không ghi cỡ thì hiểu là Quả Vừa
                continue
            pk = pk.split(", ")[-1]  # "Quả Vừa, thùng 5kg" -> "thùng 5kg"
            try:
                if pk.lower().split()[0] == loai and abs(kg_cua_goi(pk) - kg) < 1e-9:
                    return v.get("price_vnd")
            except ValueError:
                continue
    return None


def main():
    ap = argparse.ArgumentParser(description="Ghi 1 đơn nhiều món vào sổ")
    ap.add_argument("--json")
    ap.add_argument("--file")
    ap.add_argument("--thu", action="store_true", help="Chỉ in thử, không ghi")
    ap.add_argument("--cho-trung", action="store_true", help="Vẫn ghi dù giống 1 đơn đã có")
    a = ap.parse_args()
    if not a.json and not a.file:
        ap.error("Cần --json hoặc --file")
    d = json.loads(a.json) if a.json else json.loads(Path(a.file).read_text(encoding="utf-8"))

    customer = (d.get("customer") or "").strip()
    channel = (d.get("channel") or "").strip().lower()
    ngay = d.get("date") or date.today().isoformat()
    thieu = []
    if not customer:
        thieu.append("tên khách")
    if channel not in CHANNELS:
        thieu.append(f"kênh ({'/'.join(CHANNELS)})")
    if not d.get("items"):
        thieu.append("món hàng")
    if channel not in KENH_SAN:
        if not d.get("phone"):
            thieu.append("SĐT")
        if not d.get("address"):
            thieu.append("địa chỉ giao")
    tt = (d.get("thanh_toan") or ("san" if channel in KENH_SAN else "")).lower()
    if tt not in THANH_TOAN:
        thieu.append("cách thanh toán (cod/chuyen_khoan/da_tra)")

    dong = []
    for it in d.get("items", []):
        sp = SAN_PHAM.get(it.get("san_pham"))
        if not sp:
            thieu.append(f"sản phẩm '{it.get('san_pham')}' (cam|san_day)")
            continue
        goi = it.get("goi") or ""
        so_goi = float(it.get("so_goi") or 0)
        if not goi or so_goi <= 0:
            thieu.append(f"quy cách/số gói của {sp[1]}")
            continue
        kg = kg_cua_goi(goi)
        gia = it.get("gia_moi_goi")
        if gia in (None, ""):
            if channel in KENH_SAN:
                thieu.append(f"giá sàn của {goi} {sp[1]}")
                continue
            gia = gia_web(sp[0], goi)
            if gia is None:
                thieu.append(f"giá {goi} {sp[1]} (products.json chưa có, hỏi chủ shop)")
                continue
        dong.append({"product": sp[1], "goi": goi, "so_goi": so_goi, "qty": round(kg * so_goi, 3),
                     "unit_price": round(float(gia) / kg, 2), "tien": float(gia) * so_goi})

    if thieu:
        print("CHƯA GHI — còn thiếu: " + "; ".join(thieu))
        sys.exit(2)

    if not a.cho_trung:
        cu = [r for r in load_rows(ORDERS_CSV)
              if r.get("customer", "").strip().lower() == customer.lower() and r.get("date") == ngay
              and r.get("status") != "da_huy"]
        for x in dong:
            if any(r.get("product") == x["product"] and abs(float(r.get("qty") or 0) - x["qty"]) < 1e-6 for r in cu):
                print(f"CHƯA GHI — có vẻ TRÙNG: {customer} đã có đơn {x['product']} {x['qty']}kg ngày {ngay}. "
                      "Hỏi chủ shop; nếu đúng là đơn thứ 2 thì chạy lại với --cho-trung.")
                sys.exit(3)

    ghi_chu = [f"TT:{tt}"]
    for k, nhan in (("phi_ship", "ship"), ("hen_giao", "hẹn"), ("note", "")):
        if d.get(k):
            ghi_chu.append(f"{nhan}:{d[k]}" if nhan else str(d[k]))
    ma = d.get("ma_don") or next_order_code(ngay)
    tong = sum(x["tien"] for x in dong)
    print(f"{'[THỬ] ' if a.thu else ''}Mã {ma} · {customer} · {channel} · {ngay} · {tt}")
    for x in dong:
        print(f"  - {x['so_goi']:g} x {x['goi']} {x['product']} = {x['qty']:g} kg · {x['tien']:,.0f}đ")
    print(f"  Tổng tiền hàng: {tong:,.0f}đ")
    if a.thu:
        return
    for x in dong:
        add_order(date_str=ngay, customer=customer, product=x["product"], qty=x["qty"], unit="kg",
                  unit_price=x["unit_price"], channel=channel, status="moi",
                  phone=d.get("phone", ""), address=d.get("address", ""),
                  note=f"[{x['goi']} x{x['so_goi']:g}] " + " · ".join(ghi_chu), ma_don=ma)
    print("Đã ghi vào sổ.")


if __name__ == "__main__":
    main()
