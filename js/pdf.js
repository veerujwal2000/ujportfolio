/* Keeps the age in the PDF correct whenever it is regenerated with make-pdf.bat */
(function () {
  "use strict";

  var birth = new Date(2000, 8, 8); // 08 September 2000
  var today = new Date();
  var age = today.getFullYear() - birth.getFullYear();
  if (today.getMonth() < birth.getMonth() ||
      (today.getMonth() === birth.getMonth() && today.getDate() < birth.getDate())) {
    age -= 1;
  }

  document.querySelectorAll("[data-age]").forEach(function (el) {
    el.textContent = age;
  });
})();
