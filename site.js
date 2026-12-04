(function () {
  var menu = document.getElementById('menu');
  var openBtn = document.getElementById('menu-open');
  function setOpen(open) {
    menu.hidden = !open;
    openBtn.setAttribute('aria-expanded', String(open));
    document.body.style.overflow = open ? 'hidden' : '';
  }
  openBtn.addEventListener('click', function () { setOpen(true); });
  document.getElementById('menu-close').addEventListener('click', function () { setOpen(false); });
  menu.addEventListener('click', function (e) { if (e.target.closest('a')) setOpen(false); });
})();

(function () {
  document.querySelectorAll('.flip').forEach(function (card) {
    var btn = card.querySelector('.flip-btn');
    var front = card.querySelector('.front');
    var back = card.querySelector('.back');
    card.addEventListener('click', function () {
      var on = card.classList.toggle('on');
      btn.setAttribute('aria-expanded', String(on));
      front.setAttribute('aria-hidden', String(on));
      back.setAttribute('aria-hidden', String(!on));
    });
  });
})();

(function () {
  var dialog = document.getElementById('android');
  var form = document.getElementById('android-form');
  var done = document.getElementById('android-done');
  var error = document.getElementById('android-error');
  var input = form.elements.email;
  var submit = form.querySelector('[type=submit]');
  var local = location.hostname === 'localhost' || location.hostname === '127.0.0.1';
  var endpoint = (local ? 'http://localhost:3000' : 'https://api.tripforever.app') + '/api/v1/android-waitlist';

  function showError(text) {
    error.textContent = text;
    error.hidden = !text;
  }
  function open() {
    form.hidden = false;
    done.hidden = true;
    showError('');
    dialog.showModal();
    input.focus();
  }

  document.querySelectorAll('[data-android]').forEach(function (el) {
    el.addEventListener('click', function (e) { e.preventDefault(); open(); });
  });
  dialog.querySelectorAll('[data-android-close]').forEach(function (el) {
    el.addEventListener('click', function () { dialog.close(); });
  });
  dialog.addEventListener('click', function (e) { if (e.target === dialog) dialog.close(); });

  // On an Android phone the Android button comes first.
  if (/Android/i.test(navigator.userAgent)) {
    document.querySelectorAll('.btns').forEach(function (row) {
      var btn = row.querySelector('.btn-android');
      if (btn) row.insertBefore(btn, row.firstChild);
    });
  }
  var ios = document.documentElement.classList.contains('ios');
  if (location.hash === '#android' && !ios) open();

  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var email = input.value.trim();
    if (!input.checkValidity() || !email) {
      showError('Enter a valid email address.');
      return;
    }
    showError('');
    submit.disabled = true;
    fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email })
    }).then(function (res) {
      if (res.ok) {
        document.getElementById('android-email').textContent = email;
        form.hidden = true;
        done.hidden = false;
        form.reset();
      } else if (res.status === 400) {
        showError('Enter a valid email address.');
      } else if (res.status === 429) {
        showError('Too many tries from this network. Try again later.');
      } else {
        showError("That didn't go through. Try again.");
      }
    }).catch(function () {
      showError("That didn't go through. Check your connection and try again.");
    }).then(function () {
      submit.disabled = false;
    });
  });
})();
