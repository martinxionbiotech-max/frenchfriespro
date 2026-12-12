/* 移动菜单开关：镜像站缺少主题 JS，这里补一个最小实现。
   只控制已有菜单的展开/收起，不新增、不修改任何链接或内容。 */
(function () {
  'use strict';

  function navOf(el) {
    return el.closest('.main-navigation');
  }

  function setOpen(nav, open) {
    nav.classList.toggle('toggled', open);
    var btn = nav.querySelector('.menu-toggle');
    if (btn) btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  }

  document.addEventListener('click', function (event) {
    var toggle = event.target.closest('.menu-toggle');
    if (toggle) {
      var nav = navOf(toggle);
      if (nav) {
        event.preventDefault();
        setOpen(nav, !nav.classList.contains('toggled'));
      }
      return;
    }
    // 点击菜单外部时收起
    document.querySelectorAll('.main-navigation.toggled').forEach(function (nav) {
      if (!nav.contains(event.target)) setOpen(nav, false);
    });
  });

  document.addEventListener('keydown', function (event) {
    if (event.key !== 'Escape') return;
    document.querySelectorAll('.main-navigation.toggled').forEach(function (nav) {
      setOpen(nav, false);
    });
  });
})();
