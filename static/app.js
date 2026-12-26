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
// Photos : jamais envoyées au serveur. Choisies localement (dossier ou fichiers), sinon URL ou static/PHOTOS/
const locales = new Map(), urls = new Map();
const sansExt = n => n.replace(/\.[^./]+$/, "").toLowerCase();
function ajouterLocales(fichiers) {
  for (const f of fichiers) {
    if (!/\.(jpe?g|png|webp|gif|heic|heif)$/i.test(f.name)) continue;
    locales.set(f.name.toLowerCase(), f);
    if (!locales.has(sansExt(f.name))) locales.set(sansExt(f.name), f);
  }
}
const trouverLocale = n => n && (locales.get(n.toLowerCase()) || locales.get(sansExt(n)));
async function reduire(fichier, max = 800) {
  const bmp = await createImageBitmap(fichier, {imageOrientation: "from-image"}).catch(() => createImageBitmap(fichier));
  const k = Math.min(1, max / Math.max(bmp.width, bmp.height));
  const c = el("canvas", {width: Math.round(bmp.width * k), height: Math.round(bmp.height * k)});
  c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height);
  return c.toDataURL("image/jpeg", 0.82);
}
function champFichier(ph) {  // vrai champ texte libre : clavier complet, sans correction automatique
  const i = el("input", {type: "text", placeholder: ph, maxLength: 200, spellcheck: false});
  Object.entries({inputmode: "text", autocapitalize: "off", autocomplete: "off", autocorrect: "off", enterkeyhint: "done"}).forEach(([k, v]) => i.setAttribute(k, v));
  return i;
}
function vignette(p) {
  if (!p || p === "default") return el("span");
  const local = trouverLocale(p);
  if (local) {
    if (!urls.has(local)) urls.set(local, URL.createObjectURL(local));
    return el("img", {className: "vignette", alt: p, src: urls.get(local)});
  }
  const ext = /\.(jpe?g|png|webp|gif)$/i.test(p) ? [""] : ["png", "jpg", "jpeg"];
  const chemin = () => { const e = ext.shift(); return `/static/PHOTOS/${encodeURIComponent(p)}${e ? "." + e : ""}`; };
  const img = el("img", {className: "vignette", alt: "photo " + p});
  img.onerror = () => ext.length ? img.src = chemin() : img.replaceWith("📷 " + p);
  img.src = /^(https?:|data:)/.test(p) ? p : chemin();
  return img;
}
function toast(texte, ok = true) {
  const t = el("div", {className: "toast" + (ok ? "" : " err"), textContent: texte, role: "status"});
  document.body.append(t); setTimeout(() => t.remove(), 3500);
}
window.addEventListener("unhandledrejection", e => toast(e.reason.message, false));
