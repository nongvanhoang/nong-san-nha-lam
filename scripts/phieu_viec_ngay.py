#!/usr/bin/env python3
"""Phiếu việc trong ngày từ sổ đơn: cần hái/đóng bao nhiêu, gửi đơn nào trước, danh sách địa chỉ.

    python scripts/phieu_viec_ngay.py            -> in ra + lưu data/phieu_viec/YYYY-MM-DD.md
    python scripts/phieu_viec_ngay.py --khong-luu

Đơn sàn (shopee/tiktok/lazada) phải giao cho bên vận chuyển trong 2 ngày kể từ ngày đặt,
nên đơn sàn đã 1 ngày trở lên được đẩy lên đầu và gắn GẤP. File phiếu có tên/SĐT/địa chỉ khách
nên nằm trong data/phieu_viec/ (đã .gitignore), không đưa lên GitHub.
"""
import argparse
import re
import sys
from collections import OrderedDict, defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nsn_core import DATA_DIR, ORDERS_CSV, load_rows, parse_date  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

KENH_SAN = {"shopee", "tiktok", "lazada"}
MO = {"moi", "da_dong"}


def goi_cua(note: str):
    m = re.match(r"\[(.+?) x([\d.]+)\]", note or "")
    return (m.group(1), float(m.group(2))) if m else (None, None)


def thanh_toan(note: str):
    m = re.search(r"TT:(\w+)", note or "")
    return m.group(1) if m else ""


def tao_phieu():
    """Trả (nội dung phiếu markdown, số liệu tổng không có thông tin khách)."""
    today = date.today()
    don = OrderedDict()
    for r in load_rows(ORDERS_CSV):
        if r.get("status") not in MO:
            continue
        ma = r.get("ma_don") or f"(không mã) {r.get('date')} {r.get('customer')}"
        don.setdefault(ma, []).append(r)

    L = [f"# Phiếu việc {today.strftime('%d/%m/%Y')}", ""]
    if not don:
        L.append("Không có đơn nào đang chờ đóng/gửi. Nếu thực tế có đơn mà sổ trống → dán tin nhắn đơn cho Claude để ghi sổ.")
        return "\n".join(L), {"so_don": 0, "kg": {}, "gap": 0, "thu_ho": 0.0}

    can_dong = defaultdict(float)
    kg_tong = defaultdict(float)
    ds = []
    for ma, rows in don.items():
        r0 = rows[0]
        d0 = parse_date(r0.get("date")) or today
        tuoi = (today - d0).days
        kenh = r0.get("channel", "")
        gap = kenh in KENH_SAN and tuoi >= 1
        tien = sum(float(x.get("qty") or 0) * float(x.get("unit_price_vnd") or 0) for x in rows)
        mon = []
        for x in rows:
            goi, so = goi_cua(x.get("note"))
            ten = "Cam" if x["product"].startswith("Cam") else "Sắn dây"
            if r0.get("status") == "moi" and goi:
                can_dong[f"{ten} — {goi}"] += so
            if r0.get("status") == "moi":
                kg_tong[ten] += float(x.get("qty") or 0)
            mon.append(f"{so:g} x {goi} {ten}" if goi else f"{float(x['qty']):g}kg {ten}")
        ds.append((0 if gap else 1, d0, ma, r0, tuoi, kenh, gap, tien, mon))
    ds.sort(key=lambda t: (t[0], t[1]))

    L += ["## 1. Cần hái / đóng hôm nay (đơn trạng thái Mới)", ""]
    if kg_tong:
        for k, v in kg_tong.items():
            L.append(f"- **{k}: {v:g} kg**" + (" (hái theo đơn)" if k == "Cam" else ""))
        for k, v in sorted(can_dong.items()):
            L.append(f"  - {k}: {v:g} gói")
    else:
        L.append("- Không có đơn mới, chỉ còn đơn đã đóng chờ gửi.")

    L += ["", "## 2. Thứ tự gửi (GẤP = đơn sàn sắp quá hạn 2 ngày)", "",
          "| # | Mã | Khách | Kênh | Đặt | Món | Tiền hàng | TT | Trạng thái |", "|---|---|---|---|---|---|---|---|---|"]
    for i, (_, d0, ma, r0, tuoi, kenh, gap, tien, mon) in enumerate(ds, 1):
        nhan = ("🔴 GẤP " if gap else "") + ("đã đóng" if r0.get("status") == "da_dong" else "mới")
        L.append(f"| {i} | {ma} | {r0.get('customer')} | {kenh} | {d0.strftime('%d/%m')} ({tuoi} ngày) | "
                 f"{'; '.join(mon)} | {tien:,.0f}đ | {thanh_toan(r0.get('note'))} | {nhan} |")

    zalo = [t for t in ds if t[5] not in KENH_SAN]
    if zalo:
        L += ["", "## 3. Địa chỉ tạo vận đơn (đơn Zalo/Facebook/điện thoại — đơn sàn in tem trên app sàn)", ""]
        for _, d0, ma, r0, tuoi, kenh, gap, tien, mon in zalo:
            tt = thanh_toan(r0.get("note"))
            thu_ho = f" · THU HỘ {tien:,.0f}đ (+ ship nếu khách trả)" if tt == "cod" else ""
            L.append(f"- {ma} · {r0.get('customer')} · {r0.get('phone')} · {r0.get('address')} · {'; '.join(mon)}{thu_ho}")

    L += ["", "## 4. Sau khi làm", "",
          "- Đóng xong: nhắn Claude \"đã đóng DH-...\" · Gửi xong: \"đã gửi DH-... mã vận đơn ...\".",
          "- Quay video lúc đóng thùng cam (để xử lý khiếu nại dập/hỏng)."]
    so_lieu = {"so_don": len(ds), "kg": dict(kg_tong), "gap": sum(1 for t in ds if t[6]),
               "thu_ho": sum(t[7] for t in zalo if thanh_toan(t[3].get("note")) == "cod")}
    return "\n".join(L), so_lieu


def luu_phieu(out):
    today = date.today()
    thu_muc = DATA_DIR / "phieu_viec"
    thu_muc.mkdir(exist_ok=True)
    (thu_muc / f"{today.isoformat()}.md").write_text(out + "\n", encoding="utf-8")
    return f"data/phieu_viec/{today.isoformat()}.md"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--khong-luu", action="store_true")
    a = ap.parse_args()
    out, _ = tao_phieu()
    print(out)
    if not a.khong_luu:
        print(f"\n(Đã lưu {luu_phieu(out)})")


if __name__ == "__main__":
    main()
