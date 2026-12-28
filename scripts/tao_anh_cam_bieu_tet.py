#!/usr/bin/env python3
"""Bộ ảnh vuông cho sản phẩm "Combo nhiều thùng 5kg biếu Tết" trên sàn (28/12/2026).
Chỉ ảnh thật, không giá, không SĐT/Zalo. Ra: docs/assets/shopee/cam/bieu-tet/"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import tao_bo_anh_san as t
import tao_bo_anh_cam as c
from PIL import Image, ImageDraw
t.OUT = t.ROOT / "docs/assets/shopee/cam/bieu-tet"
t.OUT.mkdir(parents=True, exist_ok=True)
N, f, p = t.N, t.f, c.p

def chinh(ten_anh, ra, tieu, nhans, duoi, cy=0.55):
    band = 300
    im = Image.new("RGB", (N, N), t.KEM)
    im.paste(t.vuong(t.lam_dep(Image.open(p(ten_anh)), sang=1.05, mau=1.08), N, N - band, cy=cy), (0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, N - band, N, N - band + 8), fill=t.XANH)
    t.chu_giua(d, N - band + 34, tieu, f(58), t.XANH)
    ft = f(34)
    tong = sum(d.textlength(x, font=ft) + 44 for x in nhans) + 18 * (len(nhans) - 1)
    x = (N - tong) / 2
    for s in nhans:
        x = t.nhan(d, x, N - band + 132, s, ft) + 18
    t.chu_giua(d, N - 66, duoi, f(28, False), (110, 100, 80))
    t.logo(im)
    im.save(t.OUT / ra, quality=92)

chinh("donggoi-91", "01-anh-chinh.jpg", "Cam Đường Canh Biếu Tết", ["2 thùng", "3 thùng", "4 thùng", "Mỗi thùng 5kg"], "HTX Thế Hưng Organic · Vũ Lăng, Bắc Sơn, Lạng Sơn · Loại 1")
a = t.anh_tieu_de
a(p("donggoi-71"), "02-moi-nha-mot-thung.jpg", "Mỗi nhà biếu một thùng", "Combo 2 · 3 · 4 thùng 5kg, giao cùng một địa chỉ", cy=0.4)
a(p("donggoi-82"), "03-thung-in-san.jpg", "Thùng carton in sẵn", "Gọn gàng, mang biếu được ngay", cy=0.8)  # KHÔNG dùng ảnh 81, 83-85: lộ số điện thoại
a(p("quarienglai-14"), "04-mong-nuoc.jpg", "Mọng nước, ngọt đậm", "Vỏ mỏng, bóc bằng tay", cy=0.45, sang=1.03)
a(p("donggoi-96"), "05-kem-la.jpg", "Quả bi đều, kèm lá tươi", "Chọn quả tại vườn, đóng thùng trong ngày", cy=0.6)
a(p("vuon-45"), "06-vuon.jpg", "Vườn dưới núi đá vôi", "Vườn VietGAP · Bắc Sơn, Lạng Sơn", cy=0.5)
for n in (2, 3, 4):
    a(p("donggoi-93"), f"pl-{n}-thung.jpg", f"{n} thùng 5kg", f"Tổng {n*5}kg cam", cy=0.55)
import shutil
shutil.copy(t.ROOT / "docs/assets/shopee/cam/dep/09-mua-yen-tam.jpg", t.OUT / "07-mua-yen-tam.jpg")
print(sorted(x.name for x in t.OUT.glob("*.jpg")))
