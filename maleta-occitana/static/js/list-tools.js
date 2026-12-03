// v1.6 : recherche, filtres et selection multiple des listes de l'admin
// (templates/admin/_list_tools.html). Tout se passe dans la page : filtrage
// instantane, accents et majuscules ignores, mot trouve surligne, etat garde
// le temps de la session (retour sur la page apres une modification).
(function () {
  const normalize = (text) => (text || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const escapeHtml = (text) => text.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  function highlight(cell, query) {
    if (cell.dataset.lfOriginal === undefined) cell.dataset.lfOriginal = cell.textContent;
    const original = cell.dataset.lfOriginal;
    if (!query) { cell.innerHTML = escapeHtml(original); return; }
    // Recherche sans accents, surlignage sur le texte d'origine (meme longueur
    // apres normalisation NFD lettre par lettre).
    const plain = Array.from(original).map((ch) => normalize(ch));
    let flat = "", map = [];
    plain.forEach((part, i) => { for (const c of part) { flat += c; map.push(i); } });
    const at = flat.indexOf(query);
    if (at < 0) { cell.innerHTML = escapeHtml(original); return; }
    const chars = Array.from(original);
    const start = map[at], end = map[at + query.length - 1] + 1;
    cell.innerHTML = escapeHtml(chars.slice(0, start).join("")) + "<mark>" +
      escapeHtml(chars.slice(start, end).join("")) + "</mark>" + escapeHtml(chars.slice(end).join(""));
  }

  document.querySelectorAll(".lf-bar[data-list]").forEach((bar) => {
    const key = bar.dataset.list;
    const noun = bar.dataset.noun || "élément(s)";
    const table = document.querySelector(`[data-lf-table="${key}"]`);
    if (!table) return;
    const rows = Array.from(table.querySelectorAll("[data-lf-row]"));
    const search = bar.querySelector("[data-lf-search]");
    const select = bar.querySelector("[data-lf-select]");
    const count = bar.querySelector("[data-lf-count]");
    const actions = document.querySelector(`[data-lf-actions="${key}"]`);
    const checkAll = table.querySelector(".lf-check-all");
    const storeKey = "lf:" + key;
    rows.forEach((row) => {
      row._flags = (row.dataset.flags || "").split(/\s+/).filter(Boolean);
      row._text = normalize(row.dataset.search);
    });

    function state() {
      const chips = Array.from(bar.querySelectorAll(".lf-chip.on")).map((c) => c.dataset.token).filter(Boolean);
      return { q: search.value, chips, select: select ? select.value : "" };
    }
    function save() {
      try { sessionStorage.setItem(storeKey, JSON.stringify(state())); } catch (e) { /* stockage indisponible */ }
    }
    function restore() {
      let saved = null;
      try { saved = JSON.parse(sessionStorage.getItem(storeKey) || "null"); } catch (e) { saved = null; }
      if (!saved) return;
      search.value = saved.q || "";
      if (select && saved.select) select.value = saved.select;
      bar.querySelectorAll(".lf-group").forEach((group) => {
        const chips = Array.from(group.querySelectorAll(".lf-chip"));
        const wanted = chips.filter((c) => c.dataset.token && (saved.chips || []).includes(c.dataset.token));
        if (group.dataset.exclusive === "1") {
          const on = wanted[0] || chips[0];
          chips.forEach((c) => setChip(c, c === on));
        } else {
          chips.forEach((c) => setChip(c, wanted.includes(c)));
        }
      });
    }
    function setChip(chip, on) {
      chip.classList.toggle("on", on);
      chip.setAttribute("aria-pressed", on ? "true" : "false");
    }

    function apply() {
      const s = state();
      const query = normalize(s.q.trim());
      let shown = 0;
      rows.forEach((row) => {
        const visible = (!query || row._text.includes(query)) &&
          s.chips.every((token) => row._flags.includes(token)) &&
          (!s.select || row._flags.includes("sel:" + s.select));
        row.hidden = !visible;
        if (visible) shown++;
        row.querySelectorAll("[data-hl]").forEach((cell) => highlight(cell, visible ? query : ""));
      });
      const filtered = query || s.chips.length || s.select;
      count.textContent = filtered ? `${shown} ${noun} sur ${rows.length}` : `${rows.length} ${noun}`;
      bar.classList.toggle("is-filtered", !!filtered);
      updateSelection();
      save();
    }

    function selected() {
      return rows.filter((row) => row.querySelector(".lf-check").checked);
    }
    function updateSelection() {
      if (!actions) return;
      const chosen = selected();
      actions.classList.toggle("hidden", chosen.length === 0);
      actions.querySelector("[data-lf-selected]").textContent = `${chosen.length} sélectionné(s)`;
      rows.forEach((row) => row.classList.toggle("lf-selected", row.querySelector(".lf-check").checked));
      if (checkAll) {
        const visible = rows.filter((row) => !row.hidden);
        const visibleChosen = visible.filter((row) => row.querySelector(".lf-check").checked);
        checkAll.checked = visible.length > 0 && visibleChosen.length === visible.length;
        checkAll.indeterminate = visibleChosen.length > 0 && visibleChosen.length < visible.length;
      }
    }

    search.addEventListener("input", apply);
    if (select) select.addEventListener("change", apply);
    bar.querySelectorAll(".lf-group").forEach((group) => {
      group.addEventListener("click", (event) => {
        const chip = event.target.closest(".lf-chip");
        if (!chip) return;
        if (group.dataset.exclusive === "1") group.querySelectorAll(".lf-chip").forEach((c) => setChip(c, c === chip));
        else setChip(chip, !chip.classList.contains("on"));
        apply();
      });
    });
    bar.querySelector("[data-lf-reset]").addEventListener("click", () => {
      search.value = "";
      if (select) select.value = "";
      bar.querySelectorAll(".lf-group").forEach((group) => {
        const chips = Array.from(group.querySelectorAll(".lf-chip"));
        chips.forEach((c, i) => setChip(c, group.dataset.exclusive === "1" && i === 0));
      });
      apply();
      search.focus();
    });
    table.addEventListener("change", (event) => {
      if (event.target.classList.contains("lf-check-all")) {
        rows.filter((row) => !row.hidden).forEach((row) => { row.querySelector(".lf-check").checked = event.target.checked; });
      }
      if (event.target.classList.contains("lf-check") || event.target.classList.contains("lf-check-all")) updateSelection();
    });

    if (actions) {
      const dialog = actions.querySelector("[data-lf-dialog]");
      // Les identifiants coches sont ajoutes au formulaire juste avant l'envoi.
      actions.addEventListener("submit", () => {
        actions.querySelectorAll("input[name=ids]").forEach((i) => i.remove());
        selected().forEach((row) => {
          const input = document.createElement("input");
          input.type = "hidden"; input.name = "ids"; input.value = row.dataset.id;
          actions.appendChild(input);
        });
        try { sessionStorage.setItem(storeKey + ":done", "1"); } catch (e) { /* rien */ }
      });
      // Entree dans un champ de la barre (ex. nouvelle categorie) : l'action
      // de ce champ, jamais le premier bouton du formulaire (« Activer »).
      actions.addEventListener("keydown", (event) => {
        if (event.key !== "Enter" || event.target.tagName !== "INPUT") return;
        event.preventDefault();
        const button = actions.querySelector("[data-lf-enter]");
        if (button) actions.requestSubmit(button);
      });
      actions.querySelector("[data-lf-clear]").addEventListener("click", () => {
        rows.forEach((row) => { row.querySelector(".lf-check").checked = false; });
        updateSelection();
      });
      actions.querySelector("[data-lf-delete]").addEventListener("click", () => {
        const chosen = selected();
        const names = chosen.map((row) => row.dataset.label);
        actions.querySelector("[data-lf-dialog-title]").textContent = `Supprimer ${chosen.length} ${noun} ?`;
        actions.querySelector("[data-lf-dialog-names]").textContent =
          names.slice(0, 12).join(", ") + (names.length > 12 ? ` … et ${names.length - 12} autre(s)` : "");
        actions.querySelector("[data-lf-confirm]").textContent = `Supprimer (${chosen.length})`;
        if (dialog.showModal) dialog.showModal(); else if (confirm(`Supprimer ${chosen.length} ${noun} ?`)) actions.requestSubmit(actions.querySelector("[data-lf-confirm]"));
      });
      actions.querySelector("[data-lf-cancel]").addEventListener("click", () => dialog.close());
    }

    restore();
    apply();
  });
})();
