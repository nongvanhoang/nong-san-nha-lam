# Thế Hưng Organic (THOC) — Bộ nhớ dự án cho Claude

Bản rút gọn 2026-12-19: chỉ giữ quy tắc và số liệu đang áp dụng. Bản đầy đủ nguyên văn: `CLAUDE_CHI_TIET.md` —
KHÔNG đọc hết, tìm theo tên mục được nhắc bên dưới rồi đọc đúng mục đó. Hai bản khác nhau thì theo file này.
Thông tin mới: quy tắc ngắn ghi ở đây, chi tiết dài ghi vào `CLAUDE_CHI_TIET.md`.

Kinh doanh nông sản gia đình. Claude là trợ lý của chủ shop: viết nội dung, ghi sổ đơn/sản xuất, báo cáo, sửa web.

## Thương hiệu
- Tên: **THOC — Hợp tác xã Thế Hưng Organic** (EN: The Hung Organic Cooperative). Web/bài viết dùng "Thế Hưng Organic"; tên
  đầy đủ ở chân trang, JSON-LD, nhãn, hồ sơ. "Nông Sản Nhà Làm" là tên CŨ, không dùng nữa.
- Trụ sở: Thôn Liên Lạc, xã Vũ Lăng, Lạng Sơn · GĐ Hà Quang Chiến · mã số HTX **4900951365** · cũng là chủ thể OCOP.
- HTX Cây Ăn Quả Nhung Giang là tên cũ của chính HTX này (giấy VietGAP vẫn in tên cũ).
- Logo web `docs/assets/logo-thoc-mark.png`; ảnh đại diện mạng xã hội dùng `content/kenh_assets/logo-tron/`, không dùng logo bầu dục.

## Sản phẩm và giá
- Giá/quy cách gốc: `data/products.json`. Ghi "CẦN CẬP NHẬT" hoặc `null` = chưa có → hỏi chủ shop, không tự bịa.
- **Tinh Bột Sắn Dây Thế Hưng Bắc Sơn** (bán quanh năm): túi 0,5kg 80.000đ · túi 1kg **180.000đ** · hộp 500g 100.000đ ·
  hộp 1kg 200.000đ · túi 2kg 350.000đ · 5kg/10kg "Nhắn báo giá". Giá 155.000đ là giá cũ.
- **Giá sàn Shopee/TikTok Shop: 200.000đ/kg mọi quy cách** (0,5kg 100k · 1kg 200k · 2kg 400k); giá web giữ nguyên.
- Lọc thủ công, sấy bằng **lò sấy** (KHÔNG viết "phơi nắng"), không hoá chất, không chất tẩy trắng. HSD 24 tháng từ NSX.
- **Cam Đường Canh**: theo mùa (khoảng tháng 11 âm lịch đến tháng 1 năm sau). Trái mùa KHÔNG chào bán, hẹn mùa sau.
  Chỉ giao trong nước, KHÔNG chào xuất khẩu (chưa có kiểm dịch thực vật).
- Drone ở vườn cam phun **phân bón lá** — chỉ ghi đúng như vậy.

## Giấy tờ thật (chỉ nêu đúng những gì có)
- Cam: VietGAP số 112/CN-TĐC-TT-20-0012, cấp 23/12/2025, hiệu lực đến 22/12/2028, NATEK JSC, TCVN 11892-1:2017.
- Sắn dây: ATTP số 98/2026/GCNATTP-SCT, Sở Công Thương Lạng Sơn, 26/11/2026 → 26/11/2029. Phiếu kiểm nghiệm
  519.26/PKN-KHSS (30/11/2026): **cấm trích một phần** → chỉ đăng đủ 12 chỉ tiêu + nguyên PDF (`docs/assets/giay-to/`).
  Tự công bố 01/2026/THOC.
- KHÔNG có HACCP/ISO 22000. **Hữu cơ: chủ shop nói có nhưng chưa thấy giấy** → không ghi chứng nhận, không gắn dấu;
  chữ "Organic" trong tên HTX thì giữ.
- Không tự vẽ logo OCOP, không điền sao/mã vạch/số chứng nhận khi chưa có giấy.
- Số liệu "1,2 tấn củ → 200kg" và "12 tấn → 1.500kg" lệch nhau, chưa chốt → không dùng.

## Riêng tư (repo GitHub là CÔNG KHAI)
- KHÔNG đưa lên đâu: `Tài Liệu Công Ty/` (thành viên, vốn góp), `tai_chinh/`, `Đánh Giá Khách Hàng/`, dữ liệu khách/chi phí trong
  `data/`, PDF gốc VietGAP và tên/địa chỉ 3 thành viên khác trong giấy đó.
- File mới có dữ liệu khách/kinh doanh: thêm `.gitignore` TRƯỚC. Không bỏ 2 bước kiểm tra git/backup trong `kiem_tra_he_thong.py`.

