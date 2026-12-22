"""Chinh sang anh chup that (mien phi, khong AI): chi sua do sang, tuong phan va am mau den o muc nhe.
Khong xoa, khong them, khong doi hinh san pham. Giu dung quy tac "hinh that" cua THOC.

Cach dung:
  python scripts/chinh_sang_anh.py <anh hoac thu muc> [--ra <thu muc ra>] [--khong-can-mau]
Ket qua: <ten>-sang.jpg va <ten>-so-sanh.jpg (truoc | sau) trong thu muc ra (mac dinh: <thu muc anh>/da_chinh/).
Mac dinh co can am mau den (anh chup duoi den vang). Anh cam/qua co mau cam that: dung --khong-can-mau.
"""
import argparse
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps, ImageStat

DUOI = {".jpg", ".jpeg", ".png", ".webp"}


def can_am_mau(im, muc=0.6):
    """Giam am mau den, chi do tren cac diem gan trang/xam (giay, tuong, nen), keo ve 60%, gioi han he so.
    Anh it diem trung tinh (vd toan hop xanh, toan qua cam) thi bo qua de khong lam sai mau that."""
    nho = im.copy()
    nho.thumbnail((300, 300))
    hsv = nho.convert("HSV")
    _, s, v = hsv.split()
    mat = Image.eval(s, lambda x: 255 if x < 45 else 0)
    mat = Image.composite(mat, Image.new("L", nho.size, 0), Image.eval(v, lambda x: 255 if x > 90 else 0))
    if ImageStat.Stat(mat).mean[0] / 255 < 0.08:  # duoi 8% diem trung tinh: khong can mau
        return im
    r, g, b = ImageStat.Stat(nho, mat).mean
    tb = (r + g + b) / 3
    he_so = [min(1.15, max(0.87, 1 + muc * (tb / max(c, 1) - 1))) for c in (r, g, b)]
    kenh = [k.point(lambda v, h=h: min(255, int(v * h))) for k, h in zip(im.split(), he_so)]
    return Image.merge("RGB", kenh)


def chinh(im, can_mau=True):
    im = ImageOps.exif_transpose(im).convert("RGB")
    if can_mau:
        im = can_am_mau(im)
    im = ImageOps.autocontrast(im, cutoff=0.5, preserve_tone=True)
    sang = sum(ImageStat.Stat(im.convert("L")).mean) / 255
    if sang < 0.45:  # anh toi: tang sang nhe, toi da 25%
        im = ImageEnhance.Brightness(im).enhance(min(1.25, 0.5 / max(sang, 0.2)))
    return im


def xu_ly(f, ra, can_mau):
    goc = Image.open(f)
    moi = chinh(goc, can_mau)
    ra.mkdir(parents=True, exist_ok=True)
    moi.save(ra / f"{f.stem}-sang.jpg", quality=92)
    g = ImageOps.exif_transpose(goc).convert("RGB")
    h = 600
    a, b = (x.resize((round(x.width * h / x.height), h)) for x in (g, moi))
    ss = Image.new("RGB", (a.width + b.width + 10, h), "white")
    ss.paste(a, (0, 0))
    ss.paste(b, (a.width + 10, 0))
    ss.save(ra / f"{f.stem}-so-sanh.jpg", quality=85)
    print("xong:", f.name)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("nguon")
    p.add_argument("--ra")
    p.add_argument("--khong-can-mau", action="store_true")
    a = p.parse_args()
    n = Path(a.nguon)
    ds = [n] if n.is_file() else sorted(x for x in n.iterdir() if x.suffix.lower() in DUOI)
    if not ds:
        sys.exit("Khong thay anh nao.")
    ra = Path(a.ra) if a.ra else (n.parent if n.is_file() else n) / "da_chinh"
    for f in ds:
        xu_ly(f, ra, not a.khong_can_mau)


if __name__ == "__main__":
    main()
