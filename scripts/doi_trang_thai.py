#!/usr/bin/env python3
"""Đổi trạng thái 1 hoặc nhiều mã đơn: moi -> da_dong -> da_gui -> da_giao (hoặc da_huy).

    python scripts/doi_trang_thai.py da_gui DH-261224-01 DH-261224-02 --ghi-chu "VTP 1234567"
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nsn_core import STATUS_LABELS, STATUSES, update_order_status  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Đổi trạng thái đơn")
    ap.add_argument("trang_thai", choices=STATUSES)
    ap.add_argument("ma_don", nargs="+")
    ap.add_argument("--ghi-chu", default="", help="vd mã vận đơn, lý do huỷ")
    a = ap.parse_args()
    loi = 0
    for ma in a.ma_don:
        try:
            rows = update_order_status(ma, a.trang_thai, a.ghi_chu)
            print(f"{ma}: {STATUS_LABELS[a.trang_thai]} ({len(rows)} món, {rows[0]['customer']})")
        except ValueError as e:
            loi += 1
            print(f"{ma}: LỖI — {e}")
    sys.exit(1 if loi else 0)


if __name__ == "__main__":
    main()
