/*    _
 | | | | mu
 | |_| | (c) 2026 all rights reserved
 | ._,_| https://github.com/brodyking/mu
 |_|
*/

/*
  Small DOM helpers.
  Note: not currently loaded by index.html.
*/
const collectIdsFromTracksTable = (selector = '.data-table tr td:first-child') => {
  return Array.from(document.querySelectorAll(selector))
    .map(cell => cell.textContent.trim());
};
