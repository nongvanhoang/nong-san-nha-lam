#!/usr/bin/env python3
"""Chép đơn đặt trên web (bảng Notion "🧾 Đơn hàng web") vào sổ data/orders.csv và khớp trạng thái 2 chiều.

    python scripts/keo_don_web.py           -> ghi sổ
    python scripts/keo_don_web.py --thu     -> chỉ in số lượng, không ghi gì

Tự chạy: mỗi 30 phút cùng tác vụ THOC_NhacDonWeb, và đầu tin việc buổi sáng (bao_viec_telegram.py).
- Đơn thử (mã THU-) và đơn đã huỷ trước khi vào sổ: bỏ qua.
- Đơn có gói chưa niêm yết giá (sắn dây 5kg/10kg): chưa ghi. Chốt giá xong thì ghi bằng ghi_don.py với đúng "ma_don" WEB-...
- Trạng thái: bên nào đi xa hơn thì bên kia theo; huỷ ở một bên là huỷ cả hai.
Chỉ in mã đơn và con số, không in tên/SĐT/địa chỉ khách.
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nsn_core import ORDERS_CSV, add_order, load_rows, update_order_status  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DB = "449a464e-c06a-81d8-91bf-e252edee9a17"
CAM, SAN = "Cam Đường Canh", "Tinh Bột Sắn Dây Thế Hưng Bắc Sơn"
# mã hàng trên web -> (sản phẩm, gói, kg)
HANG = {
    "cam5": (CAM, "thùng 5kg", 5), "cam10": (CAM, "thùng 10kg", 10),
    "bi5": (CAM, "thùng 5kg Quả Bi", 5), "bi10": (CAM, "thùng 10kg Quả Bi", 10),
    "sd05": (SAN, "túi 0,5kg", 0.5), "hop05": (SAN, "hộp 500g", 0.5), "sd1": (SAN, "túi 1kg", 1),
    "hop1": (SAN, "hộp 1kg", 1), "sd2": (SAN, "túi 2kg", 2), "sd5": (SAN, "túi 5kg", 5), "sd10": (SAN, "túi 10kg", 10),
}
# hộp quà -> (mã cam, tiền phần cam, mã sắn dây); phần tiền còn lại tính cho sắn dây
QUA = {"qua-nho": ("cam5", 290000, "hop05"), "qua-lon": ("cam10", 550000, "hop1")}
BAC = {"🆕 Mới": 0, "📞 Đã gọi": 0, "📦 Đã đóng": 1, "🚚 Đã gửi": 2, "✅ Đã giao": 3, "❌ Huỷ": 9}
SO_BAC = {"moi": 0, "da_dong": 1, "da_gui": 2, "da_giao": 3, "da_huy": 9}
BAC_SO = {v: k for k, v in SO_BAC.items()}
BAC_NOTION = {1: "📦 Đã đóng", 2: "🚚 Đã gửi", 3: "✅ Đã giao", 9: "❌ Huỷ"}


def notion(path, method, body):
    token = os.environ.get("NOTION_TOKEN")
    if not token:
        raise RuntimeError("Thiếu NOTION_TOKEN")
    req = urllib.request.Request("https://api.notion.com/v1/" + path, json.dumps(body).encode(), method=method, headers={
        "Authorization": "Bearer " + token, "Notion-Version": "2022-06-28", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def doc_notion():
    out, body = [], {"page_size": 100, "sorts": [{"property": "Ngày đặt", "direction": "ascending"}]}
    while True:
        j = notion(f"databases/{DB}/query", "POST", body)
        out += j["results"]
        if not j.get("has_more"):
            return out
        body["start_cursor"] = j["next_cursor"]


def chu(p):
    """Chữ trong 1 ô Notion, gộp 1 dòng; bỏ ký tự đầu mà Excel hiểu là công thức."""
    t = "".join(x["plain_text"] for x in p.get("rich_text") or p.get("title") or [])
    return re.sub(r"\s+", " ", t).strip().lstrip("=+-@").replace("|", "/")


def tach_mon(du_lieu):
    """[[id, số gói, giá], …] -> [(sản phẩm, gói, kg/gói, số gói, giá/gói, ghi chú)]; None nếu còn món chưa có giá."""
    dong = []
    for ma, n, gia in du_lieu:
        if gia is None:
            return None
        if ma in QUA:
            cam, tien_cam, san = QUA[ma]
            for m, g in ((cam, tien_cam), (san, gia - tien_cam)):
                dong.append((*HANG[m], n, g, "hộp quà Tết"))
        else:
            dong.append((*HANG[ma], n, gia, ""))
    return dong


def keo(thu=False):
    """Trả số liệu: ghi = đơn vừa vào sổ, cho_gia = mã còn chờ giá, cho_goi = số đơn còn 🆕 Mới, khop = số lần khớp trạng thái."""
    kq = {"ghi": [], "cho_gia": [], "cho_goi": 0, "khop": 0, "loi": []}
    so = {r["ma_don"]: r.get("status") or "moi" for r in load_rows(ORDERS_CSV) if r.get("ma_don")}
    for tr in doc_notion():
        p = tr["properties"]
        ma = chu(p["Mã đơn"])
        if not ma.startswith("WEB-"):
            continue
        tt_web = (p["Trạng thái"]["select"] or {}).get("name", "🆕 Mới")
        bac = BAC.get(tt_web, 0)
        kq["cho_goi"] += tt_web == "🆕 Mới"
        try:
            if ma not in so:
                if bac == 9:
                    continue
                dong = tach_mon(json.loads("".join(x["plain_text"] for x in p["Dữ liệu"]["rich_text"])))
                if dong is None:
                    kq["cho_gia"].append(ma)
                    continue
                kq["ghi"].append(ma)
                if thu:
                    continue
                ngay = datetime.fromisoformat(p["Ngày đặt"]["date"]["start"].replace("Z", "+00:00"))
                ngay = ngay.astimezone(timezone(timedelta(hours=7))).date().isoformat()
                tra = "chuyen_khoan" if (p["Thanh toán"]["select"] or {}).get("name") == "Chuyển khoản" else "cod"
                chung = [f"TT:{tra}", f"ship:{p['Phí ship']['number'] or 0:g}", "đơn web, gọi xác nhận trước khi đóng"]
                if chu(p["Còn phải báo"]):
                    chung.append("còn phải báo khách: " + chu(p["Còn phải báo"]))
                if chu(p["Ghi chú"]):
                    chung.append(chu(p["Ghi chú"]))
                dia_chi = ", ".join(x for x in (chu(p["Địa chỉ"]), (p["Tỉnh/thành"]["select"] or {}).get("name", "")) if x)
                for sp, goi, kg, n, gia, them in dong:
                    add_order(date_str=ngay, customer=chu(p["Tên khách"]) or "Khách web", product=sp, qty=round(kg * n, 3),
                              unit_price=round(gia / kg, 2), channel="web", status=BAC_SO[bac],
                              phone=p["Số điện thoại"]["phone_number"] or "", address=dia_chi,
                              note=f"[{goi} x{n:g}] " + " · ".join(chung + ([them] if them else [])), ma_don=ma)
                so[ma] = BAC_SO[bac]
            bac_so, sua = SO_BAC.get(so[ma], 0), {}
            if bac_so != bac:
                kq["khop"] += 1
            if bac > bac_so and not thu:
                update_order_status(ma, BAC_SO[bac])
            elif bac_so > bac:
                sua["Trạng thái"] = {"select": {"name": BAC_NOTION[bac_so]}}
            if not p["Đã vào sổ"]["checkbox"]:
                sua["Đã vào sổ"] = {"checkbox": True}
            if sua and not thu:
                notion("pages/" + tr["id"], "PATCH", {"properties": sua})
        except Exception as e:  # 1 đơn lỗi không được chặn các đơn sau
            kq["loi"].append(f"{ma}: {type(e).__name__} {e}")
    return kq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thu", action="store_true")
    a = ap.parse_args()
    kq = keo(a.thu)
    print(("[THỬ] " if a.thu else "") + f"vào sổ {len(kq['ghi'])} · chờ giá {len(kq['cho_gia'])} · chưa gọi {kq['cho_goi']} · khớp trạng thái {kq['khop']}")
    for x in kq["loi"]:
        print("LỖI", x)
    sys.exit(1 if kq["loi"] else 0)


if __name__ == "__main__":
    main()
