#!/usr/bin/env python3
"""Bộ ảnh combo 2 thùng 5kg cho TikTok Shop (28/12/2026). Ra: docs/assets/shopee/cam/combo-2/"""
import shutil
import tao_anh_cam_bieu_tet as b  # chạy lại bộ 2-3-4 thùng rồi dùng chung hàm
t, p = b.t, b.p
cu = t.OUT
t.OUT = t.ROOT / "docs/assets/shopee/cam/combo-2"
t.OUT.mkdir(parents=True, exist_ok=True)
b.chinh("donggoi-91", "01-anh-chinh.jpg", "Cam Đường Canh Biếu Tết", ["Combo 2 thùng", "Mỗi thùng 5kg"], "HTX Thế Hưng Organic · Vũ Lăng, Bắc Sơn, Lạng Sơn · Loại 1")
t.anh_tieu_de(p("donggoi-71"), "02-moi-nha-mot-thung.jpg", "Mỗi nhà biếu một thùng", "Combo 2 thùng 5kg, giao cùng một địa chỉ", cy=0.4)
for x in ("03-thung-in-san", "04-mong-nuoc", "05-kem-la", "06-vuon", "07-mua-yen-tam"):
    shutil.copy(cu / f"{x}.jpg", t.OUT)
