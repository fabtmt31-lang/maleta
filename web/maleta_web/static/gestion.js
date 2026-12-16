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

// Confirmation avant d'envoyer certains formulaires (attribut data-confirmer).
document.addEventListener("submit", (e) => {
  const form = e.target;
  if (form instanceof HTMLFormElement && form.dataset.confirmer && !window.confirm(form.dataset.confirmer)) {
    e.preventDefault();
    e.stopImmediatePropagation();
  }
});

// Mise a jour du site (templates/web/maj.html) : suivi en direct. Pendant
// l'installation le site redemarre : il ne repond plus quelques secondes,
// puis revient avec la nouvelle version.
(function () {
  "use strict";
  const box = document.getElementById("maj");
  if (!box || !box.dataset.suivre) return;
  const titre = document.getElementById("maj-titre");
  const message = document.getElementById("maj-message");
  const journal = document.getElementById("maj-journal");
  async function poll() {
    try {
      const res = await fetch(box.dataset.etatUrl, { cache: "no-store" });
      if (!res.ok || res.redirected) throw new Error("indisponible");
      const data = await res.json();
      if (data.message) message.textContent = data.message;
      if (data.journal) { journal.textContent = data.journal; journal.scrollTop = journal.scrollHeight; }
      if (data.etat === "installation") titre.textContent = "Installation en cours…";
      if (data.version !== box.dataset.version || (!data.en_attente && data.etat !== "installation")) {
        window.location.reload();
        return;
      }
    } catch (err) {
      titre.textContent = "Redémarrage du site…";
    }
    setTimeout(poll, 2000);
  }
  setTimeout(poll, 2000);
})();