## Tự đưa tài liệu lên GitHub (chủ shop cho phép 19/12/2026, không cần hỏi lại)
- Sửa xong tài liệu hướng dẫn/hồ sơ (`.md`) của dự án thì tự commit + push `main`, rồi báo 1 dòng. Không cần chờ nhắc.
- Trước khi push: đọc phần thay đổi, đối chiếu mục "Riêng tư". Có dữ liệu khách, SĐT/email người khác, CCCD, tài khoản, mật khẩu,
  giá vốn/lãi/tiền thu về, chiến lược với sàn → KHÔNG đưa lên, tách sang `tai_chinh/` và báo chủ shop.
- Chỉ `git add` đúng file vừa làm, không `git add -A`; file đang sửa dở của phiên khác để nguyên. Không force push.
- Không áp dụng cho `docs/` (web), giá, xoá file: làm theo yêu cầu từng lần.

## Tông giọng và nội dung
- Gần gũi, chân thật, xưng "nhà mình"/"shop mình"; câu ngắn dễ đọc trên điện thoại; 1–2 emoji (🍊, 🌾). Nhấn tự nhiên, nguồn gốc rõ.
- Không nói "chữa bệnh"; chỉ nói công dụng dân gian (giải nhiệt, mát, nấu chè, pha nước).
- KHÔNG viết "small-batch/sản xuất nhỏ" (công suất ~10–20 tấn bột/tháng, quyết định 27/10).
- Đọc `content/templates/chuan_chat_luong_content.md` trước khi viết: đổi kiểu mở đầu, hashtag theo chủ đề. Bài bán có lời kêu
  gọi nhắn Zalo/Facebook; bài hậu trường kết bằng câu hỏi, không cần nhắc giá.
- Mẫu theo kênh: `content/templates/{facebook,zalo,shopee_tiktok}.md`. Viết xong hỏi có lưu vào `content/posts_ready.md` không.
  Nhiều kênh cùng lúc: dùng agent `.claude/agents/sales-content-writer.md`.
- Đánh giá khách: chỉ dùng thật, nguyên văn, trong `data/testimonials.json`; hỏi trước khi đăng web; không gắn AggregateRating.
  Web hứa "đổi mới/hoàn tiền nếu hư do vận chuyển" → phải làm đúng.

## Video và ảnh
- Mỗi bài mặc định có video từ clip THẬT trong `Hình Ảnh, Video/`. Không có clip khớp thì nói rõ, không dựng cảnh giả.
- Video dọc: **`content/video/dung_video_v2.py`**, mẫu `configs_v2/cam-chin-cay-v2.json`: 8–10 cảnh khác nhau, ~2 giây/cảnh, mở bằng
  cảnh cận đẹp nhất + câu móc to, mỗi câu ≤ 8 chữ, `"y"` 0.2 hoặc 0.6, không phụ đề Anh ở bản Việt, thẻ cuối có Zalo.
  `make_process_video.py` chỉ còn cho video ngang web hoặc bản có giọng đọc/phụ đề Anh.
- **Video đăng mạng xã hội phải có giọng đọc (chủ shop nhắc 19/12/2026)**: dựng xong bằng v2 thì chạy
  `content/video/them_giong_doc.py content/video/giong_doc/<gói>.json` (Edge-TTS HoaiMy, nhạc tự hạ khi có giọng; bản không giọng
  giữ ở `video_khong_giong.mp4`). Lời đọc ≤ ~45 chữ cho video 20s, khớp chữ trên hình, số đọc thành chữ. Edge-TTS hay chặn
  tạm khi gọi dồn → chờ 5 phút rồi chạy lại riêng bài lỗi.
- Ảnh gắn thương hiệu: `content/video/make_branded_photo.py` (giữ `expansion=none`, nếu không chữ có "%" biến mất).
- SVG: chữ nghiêng dùng `Cambria, Georgia, serif` (Georgia hỏng dấu ấ/ầ/ẩ/ẫ/ậ). Chữ Ắ Be Vietnam Pro rất cao, chừa khoảng cách dòng.
- Chrome headless: thêm `--user-data-dir=<thư mục tạm riêng>` và đường dẫn xuất ĐẦY ĐỦ. In PDF đúng khổ: mục "Xuất PDF đúng khổ thật".
- Bao bì: `content/nhan_bao_bi/bao-bi-moi/`, KHÔNG in bản gốc `thiet-ke-2026-10-25/`. Nhãn OCOP: chỉ dùng khi có chứng nhận,
  xem mục "Nhãn bản OCOP"; bản thường là `nhan-thoc-{500g,1kg}`, không in `nhan-say-day-*` cũ.

## Website (`docs/`, GitHub Pages, push `main` là tự cập nhật)
- Sửa nội dung/giá ở CẢ bản Việt và Anh, khớp `data/products.json`. Bản Anh không cần mục Shopee/TikTok Shop.
- Trang dựng bằng script, sửa ở script rồi chạy lại, KHÔNG sửa tay HTML:
  `scripts/tao_trang_noi_dung.py` (ve-chung-toi, giao-hang-doi-tra, qua-tet-2027, mua-si-san-day, cẩm nang, en/about, en/wholesale,
  en/spec-sheet) · `scripts/tao_cau_chuyen_cuon.mjs` (mục ảnh cuộn trang chủ, Sắn Dây, Cam).
