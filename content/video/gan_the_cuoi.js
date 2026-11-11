// Thẻ cuối có hiệu ứng (giá + khối lượng + Zalo) thay cho thẻ chữ tĩnh ở cuối video thật.
// Chỉ dùng ffmpeg (nhẹ, chạy được trên máy này). Giá lấy từ data/products.json, không gõ tay.
//
//   node content/video/gan_the_cuoi.js the <san-day|cam|chung> [giây=3]      -> chỉ tạo thẻ mẫu vào content/video/the_cuoi/
//   node content/video/gan_the_cuoi.js gan <video.mp4> <san-day|cam|chung|tu-dong> [ra.mp4]
//       Tìm đoạn thẻ cũ (nền xanh) ở cuối video, phủ thẻ mới đúng đoạn đó. GIỮ NGUYÊN tiếng (lời đọc không bị cắt).
//       Không có [ra.mp4] thì ghi đè video sau khi chép bản gốc vào _video_goc/ cạnh nó.
//   node content/video/gan_the_cuoi.js lo <thư mục đợt đăng> [từ ngày MMDD]
//       Chạy cho cả đợt content/dang_da_kenh/<đợt>/NN_MMDD_slug/video.mp4 (tự đoán sản phẩm từ noi-dung.txt).
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");

const ROOT = path.join(__dirname, "..", "..");
const W = 1080, H = 1920, FPS = 30;
const FONT_B = "C:/Windows/Fonts/cambriab.ttf"; // Cambria: dấu kép tiếng Việt (ắ, ặ...) không bị tách
const LOGO = path.join(__dirname, "logo-thoc-tron.png");
const OLD_BG = [48, 80, 54]; // màu nền thẻ cũ (đo từ video đã dựng), sai số cho phép bên dưới
const C = { bg: "0x1f3a26", cream: "0xf6efe0", ink: "0x1f3a26", gold: "0xf2c14e", price: "0xa4521c" };

const P = JSON.parse(fs.readFileSync(path.join(ROOT, "data/products.json"), "utf8"));
const prod = (id) => P.products.find((p) => p.id === id);
const vnd = (n) => n.toLocaleString("de-DE") + "đ"; // 155000 -> 155.000đ
const zalo = P.contact.zalo.replace(/(\d{4})(\d{3})(\d{3})/, "$1 $2 $3");

function spec(kind) {
  if (kind === "san-day") {
    const v = prod("tinh-bot-san-day").variants.filter((x) => x.price_vnd);
    return { title: "Tinh Bột Sắn Dây", sub: "Làm tại nhà · không chất tẩy trắng", rows: v.map((x) => [x.package.replace(/^t/, "T"), vnd(x.price_vnd)]) };
  }
  if (kind === "cam") {
    const v = prod("cam-duong-canh").variants.filter((x) => x.price_vnd);
    return { title: "Cam Đường Canh", sub: "VietGAP · mùa khoảng tháng 11 âm lịch", rows: v.map((x) => [x.package.replace(/^t/, "T"), vnd(x.price_vnd)]) };
  }
  if (kind === "chung") {
    const min = (id) => Math.min(...prod(id).variants.filter((x) => x.price_vnd).map((x) => x.price_vnd));
    return { title: "Thế Hưng Organic", sub: "Nông sản nhà làm · Lạng Sơn", rows: [["Sắn dây", "từ " + vnd(min("tinh-bot-san-day"))], ["Cam Đường Canh", "từ " + vnd(min("cam-duong-canh"))]] };
  }
  throw new Error("Loại thẻ: san-day | cam | chung");
}

const ff = (args) => execFileSync("ffmpeg", ["-v", "error", "-y", ...args], { stdio: ["ignore", "pipe", "inherit"], maxBuffer: 1 << 26 });
const fp = (p) => p.replace(/\\/g, "/").replace(/:/g, "\\:");

