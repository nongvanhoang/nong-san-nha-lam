#!/usr/bin/env python3
"""
Dựng video dọc ngắn "bản 2" (6/12/2026) — chuyên nghiệp hơn make_process_video.py:
  - cắt cứng, mỗi cảnh ~1,5–2,5 giây, độ dài cảnh khớp nhịp nhạc (tự đo nhịp)
  - chữ NỔI trên hình (không dải nền), phông Be Vietnam Pro đậm, viền + bóng,
    1 từ khoá *đánh dấu sao* màu cam, chữ trượt nhẹ lên khi hiện
  - chữ đặt trong vùng an toàn (không bị nút/caption TikTok, Reels che)
  - chỉnh màu ấm nhẹ, đều cho mọi cảnh (không thêm/bớt nội dung hình)
  - giữ tiếng thật của clip ở mức nhỏ dưới nhạc nền
  - thẻ kết thúc: nền là cảnh thật làm mờ + logo + thông tin đặt hàng
HÌNH ẢNH 100% CLIP THẬT trong "Hình Ảnh, Video/" — không dựng cảnh giả, không giọng AI.

Dùng:  python dung_video_v2.py --config configs_v2/<ten>.json
Ra:    output/<slug>.mp4
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
MEDIA = ROOT / "Hình Ảnh, Video"
OUT = HERE / "output"
W, H, FPS = 1080, 1920, 30
FONT = str(HERE / "fonts" / "BeVietnamPro-ExtraBold.ttf")
FONT_PHU = str(HERE / "fonts" / "BeVietnamPro-Bold.ttf")
LOGO = HERE / "logo-thoc-tron.png"

TRANG = "0xFFFFFF"
CAM = "0xFFA62B"           # cam sáng, đọc rõ trên nền xanh lá
XANH = "0x2F5233"
# Chỉnh màu đều cho mọi cảnh: tương phản/bão hoà nhẹ + ấm hơn chút (cảnh quay trời âm u)
GRADE = ("eq=contrast=1.07:saturation=1.16:gamma=0.98,"
         "colorbalance=rs=0.035:gs=0.01:bs=-0.035:rm=0.02:bm=-0.02,"
         "unsharp=5:5:0.45")
VUNG_CHU_Y = 0.60          # tâm khối chữ ở 60% chiều cao: trên vùng caption/nút của TikTok-Reels


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("ffmpeg lỗi:\n", r.stderr[-2500:], file=sys.stderr)
        sys.exit(1)
    return r


def probe(path, entries, stream=None):
    cmd = ["ffprobe", "-v", "error"]
    if stream:
        cmd += ["-select_streams", stream]
    cmd += ["-show_entries", entries, "-of", "csv=p=0", str(path)]
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()


def esc(p):
    return str(p).replace("\\", "/").replace(":", "\\:")


def do_nhip(music, start, dur=40.0):
    """Ước lượng nhịp (giây/phách) của đoạn nhạc bằng tự tương quan đường năng lượng."""
    import numpy as np
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", str(music),
         "-ac", "1", "-ar", "11025", "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    hop = 256
    n = len(x) // hop
    e = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1))
    on = np.maximum(0, np.diff(e))
    on -= on.mean()
    ac = np.correlate(on, on, "full")[len(on) - 1:]
    fps = 11025 / hop
    lo, hi = int(fps * 60 / 150), int(fps * 60 / 70)   # 70–150 BPM
    lag = lo + int(np.argmax(ac[lo:hi]))
    return lag / fps


def tach(line):
    parts = re.split(r"\*([^*]+)\*", line)
    return [(p, i % 2 == 1) for i, p in enumerate(parts) if p]


def rong(s, size, font=FONT):
    from PIL import ImageFont
    return ImageFont.truetype(font, size).getlength(s)


def ve_chu(filters, cur, lines, size, t0, t1, tmp, tag, y_tam=VUNG_CHU_Y, font=FONT, truot=True):
    """Vẽ nhiều dòng chữ, mỗi dòng nhiều đoạn (thường/nhấn), căn giữa, trượt nhẹ + hiện dần."""
    line_h = int(size * 1.28)
    y0 = int(H * y_tam - line_h * len(lines) / 2)
    fade = f"if(lt(t,{t0}+0.22),(t-{t0})/0.22,if(gt(t,{t1}-0.15),({t1}-t)/0.15,1))"
    slide = f"30*max(0,1-(t-{t0})/0.25)" if truot else "0"
    en = f"enable='between(t,{t0:.3f},{t1:.3f})'"
    k = 0
    for li, line in enumerate(lines):
        doan = tach(line)
        ws = [rong(t, size, font) for t, _ in doan]
        sz = size
        if sum(ws) > W - 90:
            sz = int(size * (W - 90) / sum(ws))
            ws = [rong(t, sz, font) for t, _ in doan]
        x = (W - sum(ws)) / 2
        y = y0 + li * line_h
        for (t, nhan), wpx in zip(doan, ws):
            f = tmp / f"t_{tag}_{k}.txt"
            f.write_text(t, encoding="utf-8")
            out = f"c{tag}_{k}"
            filters.append(
                f"[{cur}]drawtext=fontfile='{esc(font)}':expansion=none:textfile='{esc(f)}':"
                f"fontsize={sz}:fontcolor={CAM if nhan else TRANG}:"
                # từ khoá cam: viền đen dày + đậm hơn để đọc rõ cả khi nằm trên quả cam
                f"borderw={max(5, sz // 10) if nhan else max(3, sz // 16)}:"
                f"bordercolor=black@{0.9 if nhan else 0.55}:shadowx=0:shadowy={max(2, sz // 20)}:shadowcolor=black@0.45:"
                f"x={x:.1f}:y='{y}+{slide}':alpha='{fade}':{en}[{out}]")
            cur = out
            x += wpx
            k += 1
    return cur


def cat_canh(shot, dur, out, tmp):
    src = MEDIA / shot["file"]
    vw, vh = [int(v) for v in probe(src, "stream=width,height", "v:0").split(",")[:2]]
    if vw * 16 > vh * 9:          # khung ngang/rộng -> cắt giữa thành 9:16
        cw = int(vh * 9 / 16) // 2 * 2
        cx = shot.get("crop_x", 0.5)
        crop = f"crop={cw}:{vh}:{int((vw - cw) * cx)}:0,"
    else:
        crop = ""
    zoom = shot.get("zoom", 1.0)   # phóng tĩnh nhẹ để cắt bớt rìa rung/ngón tay
    zf = f"scale=iw*{zoom}:ih*{zoom},crop=iw/{zoom}:ih/{zoom}," if zoom != 1.0 else ""
    vf = (f"{crop}{zf}scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS},{GRADE}")
    has_a = bool(probe(src, "stream=codec_type", "a"))
    cmd = ["ffmpeg", "-y", "-ss", str(shot.get("start", 0)), "-t", f"{dur:.3f}", "-i", str(src)]
    if not has_a:
        cmd += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=44100:cl=stereo"]
    cmd += ["-vf", vf, "-map", "0:v:0", "-map", "0:a:0" if has_a else "1:a:0",
            "-af", "aresample=44100,aformat=channel_layouts=stereo",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-t", f"{dur:.3f}", str(out)]
    run(cmd)


def the_cuoi(cfg, dur, out, tmp):
    """Nền = khung hình thật làm mờ + tối, logo giữa; chữ vẽ ở bước sau."""
    src = MEDIA / cfg["nen"]["file"]
    vw, vh = [int(v) for v in probe(src, "stream=width,height", "v:0").split(",")[:2]]
    crop = ""
    if vw * 16 > vh * 9:
        cw = int(vh * 9 / 16) // 2 * 2
        crop = f"crop={cw}:{vh}:{(vw - cw) // 2}:0,"
    fc = (f"[0:v]{crop}scale={W}:{H},setsar=1,fps={FPS},{GRADE},gblur=sigma=28,"
          f"eq=brightness=-0.16:saturation=1.1,"
          f"drawbox=x=0:y=0:w={W}:h={H}:color={XANH}@0.45:t=fill[bg];"
          f"[1:v]scale=360:-1[lg];[bg][lg]overlay=(W-w)/2:{int(H * 0.2)}[v]")
    run(["ffmpeg", "-y", "-ss", str(cfg["nen"].get("start", 0)), "-t", f"{dur:.3f}", "-i", str(src),
         "-loop", "1", "-t", f"{dur:.3f}", "-i", str(LOGO),
         "-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=44100:cl=stereo",
         "-filter_complex", fc, "-map", "[v]", "-map", "2:a",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-t", f"{dur:.3f}", str(out)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    cfg = json.load(open(ap.parse_args().config, encoding="utf-8"))
    music = ROOT / cfg["nhac"]["file"]
    m_start = cfg["nhac"].get("start", 0)
    beat = do_nhip(music, m_start)
    print(f"Nhịp nhạc ≈ {60 / beat:.0f} BPM ({beat:.3f}s/phách)")

    shots = cfg["canh"]
    durs = []
    for s in shots:  # độ dài mỗi cảnh = số phách gần nhất (tối thiểu 2 phách)
        n = max(2, round(s.get("dai", 2.0) / beat))
        durs.append(n * beat)
    end_dur = max(3.0, round(cfg["the_cuoi"].get("dai", 3.5) / beat) * beat)

    OUT.mkdir(exist_ok=True)
    out_path = OUT / f"{cfg['slug']}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        segs = []
        for i, (s, d) in enumerate(zip(shots, durs)):
            p = tmp / f"s{i:02d}.mp4"
            cat_canh(s, d, p, tmp)
            segs.append(p)
            print(f"  cảnh {i + 1}/{len(shots)}: {s['file']} {d:.2f}s")
        endp = tmp / "end.mp4"
        the_cuoi(cfg["the_cuoi"], end_dur, endp, tmp)
        segs.append(endp)

        lst = tmp / "list.txt"
        lst.write_text("\n".join(f"file '{str(p).replace(chr(92), '/')}'" for p in segs), encoding="utf-8")
        joined = tmp / "joined.mp4"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])

        # Chữ: mỗi cảnh có "chu" (danh sách dòng) hiện suốt cảnh; cảnh đầu = câu móc chữ to
        filters, cur = ["[0:v]null[v0]"], "v0"
        t = 0.0
        for i, (s, d) in enumerate(zip(shots, durs)):
            if s.get("chu"):
                size = cfg.get("co_chu_moc", 92) if i == 0 else cfg.get("co_chu", 74)
                t1 = t + d
                # câu kéo dài qua cảnh sau nếu "giu": true ở cảnh sau (không vẽ lại)
                j = i + 1
                while j < len(shots) and shots[j].get("giu"):
                    t1 += durs[j]
                    j += 1
                cur = ve_chu(filters, cur, s["chu"], size, t + 0.05, t1 - 0.02, tmp, f"{i}",
                             y_tam=s.get("y", VUNG_CHU_Y))
            if s.get("the_ten"):  # thẻ tên góc dưới trái (nguyên tắc 2)
                cur = ve_chu(filters, cur, [s["the_ten"]], 40, t + 0.2, t + d - 0.05, tmp, f"n{i}",
                             y_tam=0.70, font=FONT_PHU, truot=False)
            t += d
        tc = cfg["the_cuoi"]
        cur = ve_chu(filters, cur, tc["dong_lon"], 70, t + 0.15, t + end_dur, tmp, "e1", y_tam=0.47)
        cur = ve_chu(filters, cur, tc["dong_nho"], 44, t + 0.35, t + end_dur, tmp, "e2", y_tam=0.60,
                     font=FONT_PHU, truot=False)
        if tc.get("nut"):
            ny = int(H * 0.71)
            bw = min(W - 60, int(rong(tc["nut"], 54) + 110))  # nút rộng theo chữ, không để chữ tràn
            filters.append(f"[{cur}]drawbox=x={(W - bw) // 2}:y={ny}:w={bw}:h=128:color={CAM}@0.95:t=fill:"
                           f"enable='gte(t,{t + 0.5:.3f})'[btn]")
            cur = "btn"
            cur = ve_chu(filters, cur, [tc["nut"]], 54, t + 0.5, t + end_dur, tmp, "e3",
                         y_tam=(ny + 64) / H, truot=False)
        filters.append(f"[{cur}]null[vout]")
        fs = tmp / "f.txt"
        total = sum(durs) + end_dur

        vol_goc = cfg.get("tieng_goc", 0.18)
        vol_nhac = cfg["nhac"].get("volume", 0.55)
        af = (f"[0:a]volume={vol_goc}[a0];"
              f"[1:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,volume={vol_nhac},"
              f"afade=t=in:d=0.4,afade=t=out:st={total - 1.6:.3f}:d=1.6[a1];"
              f"[a0][a1]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100[aout]")  # chuẩn âm lượng mạng xã hội
        fs.write_text(";\n".join(filters) + ";\n" + af, encoding="utf-8")
        run(["ffmpeg", "-y", "-i", str(joined), "-ss", str(m_start), "-i", str(music),
             "-filter_complex_script", str(fs),
             "-map", "[vout]", "-map", "[aout]",
             "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out_path)])
    print(f"Đã tạo: {out_path} ({total:.1f}s)")


if __name__ == "__main__":
    main()
