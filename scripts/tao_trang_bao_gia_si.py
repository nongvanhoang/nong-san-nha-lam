"""Dựng docs/bao-gia-si.html từ khung của docs/dat-truoc.html (đầu trang, menu, chân trang) + thêm link vào menu.
Phiếu gửi vào HubSpot (HubSpot báo về email HTX). FormSubmit đã ngừng hoạt động từ 12/2026, không dùng lại. Chạy lại được nhiều lần."""
import re, glob, io, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "docs")
def rd(p): return io.open(p, encoding="utf-8", newline="").read()
def wr(p, s):
    with io.open(p + ".tmp", "w", encoding="utf-8", newline="") as f: f.write(s)
    os.replace(p + ".tmp", p)

# 1) link trong menu mọi trang tiếng Việt + khung của script dựng trang
OLD = '<li><a href="mua-si-san-day.html">Mua sỉ sắn dây</a></li>'
NEW = '<li><a href="bao-gia-si.html">Nhận báo giá sỉ</a></li>'
for p in glob.glob(os.path.join(D, "*.html")) + [os.path.join(ROOT, "scripts", "tao_trang_noi_dung.py")]:
    s = rd(p)
    if NEW not in s and OLD in s:
        wr(p, s.replace(OLD, OLD + "\n        " + NEW, 1)); print("menu:", os.path.basename(p))

    s = rd(p); F = '<li><a href="giao-hang-doi-tra.html">Giao hàng &amp; đổi trả</a></li>'; G = '<li><a href="bao-gia-si.html">Báo giá sỉ</a></li>'
    if F in s and G not in s: wr(p, s.replace(F, F + G, 1)); print("chan trang:", os.path.basename(p))

# 2) trang mới
s = rd(os.path.join(D, "dat-truoc.html")).replace("\r\n", "\n")
URL = "https://thehungorganic.com/bao-gia-si.html"
T = "Nhận báo giá sỉ Cam Đường Canh, sắn dây — Thế Hưng Organic"
DESC = "Cửa hàng, bếp ăn, công ty làm quà Tết: để lại số lượng cần, HTX Thế Hưng Organic báo giá sỉ Cam Đường Canh VietGAP và Tinh Bột Sắn Dây."
head, rest = s.split("<header class=\"phead\">", 1)
head = re.sub(r"<title>.*?</title>", f"<title>{T}</title>", head)
head = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m[1] + DESC, head)
head = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m[1] + T, head)
head = re.sub(r'(<meta property="og:description" content=")[^"]*', lambda m: m[1] + DESC, head)
head = head.replace("https://thehungorganic.com/dat-truoc.html", URL).replace('<a href="dat-truoc.html" aria-current="page">VI</a>', '<a href="bao-gia-si.html" aria-current="page">VI</a>')
foot = '<footer class="foot">' + rest.split('<footer class="foot">', 1)[1].split("<script>", 1)[0]

