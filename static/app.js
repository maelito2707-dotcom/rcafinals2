const $ = s => document.querySelector(s);
function el(tag, props = {}, ...enfants) { const e = Object.assign(document.createElement(tag), props); e.append(...enfants); return e; }
const norm = s => (s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const correspond = (n, q) => norm(q).split(/\s+/).every(m => norm(`${n.nom} ${n.prenom} ${n.club}`).includes(m));
const choix = () => { try { return JSON.parse(localStorage.getItem("finales")) || []; } catch { return []; } };
async function api(url, corps) {
  const r = await fetch(url, corps === undefined ? {} : {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(corps)});
  const d = await r.json().catch(() => ({erreur: `Erreur serveur (${r.status})`}));
  if (!r.ok) throw Object.assign(new Error(d.erreur), d);
  return d;
}
// Photo : URL directe, ou fichier static/PHOTOS/<numéro>.png|jpg|jpeg
function vignette(p) {
  if (!p || p === "default") return el("span", {textContent: ""});
  const img = el("img", {className: "vignette", alt: "photo " + p}), ext = ["png", "jpg", "jpeg"];
  img.onerror = () => ext.length ? img.src = `/static/PHOTOS/${encodeURIComponent(p)}.${ext.shift()}` : img.replaceWith("📷 " + p);
  img.src = /^https?:/.test(p) ? p : `/static/PHOTOS/${encodeURIComponent(p)}.${ext.shift()}`;
  return img;
}
function toast(texte, ok = true) {
  const t = el("div", {className: "toast" + (ok ? "" : " err"), textContent: texte, role: "status"});
  document.body.append(t); setTimeout(() => t.remove(), 3500);
}
window.addEventListener("unhandledrejection", e => toast(e.reason.message, false));
