/*    _
 | | | | mu
 | |_| | (c) 2026 all rights reserved
 | ._,_| https://github.com/brodyking/mu
 |_|
*/

/*
  Applies the OS light/dark preference to CoreUI before first paint.
  Also loaded by login.html, so it's listed in PUBLIC_PATHS in server.py.
*/
(() => {
  theme = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  document.documentElement.setAttribute('data-coreui-theme', theme)
  document.documentElement.setAttribute('data-bs-theme', theme)
})()
