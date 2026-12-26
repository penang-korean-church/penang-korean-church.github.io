// 복사 버튼: <button data-copy-target="요소id"> 를 누르면 그 요소의 글자를 클립보드에 복사합니다.
(function () {
  function fallbackCopy(el) {
    var range = document.createRange();
    range.selectNodeContents(el);
    var sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    sel.removeAllRanges();
    return ok;
  }

  document.querySelectorAll('[data-copy-target]').forEach(function (btn) {
    var label = btn.textContent;
    var status = document.getElementById(btn.getAttribute('data-copy-status'));
    btn.hidden = false;
    btn.addEventListener('click', function () {
      var el = document.getElementById(btn.getAttribute('data-copy-target'));
      if (!el) return;
      var text = el.innerText.trim();
      var done = function (ok) {
        btn.textContent = ok ? '복사했습니다' : '길게 눌러 직접 복사해 주세요';
        if (status) status.textContent = btn.textContent;
        setTimeout(function () { btn.textContent = label; }, 2500);
      };
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(fallbackCopy(el)); });
      } else {
        done(fallbackCopy(el));
      }
    });
  });
})();