BODY = '''<header class="phead">
  <div class="wrap">
    <p class="crumbs"><a href="index.html">Trang chủ</a> / Nhận báo giá sỉ</p>
    <h1>Nhận báo giá sỉ</h1>
    <p class="lead">Dành cho cửa hàng trái cây, thực phẩm sạch, bếp ăn, quán chè và công ty làm quà Tết. Điền số lượng cần, <b>hợp tác xã báo giá theo số lượng và nơi giao</b>.</p>
  </div>
</header>

<main id="main" tabindex="-1">
  <section class="order">
    <form class="wrap" id="siForm" novalidate>
      <div class="panel">
        <h2>Bạn cần gì?</h2>
        <div class="fields">
          <div class="field"><label for="sHang">Mặt hàng</label>
            <select id="sHang" name="hang"><option>Cam Đường Canh</option><option>Tinh Bột Sắn Dây</option><option>Quà Tết công ty</option><option>Nhiều mặt hàng</option></select></div>
          <div class="field"><label for="sKg">Số lượng mỗi lần <small>(kg hoặc số hộp)</small></label><input id="sKg" name="kg" placeholder="VD: 200kg mỗi tuần" required></div>
          <div class="field"><label for="sTen">Tên của bạn</label><input id="sTen" name="ten" autocomplete="name" required></div>
          <div class="field"><label for="sCty">Cửa hàng / công ty <small>(không bắt buộc)</small></label><input id="sCty" name="cty" autocomplete="organization"></div>
          <div class="field"><label for="sSdt">Số điện thoại / Zalo</label><input id="sSdt" name="sdt" type="tel" inputmode="tel" autocomplete="tel" required></div>
          <div class="field"><label for="sMail">Email <small>(không bắt buộc)</small></label><input id="sMail" name="mail" type="email" inputmode="email" autocomplete="email"></div>
          <div class="field full"><label for="sNoi">Nơi giao</label><input id="sNoi" name="noi" autocomplete="address-level1" placeholder="VD: Cầu Giấy, Hà Nội"></div>
          <div class="field full"><label for="sNote">Ghi chú <small>(không bắt buộc)</small></label><textarea id="sNote" name="note" placeholder="VD: cỡ quả, ngày cần hàng, cần hoá đơn..."></textarea></div>
          <div class="field full"><label style="display:grid;grid-template-columns:24px 1fr;gap:10px;font-weight:400;align-items:start"><input type="checkbox" id="sOk" name="ok" style="width:22px;min-height:22px;height:22px;padding:0;margin:1px 0 0;accent-color:var(--green)"><span>Tôi đồng ý nhận email về mùa vụ và giá sỉ của HTX Thế Hưng Organic, nhiều nhất 2 thư mỗi tháng, huỷ lúc nào cũng được. <small>(không bắt buộc)</small></span></label></div>
          <input type="text" name="_honey" tabindex="-1" autocomplete="off" style="display:none" aria-hidden="true">
        </div>
        <div class="send"><button type="submit" class="btn" id="sGui">Gửi yêu cầu báo giá</button></div>
        <p class="err" id="sErr" role="alert"></p>
        <div class="done" id="sDone" tabindex="-1" role="status">
          <b>Đã nhận yêu cầu của bạn</b>
          <span>Nhà mình sẽ gọi hoặc nhắn Zalo để báo giá. Cần gấp, nhắn ngay Zalo <a class="tlink" href="https://zalo.me/0979502000">0979 502 000</a>.</span>
        </div>
        <p style="margin-top:18px;font-size:14px;color:var(--muted)">Thông tin chỉ dùng để báo giá và chăm sóc đơn hàng, được lưu trong phần mềm quản lý khách hàng HubSpot (máy chủ tại Hoa Kỳ). Muốn xoá, nhắn hello@thehungorganic.com.</p>
      </div>

      <aside class="panel osum" aria-labelledby="t-vs" style="margin-top:0">
        <h2 id="t-vs">Bạn nhận được gì</h2>
        <ul class="trust">
          <li><svg width="16" height="16"><use href="#ck"/></svg>Cam Đường Canh VietGAP số 112/CN-TĐC-TT-20-0012, hiệu lực đến 22/12/2028</li>
          <li><svg width="16" height="16"><use href="#ck"/></svg>Cam chín trên cây, hái theo đơn, chỉ giao trong nước</li>
          <li><svg width="16" height="16"><use href="#ck"/></svg>Sắn dây lọc thủ công, sấy lò, có hàng quanh năm</li>
          <li><svg width="16" height="16"><use href="#ck"/></svg>Hợp tác xã xuất được hoá đơn</li>
        </ul>
        <div class="send"><a class="btn ghost" href="https://zalo.me/0979502000">Nhắn Zalo 0979 502 000</a></div>
      </aside>
    </form>
  </section>
</main>

'''
JS = '''<script>
(function(){
  "use strict";
  var HUB = "https://api-na2.hsforms.com/submissions/v3/integration/submit/248595664/f76b579c-c0da-4d43-b4b1-a5a185a8c5f9";
  var nav = document.getElementById("nav");
  addEventListener("scroll", function(){ nav.classList.toggle("scrolled", scrollY > 8); }, { passive: true });
  var form = document.getElementById("siForm"), err = document.getElementById("sErr"), btn = document.getElementById("sGui");
  // Link chọn sẵn mặt hàng: bao-gia-si.html?hang=san-day | qua-tet ; nguồn: ?tu=zalo
  var q = new URLSearchParams(location.search), sel = { "san-day": 1, "qua-tet": 2 }[q.get("hang")];
  if (sel) form.hang.selectedIndex = sel;
  var tu = (q.get("tu") || "web").replace(/[^a-z0-9-]/gi, "").slice(0, 20);

  function bad(el, t){ err.textContent = t; el.setAttribute("aria-invalid", "true"); el.focus(); }
  form.addEventListener("input", function(e){ e.target.removeAttribute("aria-invalid"); });
  function post(url, body){
    return fetch(url, { method: "POST", headers: { "Content-Type": "application/json", "Accept": "application/json" }, body: JSON.stringify(body) })
      .then(function(r){ return r.ok; })
      .catch(function(){ return false; });
  }
  form.addEventListener("submit", function(e){
    e.preventDefault();
    if (form._honey.value || btn.disabled) return;
    err.textContent = "";
    var v = {}; ["kg","ten","cty","sdt","mail","noi","note"].forEach(function(k){ v[k] = form[k].value.trim(); });
    var so = v.sdt.replace(/\\D/g, "");
    if (!v.kg) return bad(form.kg, "Bạn cần khoảng bao nhiêu mỗi lần?");
    if (!v.ten) return bad(form.ten, "Cho nhà mình xin tên để xưng hô nhé.");
    if (so.length < 9 || so.length > 13) return bad(form.sdt, "Số điện thoại chưa đúng.");
    if (v.mail && !/^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$/.test(v.mail)) return bad(form.mail, "Email chưa đúng.");
    if (form.ok.checked && !v.mail) return bad(form.mail, "Để nhận tin qua email, bạn điền thêm email nhé.");
    var msg = ["Mặt hàng: " + form.hang.value, "Số lượng: " + v.kg, "Nơi giao: " + (v.noi || "-"), "Cửa hàng/công ty: " + (v.cty || "-"),
      "Đồng ý nhận tin email: " + (form.ok.checked ? "CÓ" : "KHÔNG"), "Nguồn: " + tu, "Ghi chú: " + (v.note || "-")].join("\\n");
    var intl = so.charAt(0) === "0" ? "+84" + so.slice(1) : "+" + so;
    var fields = [["firstname", v.ten], ["lastname", v.cty ? "(" + v.cty + ")" : ""], ["email", v.mail], ["phone", intl], ["message", msg]]
      .filter(function(f){ return f[1]; }).map(function(f){ return { objectTypeId: "0-1", name: f[0], value: f[1] }; });
    btn.disabled = true; btn.textContent = "Đang gửi...";
    post(HUB, { fields: fields, context: { pageUri: location.origin + location.pathname, pageName: "Báo giá sỉ" } }).then(function(ok){
      btn.textContent = "Gửi yêu cầu báo giá";
      if (ok){
        if (window.thocTrack) thocTrack("bao-gia-si/" + tu);
        var d = document.getElementById("sDone"); d.classList.add("show"); d.focus();
      } else {
        btn.disabled = false;
        err.textContent = "Chưa gửi được. Bạn nhắn Zalo 0979 502 000 giúp nhà mình nhé.";
      }
    });
  });
})();
</script>
</body>
</html>
'''
wr(os.path.join(D, "bao-gia-si.html"), head + BODY + foot + JS)

# 3) trang mua sỉ sắn dây: thêm dẫn sang phiếu (sửa cả script dựng trang) + sitemap
a = '<li>Nhà mình báo giá theo số lượng và phí ship.</li>'
A = '<li>Nhà mình báo giá theo số lượng và phí ship. Không tiện nhắn thì <a href="bao-gia-si.html?hang=san-day">điền phiếu báo giá sỉ</a>.</li>'
for p in [os.path.join(D, "mua-si-san-day.html"), os.path.join(ROOT, "scripts", "tao_trang_noi_dung.py")]:
    s = rd(p); print("dan:", os.path.basename(p), a in s or A in s)
    if a in s: wr(p, s.replace(a, A, 1))
p = os.path.join(D, "sitemap.xml"); s = rd(p)
if URL not in s:
    wr(p, s.replace("</urlset>", f"  <url>\n    <loc>{URL}</loc>\n    <lastmod>2026-12-31</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>0.7</priority>\n  </url>\n</urlset>"))
print("xong")