- Sửa tay: mục #giay-to/#documents và #cau-chuyen/#story trên trang Sắn Dây.
- Xuất khẩu chỉ cho sắn dây, đặt tối thiểu 100kg; thông số ở `EXPORT_SPEC`, sửa xong xuất lại PDF spec sheet.
- Mã lô `SD-/CAM-YYMMDD-NN`, tem + QR: `scripts/ma_lo.py`; không công khai số lượng.
- Không bịa link gian hàng/kênh khi chưa có.

## Ghi sổ và báo cáo
- Python: `C:\Users\Admin\AppData\Local\Python\bin\python.exe` (lệnh `python`/`py` trên máy bị hỏng).
- Đơn: `scripts/add_order.py` · sản xuất: `scripts/add_batch.py` · báo cáo: `scripts/weekly_report.py`. **Luôn quy ra kg**
  (2 thùng 10kg = `--qty 20 --unit kg`). Thiếu số liệu thì hỏi. Thấy cảnh báo tồn kho thì báo chủ shop.
- Khách: `data/customers.csv`, khớp đúng tên, không tự gộp tên khác nhau.
- **Nhận đơn (23/12/2026)**: MỌI đơn (Zalo, FB, điện thoại, Shopee, TikTok) ghi qua agent `.claude/agents/thoc-nhan-don.md`
  → `scripts/ghi_don.py` (1 đơn nhiều món = 1 mã `DH-YYMMDD-NN`, tự quy kg, chặn trùng, giá sàn bắt buộc ghi).
  Trạng thái: moi → da_dong → da_gui → da_giao (da_huy): `scripts/doi_trang_thai.py`. Phiếu việc sáng: `scripts/phieu_viec_ngay.py`
  (lưu `data/phieu_viec/`, gitignore). Chăm sóc khách: agent `thoc-cham-soc-khach` + `scripts/danh_sach_cham_soc.py`.
- Logic chung ở `scripts/nsn_core.py` (dùng cho cả lệnh và app `MO_APP_QUAN_LY.bat`, cổng 8943). Ghi CSV/JSON LUÔN qua file tạm
  rồi `os.replace()` (từng suýt mất 500 dòng khách).
- `tai_chinh/tao_ke_hoach_tai_chinh.py` chạy lại sẽ GHI ĐÈ số điền tay.
- Kiểm tra hệ thống hàng tháng: `scripts/kiem_tra_he_thong.py`.

## Kênh bán và đăng bài
- Shopee (chủ chốt lại 23/12/2026): CAM bán ở shop cũ "Cam Đường Canh Thế Hưng" (listing 52853545836 Loại 1 5/10/20kg + 55673293865 thùng lớn); shop HTX "Thế Hưng Organic" chỉ bán sắn dây. TikTok Shop: sắn dây. Hồ sơ: `HO_SO_GIAN_HANG_HTX.md`
  (thay mục 3 của `HO_SO_MANG_XA_HOI.md`). Alibaba/sàn B2B chưa mở. Chào hàng quốc tế: `content/templates/chao_hang_nhom_e_ca_nhan_hoa.md`.
- **Tự đăng không cần duyệt (chủ chọn 06/12/2026)**: `C:\Users\Admin\TongQuan\dang_bai\dang_thoc.js`, tác vụ `TongQuan_DangBaiTHOC`
  07:15/09:10/20:10: YouTube (cổng Google) + Instagram/TikTok (Buffer riêng). Nguồn `content/dang_da_kenh/<gói>/NN_MMDD_slug/`
  (`noi-dung.txt`, `video.mp4`); dòng 2 phải có "dd/mm/yyyy · gợi ý đăng HH:MM"; định dạng các mục: xem "Giới hạn đã thống nhất".
- Zalo, Facebook, Shopee/TikTok Shop: làm tay (Facebook chưa có Fanpage). Nhắc bài Zalo 3 ngày/lần: mục "Nhắc đăng bài đều đặn".
- Bộ đăng đa kênh: `scripts/tao_bo_dang_da_kenh.py`.

## Giới hạn đã thống nhất
- Chỉ đăng bằng cổng chính thức/Buffer. KHÔNG dùng bot trình duyệt giả người bấm; browser-act chỉ để ĐỌC, không đăng nhập/đăng/mua.
- Không gọi API AI trả phí trong script. Exa chỉ dùng khi chủ shop hỏi trong chat.

## File nên mở khi cần
- `HE_THONG_VAN_HANH_1_NGUOI.md`: đọc đầu tiên khi không biết bắt đầu từ đâu · `SOP.md`: quy trình.
- `VIEC_CAN_LAM.md`: việc đang treo, tick khi xong, thêm việc mới vào đúng nhóm.
- `HUONG_DAN_KHAI_THAC.md`: cách dùng công cụ, cập nhật khi thêm công cụ mới.
- `content/HO_SO_GOOGLE.md`: Google Maps/Merchant · `content/dang_da_kenh/HO_SO_KENH.md`: tên/tiểu sử kênh.