function makeCard(kind, dur, out) {
  const s = spec(kind);
  const [fa, fb] = kind === "chung" ? [48, 50] : [58, 60]; // hàng "chung" có tên dài
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "thoc-card-"));
  const txt = (name, str) => { const f = path.join(tmp, name + ".txt"); fs.writeFileSync(f, str); return fp(f); };
  // chữ trượt vào: từ dưới lên (up) hoặc từ phải sang (right), hiện dần trong 0.35s kể từ t0
  const ease = (t0) => `max(0\\,1-(t-${t0})/0.35)`;
  const alpha = (t0) => `clip((t-${t0})/0.3\\,0\\,1)`;
  const text = (file, size, color, x, y, t0, mode = "up") => {
    const xx = mode === "right" ? `${x}+500*pow(${ease(t0)}\\,2)` : x;
    const yy = mode === "up" ? `${y}+80*pow(${ease(t0)}\\,2)` : y;
    return `drawtext=fontfile='${fp(FONT_B)}':textfile='${file}':fontsize=${size}:fontcolor=${color}:x=${xx}:y=${yy}:alpha='${alpha(t0)}':enable='gte(t\\,${t0})'`;
  };
  const box = (y, h, color, t0) => `drawbox=x=100:y=${y}:w=880:h=${h}:color=${color}:t=fill:enable='gte(t\\,${t0})'`;
  const f = [
    `[1:v]scale=300:-1,format=rgba,fade=in:st=0.05:d=0.45:alpha=1[lg]`,
    `[0:v][lg]overlay=(W-w)/2:300[b]`,
    `[b]` + [
      `drawbox=x=440:y=640:w=200:h=6:color=${C.gold}:t=fill:enable='gte(t\\,0.35)'`,
      text(txt("title", s.title), 84, C.cream, "(w-text_w)/2", 680, 0.3),
      text(txt("sub", s.sub), 44, C.gold, "(w-text_w)/2", 800, 0.5),
      ...s.rows.flatMap(([a, b], i) => {
        const y = 900 + i * 175, t0 = 0.75 + i * 0.25;
        return [box(y, 145, C.cream, t0), text(txt("ra" + i, a), fa, C.ink, 140, y + (kind === "chung" ? 46 : 40), t0, "right"), text(txt("rb" + i, b), fb, C.price, `940-text_w`, y + (kind === "chung" ? 46 : 40), t0 + 0.1, "right")];
      }),
      box(1265, 140, C.gold, 1.35),
      text(txt("zalo", `Nhắn Zalo ${zalo}`), 64, C.ink, "(w-text_w)/2", 1300, 1.35),
      text(txt("ship", `${P.contact.shipping_area} · thehungorganic.com`), 40, C.cream, "(w-text_w)/2", 1440, 1.6),
    ].join(",") + "[v]",
  ].join(";");
  ff(["-f", "lavfi", "-i", `color=c=${C.bg}:s=${W}x${H}:d=${dur}:r=${FPS}`, "-loop", "1", "-t", String(dur), "-i", LOGO,
    "-filter_complex", f, "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", out]);
  fs.rmSync(tmp, { recursive: true, force: true });
}

const durOf = (f) => +execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).toString().trim();

// Tìm giây bắt đầu thẻ cũ: lấy mẫu góc trên-trái 10 khung/giây trong 25 giây cuối, đi ngược từ cuối
// tới khi màu không còn là nền xanh cũ.
function oldCardStart(video) {
  const d = durOf(video), from = Math.max(0, d - 25);
  const raw = ff(["-ss", String(from), "-i", video, "-vf", "fps=10,crop=40:40:12:12,scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]);
  const n = Math.floor(raw.length / 3);
  const isBg = (i) => [0, 1, 2].every((k) => Math.abs(raw[i * 3 + k] - OLD_BG[k]) <= 14);
  let i = n - 1;
  if (!isBg(i)) return null;
  while (i > 0 && isBg(i - 1)) i--;
  return +(from + i / 10).toFixed(2);
}

function guessKind(folder) {
  const f = path.join(folder, "noi-dung.txt");
  const t = fs.existsSync(f) ? fs.readFileSync(f, "utf8").toLowerCase() : "";
  const cam = (t.match(/cam đường canh|cam đường|thùng cam|mùa cam/g) || []).length;
  const sd = (t.match(/sắn dây/g) || []).length;
  if (cam > sd * 1.5) return "cam";
  if (sd > cam * 1.5) return "san-day";
  return "chung";
}

function attach(video, kind, out) {
  const start = oldCardStart(video);
  if (start == null) { console.log(`  bỏ qua (không thấy thẻ nền xanh cũ ở cuối): ${video}`); return false; }
  const d = durOf(video), len = +(d - start).toFixed(2);
  if (len < 1.5) { console.log(`  bỏ qua (thẻ cũ quá ngắn ${len}s): ${video}`); return false; }
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "thoc-att-"));
  const card = path.join(tmp, "card.mp4");
  makeCard(kind, len, card);
  let target = out;
  if (!target) {
    const bak = path.join(path.dirname(video), "_video_goc");
    fs.mkdirSync(bak, { recursive: true });
    const keep = path.join(bak, path.basename(video));
    if (!fs.existsSync(keep)) fs.copyFileSync(video, keep);
    target = path.join(tmp, "out.mp4");
  }
  ff(["-i", video, "-i", card, "-filter_complex", `[1:v]setpts=PTS+${start}/TB[c];[0:v][c]overlay=enable='gte(t\\,${start})':eof_action=pass[v]`,
    "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", target]);
  if (!out) fs.copyFileSync(target, video);
  fs.rmSync(tmp, { recursive: true, force: true });
  console.log(`  ✓ ${kind} từ giây ${start} (${len}s): ${out || video}`);
  return true;
}

const [cmd, a, b, c] = process.argv.slice(2);
if (cmd === "the") {
  const dir = path.join(__dirname, "the_cuoi");
  fs.mkdirSync(dir, { recursive: true });
  const out = path.join(dir, `the-cuoi-${a}.mp4`);
  makeCard(a, +(b || 3), out);
  console.log(out);
} else if (cmd === "gan") {
  attach(path.resolve(a), b === "tu-dong" ? guessKind(path.dirname(path.resolve(a))) : b, c && path.resolve(c));
} else if (cmd === "lo") {
  const base = path.resolve(a);
  for (const name of fs.readdirSync(base).sort()) {
    const m = name.match(/^\d+_(\d{4})_/);
    if (!m || (b && m[1] < b)) continue;
    const v = path.join(base, name, "video.mp4");
    if (!fs.existsSync(v)) continue;
    const kind = guessKind(path.join(base, name));
    console.log(`${name} → ${kind}`);
    attach(v, kind);
  }
} else {
  console.log(fs.readFileSync(__filename, "utf8").split("\n").slice(0, 10).join("\n"));
}
