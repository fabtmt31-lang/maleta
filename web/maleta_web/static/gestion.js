// Administration du site (mode web) : jeton CSRF ajoute a chaque formulaire
// et a chaque requete fetch() de l'admin (voir maleta_web/setup.py, _check_csrf).
(function () {
  "use strict";
  const meta = document.querySelector('meta[name="csrf-token"]');
  if (!meta) return;
  const token = meta.content;

  function addField(form) {
    if ((form.method || "").toLowerCase() !== "post" || form.querySelector('input[name="csrf_token"]')) return;
    const input = document.createElement("input");
    input.type = "hidden";
    input.name = "csrf_token";
    input.value = token;
    form.appendChild(input);
  }
  document.querySelectorAll("form").forEach(addField);
  // Formulaires ajoutes plus tard, ou envoyes par un autre bouton (attribut form=).
  document.addEventListener("submit", (e) => { if (e.target instanceof HTMLFormElement) addField(e.target); }, true);

  const nativeFetch = window.fetch;
  window.fetch = function (resource, init) {
    init = init || {};
    const method = (init.method || "GET").toUpperCase();
    if (method !== "GET" && method !== "HEAD") {
      const headers = new Headers(init.headers || {});
      headers.set("X-CSRF-Token", token);
      init.headers = headers;
    }
    return nativeFetch.call(this, resource, init);
  };
})();
