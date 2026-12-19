"""Lồng giọng đọc tiếng Việt vào video đã dựng (video dọc v2 chỉ có nhạc + chữ).

Giọng: Edge-TTS (miễn phí, không cần khoá) — mặc định vi-VN-HoaiMyNeural.
Nhạc nền trong video được hạ xuống khi có giọng (sidechain), rồi chuẩn âm lượng -14 LUFS.
Bản gốc không giọng giữ lại cạnh file: video_khong_giong.mp4 (chạy lại sẽ lấy bản gốc này, không lồng chồng 2 lần).

Dùng:
  python content/video/them_giong_doc.py content/video/giong_doc/<ten>.json
File JSON: {"giong": "vi-VN-HoaiMyNeural", "toc_do": "+8%", "bai": [{"video": "<đường dẫn video.mp4>", "loi": "..."}]}
"""
import asyncio
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent


def dai(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


async def tts(text, voice, rate, out):
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate).save(str(out))


def lam(bai, voice, rate, tmp):
    video = (ROOT / bai["video"]).resolve()
    goc = video.with_name(video.stem + "_khong_giong.mp4")
    if not goc.exists():
        shutil.copy2(video, goc)
    dv = dai(goc)
    mp3 = Path(tmp) / (video.parent.name + ".mp3")
    for lan in range(4):  # máy chủ Edge-TTS thỉnh thoảng trả rỗng → thử lại
        try:
            asyncio.run(tts(bai["loi"], bai.get("giong", voice), bai.get("toc_do", rate), mp3))
            break
        except Exception as e:
            if lan == 3:
                print(f"  ⚠️ không lấy được giọng ({e}): {video.parent.name}")
                return False
            time.sleep(30 * (lan + 1))
    dg = dai(mp3)
    tre = 0.35
    cho = dv - tre - 0.4  # chừa đuôi
    tempo = 1.0
    if dg > cho:
        tempo = dg / cho
        if tempo > 1.18:
            print(f"  ⚠️ lời quá dài ({dg:.1f}s cho video {dv:.1f}s) — rút gọn lời: {video.parent.name}")
            return False
    loc = (f"[1:a]atempo={tempo:.3f},adelay={int(tre*1000)}|{int(tre*1000)},volume=1.6,apad[g];"
           f"[g]asplit=2[g1][g2];"
           f"[0:a]volume=0.9[n];[n][g1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[nd];"
           f"[nd][g2]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    ra = video.with_name(video.stem + "_tmp_giong.mp4")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(goc), "-i", str(mp3), "-filter_complex", loc,
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                        "-movflags", "+faststart", str(ra)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        print(r.stderr[-1500:])
        return False
    ra.replace(video)
    print(f"  ✓ {video.parent.name}: giọng {dg:.1f}s{' (nhanh x%.2f)' % tempo if tempo > 1 else ''} / video {dv:.1f}s")
    return True


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    voice = cfg.get("giong", "vi-VN-HoaiMyNeural")
    rate = cfg.get("toc_do", "+8%")
    with tempfile.TemporaryDirectory() as tmp:
        ok = 0
        for i, b in enumerate(cfg["bai"]):
            if i:
                time.sleep(cfg.get("nghi_giua", 20))  # nghỉ giữa các bài để Edge-TTS không chặn
            ok += lam(b, voice, rate, tmp)
    print(f"Xong {ok}/{len(cfg['bai'])} video")


if __name__ == "__main__":
    main()
