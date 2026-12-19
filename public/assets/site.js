// Copy-address button on the contact block; falls back to selecting the text.
(function () {
  var btn = document.getElementById('copy'), addr = document.getElementById('addr');
  if (!btn || !addr) return;
  var copied = document.currentScript && document.currentScript.dataset.copied;
  btn.addEventListener('click', function () {
    var select = function () {
      var r = document.createRange(); r.selectNodeContents(addr);
      var s = getSelection(); s.removeAllRanges(); s.addRange(r);
    };
    try {
      navigator.clipboard.writeText(addr.textContent).then(function () { btn.textContent = copied; }, select);
    } catch (e) { select(); }
  });
})();
