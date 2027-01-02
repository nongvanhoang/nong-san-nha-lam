// Gửi phiếu từ web vào HubSpot; HubSpot báo về hello@thehungorganic.com. Dùng ở dat-truoc, viet-danh-gia, en/wholesale.
// thocPhieu({ loai, ten, sdt, mail, noidung }) -> Promise<true|false>
window.thocPhieu = function(p){
  "use strict";
  var HUB = "https://api-na2.hsforms.com/submissions/v3/integration/submit/248595664/f76b579c-c0da-4d43-b4b1-a5a185a8c5f9";
  var so = (p.sdt || "").replace(/\D/g, "");
  if (so.length < 9 || so.length > 13) so = ""; else so = so.charAt(0) === "0" ? "+84" + so.slice(1) : "+" + so;
  function gui(coSo){
    var fields = [["firstname", p.ten], ["email", p.mail], ["phone", coSo ? so : ""], ["message", "[" + p.loai + "]\n" + p.noidung]]
      .filter(function(f){ return f[1]; }).map(function(f){ return { objectTypeId: "0-1", name: f[0], value: f[1] }; });
    return fetch(HUB, { method: "POST", keepalive: true, headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ fields: fields, context: { pageUri: location.origin + location.pathname, pageName: p.loai } }) });
  }
  // Số lạ làm HubSpot từ chối phiếu (400): gửi lại không kèm ô số, số vẫn nằm trong nội dung.
  return gui(true).then(function(r){ return r.status === 400 && so ? gui(false) : r; })
    .then(function(r){ return r.ok; }).catch(function(){ return false; });
};
