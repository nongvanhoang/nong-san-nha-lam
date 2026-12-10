#!/usr/bin/env python3
"""
Ghép clip THẬT (đã có sẵn trong "Hình Ảnh, Video/") thành 1 video dọc ngắn
(1080x1920) kiểu "quy trình thật" — HÌNH ẢNH luôn 100% clip thật, không dàn
dựng cảnh giả, đúng nguyên tắc "không bịa" áp dụng cho cả hệ thống.

Từ 2026-09-03, hỗ trợ thêm 2 lớp KHÔNG BẮT BUỘC (bật qua config JSON, không
khai báo thì video vẫn chạy y như trước — im lặng, chỉ chữ tiếng Việt):
  - Giọng đọc AI tiếng Việt qua Edge-TTS (Microsoft, miễn phí, không cần API
    key) — chỉ thêm LỜI ĐỌC, không thay thế/chỉnh sửa hình ảnh thật nào.
  - Phụ đề tiếng Anh chèn cứng, nằm ngay phía trên dòng chữ tiếng Việt — để
    đăng được cho khách quốc tế trên LinkedIn/Instagram/TikTok/YouTube.
Xem configs/README.md để biết cấu trúc field "narration" / "text_en".

Input: 1 file JSON mô tả clip nào, đoạn nào (giây bắt đầu/độ dài), chữ gì
hiện lúc nào — xem configs/README.md để biết đúng cấu trúc file.

Dùng:
  python make_process_video.py --config configs/ten-video.json

Cần ffmpeg + ffprobe trên PATH (đã xác nhận có sẵn trên máy này). Nếu config
có "narration", cần gói Python "edge-tts" (cài 1 lần: pip install edge-tts).

Output:
  output/<slug>.mp4
  output/<slug>_caption.txt   (rỗng, agent tự điền caption khi soạn bài)
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).parent
ROOT = HERE.parent.parent  # NongSanNhaLam/
MEDIA_ROOT = ROOT / "Hình Ảnh, Video"
OUTPUT_DIR = HERE / "output"
WIDTH, HEIGHT, FPS = 1080, 1920, 30

FONT_BOLD = "C:/Windows/Fonts/cambriab.ttf"  # chữ tiếng Việt (chính) — đúng bộ nhận diện thương hiệu
FONT_REG = "C:/Windows/Fonts/cambriab.ttf"
FONT_ITALIC = "C:/Windows/Fonts/cambriai.ttf"  # phụ đề tiếng Anh (phụ) — nghiêng để phân biệt với chữ chính
# Kiểu chữ "noi_bat" (thêm 2026-12-06, bật bằng "kieu_chu": "noi_bat" trong config).
# Theo 4 nguyên tắc dựng video ngắn: bộ 4 màu cố định (xanh thương hiệu + cam lấy từ
# chính quả Cam Đường Canh + kem + đen), mỗi cảnh 1 cụm chữ ngắn, 1 TỪ KHOÁ đổi màu
# + đổi phông (đánh dấu trong text bằng *dấu sao*), câu đầu tiên là câu móc chữ to hơn.
MAU_NEN = "0x2F5233@0.86"   # xanh thương hiệu (giống thẻ kết thúc), thay dải đen
MAU_CHU = "0xFFF8E7"        # kem ấm, thay trắng tinh
MAU_NHAN = "0xF59A23"       # cam sáng — màu quả cam chín trong cảnh quay
FONT_NHAN = "C:/Windows/Fonts/cambriaz.ttf"  # Cambria đậm nghiêng — phông "đặc biệt" cho từ khoá
MOC_PHONG_TO = 1.35         # câu móc (caption đầu tiên) to hơn 35%
LOGO = HERE / "logo-thoc-tron.png"  # logo THOC tròn nền trong suốt (đổi thương hiệu 2026-10-19)
WATERMARK_SIZE = 110  # logo nhỏ góc trên phải suốt phần quy trình — tắt bằng "watermark": false trong config

# Bố cục chữ theo khổ video. "portrait" (1080x1920, mặc định, đăng Reels/TikTok) giữ y hệt số cũ;
# "landscape" (1920x1080, thêm 2026-10-19 cho video trên website/YouTube) thu nhỏ dải chữ cho vừa khung thấp.
LAYOUTS = {
    "portrait": dict(w=1080, h=1920, band=260, font=48, text_dy=190, en_band=78, en_font=32,
                     logo_w=320, logo_y=260, card_y=680, wm_margin=40),
    "landscape": dict(w=1920, h=1080, band=150, font=42, text_dy=108, en_band=60, en_font=28,
                      logo_w=260, logo_y=110, card_y=440, wm_margin=36),
}
L = LAYOUTS["portrait"]


def configure_format(fmt):
    """Đặt khổ video toàn cục theo config["format"] (mặc định "portrait")."""
    global WIDTH, HEIGHT, L
    if fmt not in LAYOUTS:
        print(f"ERROR: format phải là một trong {list(LAYOUTS)}")
        sys.exit(1)
    L = LAYOUTS[fmt]
    WIDTH, HEIGHT = L["w"], L["h"]

END_CARD_SECONDS = 3.0
MAX_END_CARD_SECONDS = 20.0  # chặn trần — nếu lời đọc dài bất thường so với video, script sẽ báo thay vì tự kéo dài vô hạn
TRANSITION_SECONDS = 0.35  # crossfade mượt giữa các clip quy trình (không áp dụng vào thẻ kết thúc)
ZOOM_START = 1.12  # phóng nhẹ rồi zoom in dần trong mỗi đoạn clip, bớt cảm giác đứng yên
ZOOM_DETAIL = 1.22  # mức zoom mạnh hơn cho motion="zoom_detail" (cảnh chi tiết/cận cảnh cuối)
TEXT_FADE_SECONDS = 0.25  # chữ đè fade in/out thay vì bật/tắt cứng
MUSIC_VOLUME_DEFAULT = 0.16  # nhạc nền nhỏ, không lấn giọng đọc — chỉnh qua config["music"]["volume"] nếu cần
MUSIC_FADE_IN = 1.0
MUSIC_FADE_OUT = 1.5

EN_BAND_HEIGHT = 78  # dải phụ đề tiếng Anh, nằm ngay phía trên dải chữ tiếng Việt (cao 260px)
END_CARD_LINE_PITCH = 135  # khoảng cách dòng thực tế đo được trên máy này ở fontsize=44/line_spacing=14
                            # (lớn hơn nhiều so với 44+14 cộng thô — Cambria Bold có ascent/descent lớn),
                            # dùng để tính chỗ đặt khối chữ tiếng Anh bên dưới mà không đè lên khối tiếng Việt
DEFAULT_VOICE = "vi-VN-HoaiMyNeural"  # giọng nữ, thân thiện — hợp tông "nhà mình". Đổi sang vi-VN-NamMinhNeural (nam) trong config nếu muốn đổi giọng


def esc_filter_path(p):
    """Escape cho dùng BÊN TRONG filtergraph (-vf/-filter_complex, textfile=/fontfile=)."""
    return str(p).replace("\\", "/").replace(":", "\\:")


# LƯU Ý drawtext + "%": ffmpeg drawtext mặc định bật cú pháp mở rộng %{...}
# (vd %{pts}) — một dấu % trơn (như trong "100%") làm CẢ DÒNG CHỮ biến mất
# im lặng (ffmpeg vẫn exit code 0, chỉ in warning "Stray %" ra stderr, rất
# dễ bỏ sót). Nhân đôi thành "%%" KHÔNG sửa được (đã thử, vẫn lỗi y hệt) —
# cách đúng là tắt hẳn cú pháp mở rộng bằng `expansion=none` trên MỌI
# drawtext dùng textfile= (xem 4 chỗ dùng trong file này), giữ % thật trong
# chữ mà không cần escape gì cả.


def tach_tu_nhan(text):
    """'Cam *chín cây* mới hái' -> [('Cam ', False), ('chín cây', True), (' mới hái', False)].
    Không có dấu * -> 1 đoạn thường. Chỉ hỗ trợ chữ 1 dòng (caption hiện tại đều 1 dòng)."""
    parts = re.split(r"\*([^*]+)\*", text)
    return [(p, i % 2 == 1) for i, p in enumerate(parts) if p]


def do_rong(s, font_path, size):
    """Đo bề rộng chữ (px) bằng cùng file phông ffmpeg dùng — để xếp các đoạn chữ
    khác màu nối tiếp nhau trên 1 dòng, căn giữa cả dòng."""
    from PIL import ImageFont
    return ImageFont.truetype(font_path, size).getlength(s)


def to_posix(p):
    """Chuyển path sang dạng ffmpeg đọc được cho concat demuxer / -i thường —
    KHÔNG escape dấu hai chấm (khác esc_filter_path, dùng nhầm sẽ hỏng path ổ đĩa Windows)."""
    return str(p).replace("\\", "/")


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        print("ffmpeg failed:", result.stderr[-3000:], file=sys.stderr)
        sys.exit(1)


def ffprobe_duration(path):
    """Đọc độ dài thật (giây) của 1 file media qua ffprobe — dùng để biết lời
    đọc AI dài bao nhiêu, từ đó tính thẻ kết thúc cần kéo dài thêm bao nhiêu."""
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.returncode != 0 or not result.stdout.strip():
        print("ffprobe failed:", result.stderr[-2000:], file=sys.stderr)
        sys.exit(1)
    return float(result.stdout.strip())


def generate_narration(text, voice, out_path, rate=None):
    """Tạo giọng đọc AI qua Edge-TTS (Microsoft, miễn phí, không cần API key,
    không tốn phí — đúng giới hạn "không gọi API AI trả phí" trong CLAUDE.md).
    Đây chỉ là LỜI ĐỌC diễn giải thêm — hình ảnh vẫn 100% clip thật, không
    dựng cảnh giả nào để khớp lời đọc."""
    cmd = [
        sys.executable, "-m", "edge_tts",
        "--voice", voice,
        "--text", text,
        "--write-media", str(out_path),
    ]
    if rate:  # vd "-8%" đọc chậm hơn chút cho video giới thiệu
        cmd.append(f"--rate={rate}")
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0 or not out_path.exists():
        print(
            "edge-tts failed (đã cài chưa? chạy: pip install edge-tts):",
            result.stderr[-2000:], file=sys.stderr,
        )
        sys.exit(1)


def _edge_tts_sentences(text, voice, out_path, rate, pitch):
    """Đọc cả đoạn trong 1 yêu cầu, trả về mốc (bắt đầu, kết thúc) giây của từng
    câu. Gửi từng câu riêng thì máy chủ Edge-TTS hay trả "NoAudioReceived" (gặp
    thật 2026-11-02, ~1/3 yêu cầu lỗi) — ít yêu cầu thì ổn định hơn nhiều."""
    import asyncio
    import edge_tts

    async def once():
        comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="SentenceBoundary")
        audio, marks = bytearray(), []
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                audio += chunk["data"]
            elif chunk["type"] == "SentenceBoundary":
                marks.append((chunk["offset"] / 1e7, (chunk["offset"] + chunk["duration"]) / 1e7))
        return bytes(audio), marks

    for attempt in range(8):
        try:
            audio, marks = asyncio.run(once())
            if audio and marks:
                out_path.write_bytes(audio)
                return marks
        except Exception as e:  # NoAudioReceived, mất mạng...
            err = e
        time.sleep(2 + attempt * 2)
    print("edge-tts lỗi sau 8 lần thử:", err, file=sys.stderr)
    sys.exit(1)


def _pct(rate):
    return int(rate.rstrip("%")) if rate else 0


def clip_offsets(durations):
    """Mốc bắt đầu (giây) của từng clip sau crossfade — cùng công thức với
    crossfade_sequence(), dùng được khi không dựng lại hình."""
    offsets, cum = [], 0.0
    for i, d in enumerate(durations):
        offsets.append(cum - i * TRANSITION_SECONDS if i else 0.0)
        cum += d
    return offsets


def narration_anchors(config):
    """narration.align = danh sách clip_index (hoặc "end" = thẻ kết thúc), mỗi
    đoạn "|" trong text 1 mốc → đổi ra giây. Không có align thì trả None."""
    align = (config.get("narration") or {}).get("align")
    if not align:
        return None
    durations = [c["duration"] for c in config["clips"]]
    offsets = clip_offsets(durations)
    body = offsets[-1] + durations[-1]
    return [body if a == "end" else offsets[a] for a in align]


def generate_natural_narration(cfg, voice, out_path, tmp, anchors=None):
    """Giọng đọc "như người thật" (2026-11-02): cắt lời đọc ra TỪNG CÂU rồi ghép lại
    với khoảng lặng tự nhiên — nghỉ ngắn sau dấu chấm, nghỉ dài ở chỗ có dấu "|"
    (chuyển đoạn/đổi cảnh), câu chốt cuối đọc chậm và trầm hơn. Edge-TTS đọc cả
    bài một mạch thì đều đều như máy, tách câu làm nhịp thở rõ hơn hẳn.
    Field config: narration.natural = true, tuỳ chọn pause_short / pause_long
    (giây), pitch (vd "-2Hz"), closing_sentences (số câu cuối đọc chậm, mặc định 2).
    `anchors` (giây, mỗi đoạn "|" 1 mốc — từ narration_anchors()): đoạn lời nào
    chưa tới cảnh của nó thì chờ, để lời luôn khớp hình. Đoạn dài quá cảnh thì
    đoạn sau lùi lại (có báo)."""
    rate = _pct(cfg.get("rate"))
    pitch = cfg.get("pitch")
    pause_short = float(cfg.get("pause_short", 0.38))
    pause_long = float(cfg.get("pause_long", 0.85))
    closing = int(cfg.get("closing_sentences", 2))
    lead = float(cfg.get("lead", 0.4))  # nói sau khi cảnh hiện ra bấy nhiêu giây

    parts = []  # (câu, nghỉ sau câu, số đoạn, là câu đầu đoạn)
    paras = [p.strip() for p in cfg["text"].split("|") if p.strip()]
    if anchors and len(anchors) != len(paras):
        print(f"ERROR: narration.align có {len(anchors)} mốc nhưng text có {len(paras)} đoạn '|'.")
        sys.exit(1)
    for k, para in enumerate(paras):
        sentences = [s.strip() for s in re.split(r"(?<=[.!?…])\s+", para) if s.strip()]
        for i, s in enumerate(sentences):
            parts.append([s, pause_long if i == len(sentences) - 1 else pause_short, k, i == 0])
    parts[-1][1] = 0.0

    # 2 yêu cầu: thân bài (giọng thường) + câu chốt (chậm, trầm hơn)
    closing = min(closing, len(parts) - 1)
    groups = [(parts[:len(parts) - closing], f"{rate:+d}%", pitch or "+0Hz"),
              (parts[len(parts) - closing:], f"{rate - 8:+d}%", "-4Hz")]
    sr = 24000
    list_file = tmp / "narr_concat.txt"
    lines = []
    trim = ("silenceremove=start_periods=1:start_threshold=-45dB,"
            "areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse")
    t = 0.0  # thời điểm hiện tại trên dòng thời gian lời đọc

    def silence(sec, name):
        wav = tmp / name
        run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r={sr}:cl=mono",
             "-t", f"{sec:.3f}", str(wav)])
        lines.append(f"file '{wav.as_posix()}'")

    for g, (group, r, p) in enumerate(groups):
        if not group:
            continue
        raw = tmp / f"narr_g{g}.mp3"
        marks = _edge_tts_sentences(" ".join(s[0] for s in group), voice, raw, r, p)
        if len(marks) != len(group):
            print(f"Lưu ý: Edge-TTS tách {len(marks)} câu, script tách {len(group)} câu — "
                  f"nghỉ dài/khớp cảnh có thể lệch chỗ.", file=sys.stderr)
        total = ffprobe_duration(raw)
        for i, (start, end) in enumerate(marks):
            # cắt ở giữa khoảng lặng giữa 2 câu để không xén mất âm cuối câu
            a = 0.0 if i == 0 else (marks[i - 1][1] + start) / 2
            b = total if i == len(marks) - 1 else (end + marks[i + 1][0]) / 2
            _, pause, para_idx, first = group[min(i, len(group) - 1)]
            if g == 0 and i == len(marks) - 1:
                pause = max(pause, pause_long)
            if g == len(groups) - 1 and i == len(marks) - 1:
                pause = 0.0
            # chờ tới đúng cảnh của đoạn này (hoặc chỉ chờ "lead" ở câu đầu tiên)
            if first and i < len(group):
                target = (anchors[para_idx] if anchors else 0.0) + lead
                if anchors or t == 0.0:
                    if target > t + 0.05:
                        silence(target - t, f"narr_wait_{g}_{i:02d}.wav")
                        t = target
                    elif anchors and t - target > 1.0:
                        print(f"Lưu ý: đoạn lời {para_idx + 1} vào trễ cảnh {t - target:.1f}s "
                              f"(đoạn trước dài hơn cảnh) — rút bớt chữ nếu muốn khớp hơn.",
                              file=sys.stderr)
            wav = tmp / f"narr_{g}_{i:02d}.wav"
            pad = f",apad=pad_dur={pause:.2f}" if pause else ""
            run(["ffmpeg", "-y", "-ss", f"{a:.3f}", "-to", f"{b:.3f}", "-i", str(raw),
                 "-af", trim + pad, "-ar", str(sr), "-ac", "1", str(wav)])
            lines.append(f"file '{wav.as_posix()}'")
            t += ffprobe_duration(wav)
    list_file.write_text("\n".join(lines), encoding="utf-8")
    # ghép + làm ấm giọng nhẹ (bớt rè tần thấp, nâng thân giọng) + chuẩn hoá âm lượng
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
         "-af", "highpass=f=70,equalizer=f=180:t=q:w=1:g=2,"
                "equalizer=f=3500:t=q:w=1.5:g=1.5,loudnorm=I=-16:TP=-1.5:LRA=11",
         "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "160k", str(out_path)])


def generate_recorded_narration(cfg, out_path, tmp, anchors=None):
    """Giọng NGƯỜI THẬT (2026-11-03): narration.recorded = thư mục chứa file thu
    âm doan-1.*, doan-2.*... (m4a/mp3/wav/aac/ogg — thu bằng điện thoại), mỗi
    đoạn "|" trong text 1 file. Tự lọc ồn nền, cắt khoảng lặng đầu/cuối, đặt
    từng đoạn vào đúng cảnh theo narration.align, chuẩn hoá âm lượng."""
    folder = ROOT / cfg["recorded"]
    paras = [p.strip() for p in cfg["text"].split("|") if p.strip()]
    files = []
    for k in range(len(paras)):
        found = sorted(folder.glob(f"doan-{k + 1}.*"))
        if not found:
            print(f"ERROR: thiếu file thu âm {folder}/doan-{k + 1}.(m4a/mp3/wav) cho đoạn: {paras[k][:60]}…")
            sys.exit(1)
        files.append(found[0])
    lead = float(cfg.get("lead", 0.4))
    gap = float(cfg.get("pause_long", 0.85))
    sr = 44100
    trim = ("afftdn=nf=-25,highpass=f=80,"
            "silenceremove=start_periods=1:start_threshold=-40dB,"
            "areverse,silenceremove=start_periods=1:start_threshold=-40dB,areverse")
    lines, t = [], 0.0
    for k, src in enumerate(files):
        target = (anchors[k] if anchors else (t + gap if k else 0.0)) + (lead if anchors or k == 0 else 0)
        if target > t + 0.05:
            sil = tmp / f"rec_wait_{k}.wav"
            run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r={sr}:cl=mono",
                 "-t", f"{target - t:.3f}", str(sil)])
            lines.append(f"file '{sil.as_posix()}'")
            t = target
        elif anchors and t - target > 1.0:
            print(f"Lưu ý: đoạn thu âm {k + 1} vào trễ cảnh {t - target:.1f}s — đọc đoạn trước nhanh/gọn hơn.",
                  file=sys.stderr)
        wav = tmp / f"rec_{k}.wav"
        run(["ffmpeg", "-y", "-i", str(src), "-af", trim, "-ar", str(sr), "-ac", "1", str(wav)])
        lines.append(f"file '{wav.as_posix()}'")
        t += ffprobe_duration(wav)
    list_file = tmp / "rec_concat.txt"
    list_file.write_text("\n".join(lines), encoding="utf-8")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
         "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
         "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "160k", str(out_path)])


def trim_clip(src, start, duration, out_path, motion="zoom"):
    """Cắt 1 đoạn từ clip thật, resize/crop phủ kín khung 1080x1920, mã hoá
    thống nhất để nối (concat) an toàn ở bước sau. Chuyển động máy quay ẢO
    ĐỘNG thật (kiểu Ken Burns, không phải hiệu ứng giả) — dùng filter
    `zoompan` (kiểm tra 2026-09-05: chạy mượt, không giật; bản `crop` với
    biểu thức theo thời gian trước đây không dùng được vì bản ffmpeg cũ
    không hỗ trợ eval=frame cho crop).

    `motion` — chọn kiểu chuyển động, tránh mọi cảnh đều zoom-vào-giữa giống
    hệt nhau (chốt 2026-09-05, sau phản hồi video nhìn "lặp công thức"):
      - "zoom" (mặc định): zoom vào giữa khung hình, mức ZOOM_START (1.12).
      - "zoom_detail": zoom vào giữa nhưng mạnh hơn (ZOOM_DETAIL, 1.22) —
        hợp cảnh cận chi tiết hoặc cảnh chốt cuối video.
      - "pan_left" / "pan_right": giữ zoom cố định ZOOM_START, lia ngang
        khung hình từ phải sang trái (hoặc ngược lại) — hợp cảnh có đường
        nét ngang (hàng dây leo, dãy khay) hoặc cảnh tay đang thao tác.

    Có thêm 1 lớp chỉnh màu nhẹ (eq contrast/saturation) áp dụng ĐỀU cho mọi
    clip, để ảnh thật chụp khác thời điểm/ánh sáng trông "cùng một bộ" hơn —
    chỉ chỉnh tông màu, không thêm/bớt nội dung hình ảnh."""
    n_frames = max(1, round(duration * FPS))
    n_ref = max(n_frames - 1, 1)

    if motion == "zoom_detail":
        step = (ZOOM_DETAIL - 1.0) / n_frames
        z_expr = f"min(zoom+{step:.6f},{ZOOM_DETAIL})"
        x_expr, y_expr = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    elif motion == "pan_left":
        z_expr = f"{ZOOM_START}"
        x_expr = f"(iw-iw/zoom)*(1-on/{n_ref})"
        y_expr = "ih/2-(ih/zoom/2)"
    elif motion == "pan_right":
        z_expr = f"{ZOOM_START}"
        x_expr = f"(iw-iw/zoom)*(on/{n_ref})"
        y_expr = "ih/2-(ih/zoom/2)"
    else:  # "zoom" mặc định
        step = (ZOOM_START - 1.0) / n_frames
        z_expr = f"min(zoom+{step:.6f},{ZOOM_START})"
        x_expr, y_expr = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"

    is_image = str(src).lower().endswith((".jpg", ".jpeg", ".png"))
    if is_image:
        # Ảnh tĩnh không có timeline riêng — dùng -loop 1 để ffmpeg lặp lại
        # đúng 1 khung hình cho zoompan "vẽ" chuyển động lên trên, bỏ qua
        # -ss/-t (không có ý nghĩa với ảnh tĩnh).
        input_args = ["-loop", "1", "-t", str(duration), "-i", str(src)]
    else:
        input_args = ["-ss", str(start), "-t", str(duration), "-i", str(src)]

    if WIDTH > HEIGHT:
        # Khung ngang: clip gốc gần như đều quay dọc — cắt phủ kín sẽ mất 2/3 hình. Thay vào đó đặt
        # nguyên clip ở giữa, 2 bên là chính clip đó phóng to + làm mờ (làm mờ ở độ phân giải thấp
        # cho nhẹ máy). Vẫn 100% hình thật, chỉ là cách lấp khoảng trống.
        fill = (
            f"split[a][b];"
            f"[a]scale=480:270:force_original_aspect_ratio=increase,crop=480:270,boxblur=12:2,"
            f"eq=brightness=-0.06:saturation=0.9,scale={WIDTH}:{HEIGHT}[bg];"
            f"[b]scale=-2:{HEIGHT}[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,"
        )
    else:
        fill = f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,crop={WIDTH}:{HEIGHT},"

    cmd = [
        "ffmpeg", "-y",
        *input_args,
        "-vf", (
            f"{fill}setsar=1,fps={FPS},"
            f"eq=contrast=1.05:saturation=1.08,"
            f"zoompan=z='{z_expr}':d=1:x='{x_expr}':y='{y_expr}':s={WIDTH}x{HEIGHT}:fps={FPS}"
        ),
        "-frames:v", str(n_frames),
        "-an",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        str(out_path),
    ]
    run(cmd)


def build_end_card(text_lines, out_path, tmp, duration=END_CARD_SECONDS, text_lines_en=None):
    """Thẻ kết thúc: nền màu thương hiệu + logo thật + thông tin liên hệ thật.
    `duration` có thể dài hơn mặc định nếu lời đọc AI chưa đọc xong khi hình
    ảnh quy trình đã hết (xem build_video). `text_lines_en` (tuỳ chọn) thêm
    1 dòng tiếng Anh nhỏ hơn, in nghiêng, nằm dưới chữ tiếng Việt chính."""
    lines_txt = tmp / "endcard.txt"
    lines_txt.write_text("\n".join(text_lines), encoding="utf-8")

    en_block = ""
    if text_lines_en:
        en_txt = tmp / "endcard_en.txt"
        en_txt.write_text("\n".join(text_lines_en), encoding="utf-8")

    cmd = ["ffmpeg", "-y"]
    cmd += ["-f", "lavfi", "-i", f"color=c=0x2F5233:s={WIDTH}x{HEIGHT}:d={duration}:r={FPS}"]
    if LOGO.exists():
        cmd += ["-loop", "1", "-t", str(duration), "-i", str(LOGO)]
        filter_parts = [
            f"[1:v]scale={L['logo_w']}:-1,format=rgba,fade=in:st=0:d=0.4:alpha=1[logo]",
            f"[0:v][logo]overlay=(W-w)/2:{L['logo_y']}[bg]",
            f"[bg]drawtext=fontfile='{esc_filter_path(FONT_BOLD)}':expansion=none:"
            f"textfile='{esc_filter_path(lines_txt)}':fontcolor=white:fontsize=44:"
            f"line_spacing=14:x=(w-text_w)/2:y={L['card_y']}:alpha='min(1,t/0.4)'[vi]",
        ]
        cur = "vi"
        if text_lines_en:
            en_y = L['card_y'] + len(text_lines) * END_CARD_LINE_PITCH + 20
            filter_parts.append(
                f"[{cur}]drawtext=fontfile='{esc_filter_path(FONT_ITALIC)}':expansion=none:"
                f"textfile='{esc_filter_path(en_txt)}':fontcolor=0xCFE0CF:fontsize=30:"
                f"line_spacing=10:x=(w-text_w)/2:y={en_y}:alpha='min(1,t/0.4)'[vout]"
            )
            cur = "vout"
        else:
            filter_parts[-1] = filter_parts[-1].replace("[vi]", "[vout]")
        cmd += ["-filter_complex", ";".join(filter_parts), "-map", "[vout]"]
    else:
        filter_parts = [
            f"drawtext=fontfile='{esc_filter_path(FONT_BOLD)}':expansion=none:"
            f"textfile='{esc_filter_path(lines_txt)}':fontcolor=white:fontsize=44:"
            f"line_spacing=14:x=(w-text_w)/2:y=(h-text_h)/2:alpha='min(1,t/0.4)'"
        ]
        if text_lines_en:
            en_half_offset = (len(text_lines) * END_CARD_LINE_PITCH) / 2 + 20
            filter_parts.append(
                f"drawtext=fontfile='{esc_filter_path(FONT_ITALIC)}':expansion=none:"
                f"textfile='{esc_filter_path(en_txt)}':fontcolor=0xCFE0CF:fontsize=30:"
                f"line_spacing=10:x=(w-text_w)/2:y=(h/2)+{en_half_offset}:alpha='min(1,t/0.4)'"
            )
        cmd += ["-vf", ",".join(filter_parts)]
    cmd += ["-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out_path)]
    run(cmd)


def crossfade_sequence(segment_paths, durations, transition, out_path):
    """Nối các đoạn clip bằng crossfade (mờ dần chồng nhau) thay vì cắt cứng,
    cho cảm giác mượt/chuyên nghiệp hơn. Trả về offset TUYỆT ĐỐI (giây) của
    từng clip trên video đã ghép — dùng để canh giờ chữ caption cho đúng,
    vì thời lượng tổng bị rút ngắn đi (transition*(n-1)) so với cộng dồn thô."""
    n = len(segment_paths)
    if n == 1:
        shutil.copy(segment_paths[0], out_path)
        return [0.0]

    cmd = ["ffmpeg", "-y"]
    for p in segment_paths:
        cmd += ["-i", str(p)]

    filter_parts = []
    cur = "0:v"
    offsets = [0.0]
    cumulative_raw = durations[0]
    for i in range(1, n):
        offset = cumulative_raw - i * transition
        offsets.append(offset)
        nxt = f"x{i}"
        filter_parts.append(
            f"[{cur}][{i}:v]xfade=transition=fade:duration={transition}:offset={offset:.3f}[{nxt}]"
        )
        cur = nxt
        cumulative_raw += durations[i]

    cmd += ["-filter_complex", ";".join(filter_parts), "-map", f"[{cur}]"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", str(out_path)]
    run(cmd)
    return offsets


def mix_audio(visual_path, narration_path, music_cfg, total_duration, out_path):
    """Ghép âm thanh cuối lên hình đã dựng: lời đọc (nếu có) + nhạc nền (nếu có)."""
    if narration_path and music_cfg:
        music_src = ROOT / music_cfg["file"]
        if not music_src.exists():
            print(f"ERROR: không tìm thấy file nhạc nền: {music_src}")
            sys.exit(1)
        volume = music_cfg.get("volume", MUSIC_VOLUME_DEFAULT)
        fade_out_start = max(0.0, total_duration - MUSIC_FADE_OUT)
        run([
            "ffmpeg", "-y",
            "-i", str(visual_path), "-i", str(narration_path), "-i", str(music_src),
            "-filter_complex",
            (
                f"[1:a]apad=whole_dur={total_duration}[narr];"
                f"[2:a]atrim=0:{total_duration},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={MUSIC_FADE_IN},"
                f"afade=t=out:st={fade_out_start}:d={MUSIC_FADE_OUT},"
                f"volume={volume}[music];"
                f"[narr][music]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[aout]"
            ),
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart",
            str(out_path),
        ])
    elif narration_path:
        run([
            "ffmpeg", "-y",
            "-i", str(visual_path), "-i", str(narration_path),
            "-map", "0:v", "-map", "1:a",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart",
            str(out_path),
        ])
    elif music_cfg:
        music_src = ROOT / music_cfg["file"]
        if not music_src.exists():
            print(f"ERROR: không tìm thấy file nhạc nền: {music_src}")
            sys.exit(1)
        volume = music_cfg.get("volume", MUSIC_VOLUME_DEFAULT)
        fade_out_start = max(0.0, total_duration - MUSIC_FADE_OUT)
        run([
            "ffmpeg", "-y",
            "-i", str(visual_path), "-i", str(music_src),
            "-filter_complex",
            (
                f"[1:a]atrim=0:{total_duration},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={MUSIC_FADE_IN},"
                f"afade=t=out:st={fade_out_start}:d={MUSIC_FADE_OUT},"
                f"volume={volume}[aout]"
            ),
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
            "-movflags", "+faststart",
            str(out_path),
        ])


def build_video(config):
    configure_format(config.get("format", "portrait"))
    slug = config["slug"]
    clips = config["clips"]
    captions = config.get("captions", [])
    noi_bat = config.get("kieu_chu") == "noi_bat"
    narration_cfg = config.get("narration")
    music_cfg = config.get("music")
    end_card_lines = config.get("end_card_text", "Nhắn Zalo để đặt hàng").split("\n")
    end_card_text_en = config.get("end_card_text_en")
    end_card_lines_en = end_card_text_en.split("\n") if end_card_text_en else None

    OUTPUT_DIR.mkdir(exist_ok=True)
    out_path = OUTPUT_DIR / f"{slug}.mp4"

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)

        # 1) Cắt từng đoạn clip thật.
        segment_paths = []
        durations = []
        for i, clip in enumerate(clips):
            src = MEDIA_ROOT / clip["file"]
            if not src.exists():
                print(f"ERROR: không tìm thấy clip thật: {src}")
                sys.exit(1)
            duration = clip["duration"]
            seg_path = tmp / f"seg{i}.mp4"
            trim_clip(src, clip.get("start", 0), duration, seg_path, motion=clip.get("motion", "zoom"))
            segment_paths.append(seg_path)
            durations.append(duration)

        # 2) Nối các clip quy trình bằng crossfade (mượt hơn cắt cứng), rồi
        #    lấy offset tuyệt đối thật của từng clip để canh chữ caption cho
        #    đúng lúc — KHÔNG dùng cộng dồn thô nữa vì crossfade rút ngắn
        #    thời lượng tổng.
        transitioned = tmp / "transitioned.mp4"
        caption_offsets = crossfade_sequence(segment_paths, durations, TRANSITION_SECONDS, transitioned)
        body_duration = ffprobe_duration(transitioned)

        # 2b) Giọng đọc AI (tuỳ chọn) — tạo trước để biết lời đọc dài bao
        #     nhiêu giây, từ đó quyết định thẻ kết thúc có cần kéo dài thêm
        #     không (để lời đọc không bị cắt cụt giữa chừng).
        narration_path = None
        end_card_duration = END_CARD_SECONDS
        if narration_cfg:
            narration_path = tmp / "narration.mp3"
            voice = narration_cfg.get("voice", DEFAULT_VOICE)
            if narration_cfg.get("recorded"):
                generate_recorded_narration(narration_cfg, narration_path, tmp,
                                            anchors=narration_anchors(config))
            elif narration_cfg.get("natural"):
                generate_natural_narration(narration_cfg, voice, narration_path, tmp,
                                           anchors=narration_anchors(config))
            else:
                generate_narration(narration_cfg["text"].replace("|", " "), voice, narration_path,
                                   rate=narration_cfg.get("rate"))
            narration_duration = ffprobe_duration(narration_path)
            needed_total = narration_duration + 0.3  # đệm nhỏ để lời đọc không bị cắt cụt
            if needed_total > body_duration + end_card_duration:
                extended = needed_total - body_duration
                if extended > MAX_END_CARD_SECONDS:
                    print(
                        f"CẢNH BÁO: lời đọc ({narration_duration:.1f}s) dài hơn nhiều so với video "
                        f"({body_duration:.1f}s) — thẻ kết thúc bị chặn ở {MAX_END_CARD_SECONDS}s, "
                        f"lời đọc có thể bị cắt cụt. Rút ngắn narration.text hoặc thêm clip.",
                        file=sys.stderr,
                    )
                    extended = MAX_END_CARD_SECONDS
                end_card_duration = extended
                print(f"Lời đọc dài hơn video gốc — kéo dài thẻ kết thúc lên {end_card_duration:.1f}s.")

        # 3) Thẻ kết thúc — nối vào bằng cắt cứng (không crossfade), giữ cảm
        #    giác "chốt lại" rõ ràng khi chuyển sang màn hình thương hiệu.
        end_card_path = tmp / "endcard.mp4"
        build_end_card(
            end_card_lines, end_card_path, tmp,
            duration=end_card_duration, text_lines_en=end_card_lines_en,
        )

        concat_list = tmp / "concat.txt"
        concat_list.write_text(
            "\n".join(f"file '{to_posix(p)}'" for p in [transitioned, end_card_path]),
            encoding="utf-8",
        )
        concatenated = tmp / "concatenated.mp4"
        run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
            "-c", "copy", str(concatenated),
        ])

        # 4) Đè chữ caption đúng lúc (dùng textfile để chữ có dấu tiếng Việt
        #    không bị lỗi escape trong ffmpeg filter). Video-only ở bước này
        #    — âm thanh (nếu có lời đọc) được ghép ở bước 5, sau cùng.
        visual_path = tmp / "visual.mp4" if (narration_path or music_cfg) else out_path
        watermark = config.get("watermark", True) and LOGO.exists()
        if captions or watermark:
            # Tính trước mọi mốc bắt đầu, rồi CẮT BỚT mốc kết thúc của mỗi chữ
            # tại đúng lúc chữ tiếp theo xuất hiện — nếu không, 2 chữ liền
            # nhau sẽ đè lên nhau trong đúng khoảng crossfade (chữ cũ chưa
            # kịp tắt thì chữ mới đã hiện).
            starts_abs = [
                caption_offsets[cap.get("clip_index", i)] + cap.get("start", 0)
                for i, cap in enumerate(captions)
            ]
            natural_ends = [starts_abs[i] + cap.get("duration", 3) for i, cap in enumerate(captions)]
            sorted_starts = sorted(starts_abs)
            ends_abs = []
            for i in range(len(captions)):
                end = natural_ends[i]
                for s in sorted_starts:
                    if starts_abs[i] < s < end:
                        end = s
                        break
                ends_abs.append(end)

            filter_lines = ["[0:v]null[v0]"]
            cur = "v0"
            if watermark:
                # Logo THOC nhỏ góc trên phải, chỉ trong phần quy trình (thẻ kết thúc đã có logo to).
                m = L["wm_margin"]
                filter_lines.append(f"[1:v]scale={WATERMARK_SIZE}:-1,format=rgba,colorchannelmixer=aa=0.92[wm]")
                filter_lines.append(
                    f"[v0][wm]overlay=W-w-{m}:{m}:shortest=1:enable='lt(t,{body_duration:.3f})'[vw]"
                )
                cur = "vw"
            stage = 0
            for i, cap in enumerate(captions):
                start_abs = starts_abs[i]
                end_abs = ends_abs[i]
                fade_alpha = (
                    f"if(lt(t,{start_abs}+{TEXT_FADE_SECONDS}),(t-{start_abs})/{TEXT_FADE_SECONDS},"
                    f"if(gt(t,{end_abs}-{TEXT_FADE_SECONDS}),({end_abs}-t)/{TEXT_FADE_SECONDS},1))"
                )
                enable = f"enable='between(t,{start_abs},{end_abs})'"

                if noi_bat and "\n" not in cap["text"]:
                    # Kiểu "noi_bat": dải xanh thương hiệu, chữ kem, từ khoá *...* màu cam
                    # nghiêng; caption đầu = câu móc chữ to. Các đoạn chữ vẽ nối tiếp nhau.
                    size = int(L["font"] * (MOC_PHONG_TO if i == 0 else 1))
                    doan = tach_tu_nhan(cap["text"])
                    rong = [do_rong(t, FONT_NHAN if nhan else FONT_BOLD, size) for t, nhan in doan]
                    tong = sum(rong)
                    if tong > WIDTH - 60:  # quá rộng -> thu nhỏ cho vừa khung
                        size = int(size * (WIDTH - 60) / tong)
                        rong = [do_rong(t, FONT_NHAN if nhan else FONT_BOLD, size) for t, nhan in doan]
                        tong = sum(rong)
                    band_h = L["band"] + (60 if i == 0 else 0)
                    stage += 1
                    box_out = f"s{stage}"
                    filter_lines.append(
                        f"[{cur}]drawbox=x=0:y={HEIGHT-band_h}:w={WIDTH}:h={band_h}:"
                        f"color={MAU_NEN}:t=fill:{enable}[{box_out}]"
                    )
                    cur = box_out
                    x = (WIDTH - tong) / 2
                    y = HEIGHT - L["text_dy"] - (30 if i == 0 else 0)
                    for j, ((t, nhan), w_) in enumerate(zip(doan, rong)):
                        f_ = tmp / f"cap{i}_{j}.txt"
                        f_.write_text(t, encoding="utf-8")
                        stage += 1
                        out_ = f"s{stage}"
                        filter_lines.append(
                            f"[{cur}]drawtext=fontfile='{esc_filter_path(FONT_NHAN if nhan else FONT_BOLD)}':"
                            f"expansion=none:textfile='{esc_filter_path(f_)}':"
                            f"fontcolor={MAU_NHAN if nhan else MAU_CHU}:fontsize={size}:"
                            f"x={x:.1f}:y={y}:alpha='{fade_alpha}':{enable}[{out_}]"
                        )
                        cur = out_
                        x += w_
                else:
                    band_h = L['band']
                    # Dòng chữ tiếng Việt (chính) — dải dưới cùng, như cũ.
                    txt_file = tmp / f"cap{i}.txt"
                    txt_file.write_text(cap["text"].replace("*", ""), encoding="utf-8")
                    stage += 1
                    box_out = f"s{stage}"
                    filter_lines.append(
                        f"[{cur}]drawbox=x=0:y={HEIGHT-L['band']}:w={WIDTH}:h={L['band']}:"
                        f"color=black@0.55:t=fill:{enable}[{box_out}]"
                    )
                    cur = box_out
                    stage += 1
                    text_out = f"s{stage}"
                    filter_lines.append(
                        f"[{cur}]drawtext=fontfile='{esc_filter_path(FONT_BOLD)}':expansion=none:"
                        f"textfile='{esc_filter_path(txt_file)}':fontcolor=white:fontsize={L['font']}:"
                        f"line_spacing=8:x=(w-text_w)/2:y={HEIGHT-L['text_dy']}:"
                        f"alpha='{fade_alpha}':{enable}[{text_out}]"
                    )
                    cur = text_out

                # Phụ đề tiếng Anh (phụ, tuỳ chọn) — dải ngay phía trên, chữ
                # nhỏ hơn + nghiêng để rõ đây là bản dịch, không phải chữ chính.
                text_en = cap.get("text_en")
                if text_en:
                    en_txt_file = tmp / f"cap{i}_en.txt"
                    en_txt_file.write_text(text_en, encoding="utf-8")
                    en_band_y = HEIGHT - band_h - L['en_band']
                    stage += 1
                    en_box_out = f"s{stage}"
                    filter_lines.append(
                        f"[{cur}]drawbox=x=0:y={en_band_y}:w={WIDTH}:h={L['en_band']}:"
                        f"color=black@0.4:t=fill:{enable}[{en_box_out}]"
                    )
                    cur = en_box_out
                    stage += 1
                    en_text_out = f"s{stage}"
                    filter_lines.append(
                        f"[{cur}]drawtext=fontfile='{esc_filter_path(FONT_ITALIC)}':expansion=none:"
                        f"textfile='{esc_filter_path(en_txt_file)}':fontcolor=0xE8E8E8:fontsize={L['en_font']}:"
                        f"line_spacing=6:x=(w-text_w)/2:y={en_band_y + (L['en_band'] - L['en_font']) // 2}:"
                        f"alpha='{fade_alpha}':{enable}[{en_text_out}]"
                    )
                    cur = en_text_out

            filter_lines.append(f"[{cur}]null[vout]")
            filter_script = tmp / "captions.txt"
            filter_script.write_text(";\n".join(filter_lines), encoding="utf-8")

            run([
                "ffmpeg", "-y", "-i", str(concatenated),
                *(["-loop", "1", "-i", str(LOGO)] if watermark else []),
                "-filter_complex_script", str(filter_script),
                "-map", "[vout]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(visual_path),
            ])
        else:
            shutil.copy(concatenated, visual_path)

        # 5) Ghép âm thanh cuối: lời đọc AI (nếu có) + nhạc nền (nếu có) —
        #    video đã được đảm bảo đủ dài ở bước 2b nên không cần cắt lời
        #    đọc. KHÔNG dùng -shortest: nếu lời đọc NGẮN hơn video (hết
        #    trước đoạn thẻ kết thúc), -shortest sẽ cắt cụt mất cả đoạn hình
        #    ảnh còn lại — hình luôn phải chạy hết, phần cuối im lặng (hoặc
        #    chỉ còn nhạc nền) nếu lời đọc đã xong sớm.
        mix_audio(visual_path, narration_path, music_cfg,
                  body_duration + end_card_duration, out_path)

    caption_path = out_path.with_name(out_path.stem + "_caption.txt")
    if not caption_path.exists():
        caption_path.write_text("", encoding="utf-8")
    print(f"Đã tạo: {out_path}")


def rebuild_audio_only(config):
    """Chỉ làm lại lời đọc + nhạc, GIỮ NGUYÊN hình của output/<slug>.mp4 đã dựng
    (chép thẳng luồng hình, không mã hoá lại). Dùng khi chỉ đổi giọng/lời đọc —
    dựng lại cả hình trên máy 4GB RAM từng hết bộ nhớ giữa chừng (2026-11-02).
    Lời đọc không được dài hơn video cũ (không kéo dài thẻ kết thúc được)."""
    configure_format(config.get("format", "portrait"))
    out_path = OUTPUT_DIR / f"{config['slug']}.mp4"
    if not out_path.exists():
        print(f"ERROR: chưa có {out_path} — dựng đầy đủ 1 lần trước (bỏ --chi-am-thanh).")
        sys.exit(1)
    narration_cfg = config.get("narration")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        visual_path = tmp / "visual.mp4"
        run(["ffmpeg", "-y", "-i", str(out_path), "-map", "0:v", "-c:v", "copy", str(visual_path)])
        total = ffprobe_duration(visual_path)
        narration_path = None
        if narration_cfg:
            narration_path = tmp / "narration.mp3"
            voice = narration_cfg.get("voice", DEFAULT_VOICE)
            if narration_cfg.get("recorded"):
                generate_recorded_narration(narration_cfg, narration_path, tmp,
                                            anchors=narration_anchors(config))
            elif narration_cfg.get("natural"):
                generate_natural_narration(narration_cfg, voice, narration_path, tmp,
                                           anchors=narration_anchors(config))
            else:
                generate_narration(narration_cfg["text"].replace("|", " "), voice, narration_path,
                                   rate=narration_cfg.get("rate"))
            n = ffprobe_duration(narration_path)
            print(f"Lời đọc {n:.1f}s / video {total:.1f}s")
            if n > total - 0.3:
                print("ERROR: lời đọc dài hơn video cũ — dựng đầy đủ (bỏ --chi-am-thanh) để kéo dài thẻ kết thúc.")
                sys.exit(1)
        mix_audio(visual_path, narration_path, config.get("music"), total, out_path)
    print(f"Đã thay âm thanh: {out_path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", required=True, help="đường dẫn file JSON mô tả video")
    parser.add_argument("--chi-am-thanh", action="store_true",
                        help="chỉ làm lại lời đọc + nhạc, giữ nguyên hình video đã dựng (nhẹ máy)")
    args = parser.parse_args()

    if shutil.which("ffmpeg") is None:
        print("ERROR: không tìm thấy ffmpeg trên PATH.")
        sys.exit(1)
    if shutil.which("ffprobe") is None:
        print("ERROR: không tìm thấy ffprobe trên PATH.")
        sys.exit(1)

    with open(args.config, encoding="utf-8") as f:
        config = json.load(f)

    if args.chi_am_thanh:
        rebuild_audio_only(config)
    else:
        build_video(config)


if __name__ == "__main__":
    main()
