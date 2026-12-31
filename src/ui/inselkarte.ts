// Inselkarte (Regel 17): kleine Karte unten mit Name, Größe, Klima, Besitzer, Pflanzen mit Fruchtbarkeits-Balken
// und den Vorkommen im Berg. Sie erscheint einmal, wenn ein eigenes Schiff zum ersten Mal nah an eine Insel fährt,
// und jedes Mal, wenn man eine entdeckte Insel antippt. Sie verschwindet nach einer Weile oder per Tipp und lässt den
// Rest der Karte frei – das Steuern des Schiffs geht ungestört weiter. Beim Bauen macht sie sich klein.
// Dazu gehört das Inselschild: Solange eine entdeckte Insel im Blick ist (auch die eigene), steht oben links ihr Name
// mit den Zeichen dessen, was es dort gibt („Hier: Stein, Erz, Trauben …“). Ein Tipp öffnet die Inselkarte. Beim
// Bauen steht das Schild unten links, damit es den Bauhinweis oben nicht verdeckt.
// Derselbe Inhalt (inselHtml) steht auch im Infofenster und auf der großen Weltkarte.
import './inselkarte.css';
import type { Game } from '../game';
import { inselInfo, markErkundet, neuErkundet, type InselInfo } from '../erkunden';
import { VOLK, bekanntesDorf, warenText } from '../natives'; // (S4)
import { bekanntesNest } from '../piraten'; // (M2)
import { sound } from '../audio';
import { el } from './util';
import type { UI } from '../ui';

/** so lange (echte Millisekunden, ohne Fenster davor) steht die Karte beim Anfahren bzw. nach einem Tipp */
const ZEIT_ANFAHRT = 30000, ZEIT_TIPP = 45000;
/** nach dem Bauen wird sie einmal wieder groß, und nur noch so lange (danach reicht das Inselschild) */
const ZEIT_WIEDER = 10000;
/** wartet schon die nächste Insel (man ist weitergefahren), steht die Karte der vorigen nur so lange */
const ZEIT_WECHSEL = 9000;

/** Pflanze mit Balken: Name und Prozent, darunter der Balken (grün = 100 %, gelb = 50 %) */
function pflanzeHtml(p: InselInfo['pflanzen'][number]): string {
  const cls = p.prozent >= 100 ? 'voll' : 'halb';
  return `<span class="ikp ${cls}" title="${p.name}: ${p.prozent} %"><i>${p.icon}</i><span class="ikn">${p.name}</span><small>${p.prozent} %</small><em class="ikb"><u style="width:${p.prozent}%"></u></em></span>`;
}

/** Pflanzen, die wachsen (mit Balken), und eine kurze Zeile mit denen, die hier nicht wachsen */
function pflanzenHtml(i: InselInfo): string {
  const ja = i.pflanzen.filter((p) => p.prozent > 0), nein = i.pflanzen.filter((p) => p.prozent <= 0);
  return `<div class="ikpfl">${ja.map(pflanzeHtml).join('')}</div>`
    + (nein.length ? `<div class="iknein">Wächst hier nicht: ${nein.map((p) => `<span class="ni">${p.icon} </span>${p.name}`).join(' · ')}</div>` : '');
}

/** Vorkommen im Berg als kurze, klare Zeile */
function bergHtml(i: InselInfo): string {
  if (!i.berg) return '<span class="ikv nein">kein Berg – kein Stein, kein Erz, kein Gold</span>';
  const parts = ['<span class="ikv">🪨 Stein</span>'];
  if (i.erz) parts.push(`<span class="ikv ${i.erzStand === 'leer' ? 'nein' : ''}">⛏️ Erz <small>(${i.erz})</small></span>`);
  if (i.gold) parts.push('<span class="ikv gold">🥇 Gold</span>');
  if (!i.erz && !i.gold) parts.push('<span class="ikv nein">kein Erz, kein Gold</span>');
  return parts.join('');
}

/** (S4) Dorf der Ureinwohner auf der Insel (nur, wenn man es kennt) */
function dorfHtml(g: Game, id: number, kurz: boolean): string {
  const v = bekanntesDorf(g, id);
  if (!v) return '';
  // auf der Weltkarte ist die Spalte schmal: ein kurzer Satz, damit die Knöpfe darunter sichtbar bleiben
  if (kurz) return `<div class="ikdorf">🪶 <b>Ureinwohner</b> ${v.hostile ? 'handeln nicht mehr mit dir.' : `wünschen ${warenText(v.wants)}, geben ${warenText(v.gives)}.`}</div>`;
  const was = v.hostile ? `Die ${VOLK} handeln nicht mehr mit dir.` : `Sie wünschen ${warenText(v.wants)}, geben ${warenText(v.gives)}.`;
  return `<div class="ikdorf">🪶 <b>Hier leben Ureinwohner</b> (Dorf ${v.name}). ${was}</div>`;
}

/** (M2) Piratennest auf der Insel (nur, wenn man es kennt) */
function nestHtml(g: Game, id: number, kurz: boolean): string {
  if (!bekanntesNest(g, id)) return '';
  return `<div class="ikdorf">🏴‍☠️ <b>${kurz ? 'Piratennest' : 'Hier hausen Piraten.'}</b> ${kurz ? '– wer hier siedelt, kann sich nicht freikaufen.' : 'Vor dem Nest kannst du Schutz kaufen – solange du nicht selbst hier siedelst.'}</div>`;
}

/**
 * Inhalt der Inselkarte. mode: 'karte' = kleine Karte unten (Kopf mit ✕), 'info' = Infofenster (Überschrift),
 * 'welt' = Weltkarte (ohne Überschrift-Symbol, Knöpfe ergänzt der Aufrufer)
 */
export function inselHtml(g: Game, id: number, mode: 'karte' | 'info' | 'welt' = 'info'): string {
  const i = inselInfo(g, id);
  if (!i) return '';
  const kopf = `${i.groesse} · ${i.klima} · <span class="${i.eigen ? 'ikeig' : ''}">${i.besitzer}</span>`;
  const head = mode === 'karte'
    ? `<div class="ikk"><b class="ikname">🏝️ ${i.name}</b><span class="iksub">${kopf}</span><button class="btn sq ikx" aria-label="Inselkarte schließen">✕</button></div>`
    : `<h3>🏝️ ${i.name}</h3><p class="sub">${kopf}</p>`;
  return `${head}
    ${pflanzenHtml(i)}
    <div class="ikberg"><span class="ikl">⛰️ Im Berg:</span>${bergHtml(i)}</div>${dorfHtml(g, id, mode === 'welt')}${nestHtml(g, id, mode === 'welt')}
    ${mode === 'info' ? `<p class="sub">Land: ${i.land.toLocaleString('de-DE')} Felder. Holz, Getreide, Schafe und Schweine gehen überall.</p>` : ''}`;
}

/** Was es auf der Insel gibt, als kurze Reihe von Zeichen (Berg zuerst, dann die Pflanzen, die beste zuerst) */
export function inselZeile(i: InselInfo): { icon: string; name: string; halb?: boolean }[] {
  const r: { icon: string; name: string; halb?: boolean }[] = [];
  if (i.berg) r.push({ icon: '🪨', name: 'Stein' });
  if (i.erz && i.erzStand !== 'leer') r.push({ icon: '⛏️', name: 'Erz' });
  if (i.gold) r.push({ icon: '🥇', name: 'Gold' });
  for (const p of [...i.pflanzen].sort((a, b) => b.prozent - a.prozent)) if (p.id !== 'getreide' && p.prozent > 0) r.push({ icon: p.icon, name: p.name, halb: p.prozent < 100 });
  return r;
}

/** diese Zeichen als HTML; was nur mit halbem Ertrag wächst, ist kleiner und trägt „½“ */
export function zeichenHtml(z: ReturnType<typeof inselZeile>): string {
  return z.map((x) => `<i class="ikz${x.halb ? ' halb' : ''}" title="${x.name}${x.halb ? ' (50 %)' : ''}">${x.icon}${x.halb ? '<sub>½</sub>' : ''}</i>`).join('');
}

export class Inselkarte {
  private box: HTMLElement | null = null;
  private schild: HTMLElement | null = null;
  private schildKey = '';
  private timer = 0;
  /** so lange (ms) bleibt die Karte noch; gezählt wird nur, solange man sie wirklich sieht */
  private rest = 0;
  private uhr = 0;
  /** beim Bauen klein gemacht: diese Insel wird danach einmal wieder groß gezeigt (-1 = keine) */
  private spaeter = -1;
  /** steht sie gerade zum zweiten Mal da (nach dem Bauen)? Dann kommt sie beim nächsten Bauen nicht noch einmal */
  private wieder = false;
  /** beim Bauen vom Spieler selbst geöffnet: bleibt offen bis zum nächsten Tipp auf die Karte */
  private gewollt = false;
  /** Karte kam von selbst beim Anfahren (nicht nach einem Tipp) */
  private vonSelbst = false;
  /** gezeigte Insel (-1 = keine) */
  shown = -1;
  /** Warteschlange beim Anfahren (mehrere Inseln auf einmal: nacheinander) */
  private queue: number[] = [];

  constructor(private ui: UI) {}

  /** Element anlegen (einmal, im HUD hinter dem Infofenster: so weicht die Karte ihm per CSS aus) */
  mount(hud: HTMLElement) {
    const box = el('div', 'ikarte hidden', '');
    box.id = 'inselkarte';
    box.setAttribute('role', 'status');
    // Tipp auf die Karte schließt sie (auch das ✕); nichts davon geht an die Spielkarte darunter
    box.addEventListener('click', (e) => { e.stopPropagation(); this.hide(); });
    box.addEventListener('pointerdown', (e) => e.stopPropagation());
    hud.appendChild(box);
    this.box = box;
    const s = el('button', 'ischild hidden', '');
    s.id = 'inselschild';
    s.addEventListener('click', (e) => {
      e.stopPropagation();
      const id = Number(s.dataset.insel);
      if (!this.ui.g.islands[id]) return;
      sound.play('klick');
      this.gewollt = this.baut();
      this.show(id);
    });
    hud.appendChild(s);
    this.schild = s;
  }

  private baut() { return this.ui.mode.kind !== 'none'; }

  /** Karte wegklappen (das Schild bleibt); danach = nach dem Bauen wieder zeigen */
  klein(danach = false) {
    if (this.shown < 0) return;
    const id = this.shown;
    this.gewollt = false;
    this.hide();
    if (danach) this.spaeter = id;
  }

  /**
   * Die entdeckte Insel, um die es im Bild gerade geht: gewähltes Gebäude, sonst die unter der Bildmitte, sonst die
   * nächste entdeckte Insel, die noch ins Bild reicht. -1 = keine.
   */
  imBlick(): number {
    const ui = this.ui, g = ui.g, r = ui.view.rig;
    if (ui.selected && g.islands[ui.selected.island]) return ui.selected.island;
    let best = -1, bd = r.dist * 0.42;
    for (const i of g.islands) {
      const d = Math.hypot(Math.max(i.x0 - r.tx, 0, r.tx - i.x1 - 1), Math.max(i.y0 - r.tz, 0, r.tz - i.y1 - 1));
      if (d > bd || (d === bd && best >= 0) || !g.islandSeen(i.id)) continue;
      bd = d; best = i.id;
    }
    return best;
  }

  /** Inselschild auffrischen: Name und was es dort gibt */
  private updateSchild() {
    const s = this.schild, g = this.ui.g;
    if (!s) return;
    const id = this.shown >= 0 ? -1 : this.imBlick(), i = id >= 0 ? inselInfo(g, id) : null;
    const key = i ? `${id}|${i.name}|${i.erz ? 1 : 0}${i.erzStand}${i.gold}` : '';
    if (key === this.schildKey) return;
    this.schildKey = key;
    s.classList.toggle('hidden', !i);
    if (!i) return;
    const z = inselZeile(i);
    s.dataset.insel = String(id);
    s.setAttribute('aria-label', `${i.name}: Was gibt es hier? ${z.map((x) => x.name + (x.halb ? ' (50 %)' : '')).join(', ') || 'keine Vorkommen'}`);
    s.innerHTML = `<b>🏝️ ${i.name}</b><small>${z.length ? `Hier gibt es: ${zeichenHtml(z.slice(0, 7))}` : 'Was gibt es hier?'} <u>▸</u></small>`;
  }

  /**
   * Karte zeigen. anfahrt = beim ersten Anfahren (kurz, mit leisem Klang); sonst nach einem Tipp.
   * Ein Tipp zählt auch als erkundet (die Karte erscheint dann beim Anfahren nicht noch einmal).
   */
  show(id: number, anfahrt = false) {
    const g = this.ui.g, box = this.box;
    if (!box || !g.islands[id]) return;
    if (!anfahrt) markErkundet(g, id);
    this.inhalt(id);
    box.classList.remove('hidden', 'out');
    box.classList.toggle('neu', anfahrt);
    this.shown = id;
    this.vonSelbst = anfahrt;
    this.wieder = false;
    this.fit();
    requestAnimationFrame(() => this.fit());
    clearTimeout(this.timer);
    this.spaeter = -1;
    this.rest = anfahrt ? ZEIT_ANFAHRT : ZEIT_TIPP;
    this.uhr = performance.now();
    this.updateSchild();
    if (anfahrt) sound.play('nachricht');
  }

  hide() {
    clearTimeout(this.timer);
    const box = this.box;
    this.shown = -1;
    document.getElementById('hud')?.style.removeProperty('--ik-h');
    this.updateSchild();
    if (!box || box.classList.contains('hidden')) { this.next(); return; }
    box.classList.add('out');
    this.timer = window.setTimeout(() => { box.classList.add('hidden'); box.classList.remove('out'); this.next(); }, 250);
  }

  private nestStand = false;
  private inhalt(id: number) {
    this.nestStand = !!bekanntesNest(this.ui.g, id);
    this.box!.innerHTML = inselHtml(this.ui.g, id, 'karte');
  }

  /** nächste Insel aus der Warteschlange */
  private next() {
    if (this.baut()) return; // beim Bauen stört keine neue Karte – sie kommt danach
    // die Insel im Bild zuerst
    const da = this.queue.indexOf(this.imBlick());
    const id = da > 0 ? this.queue.splice(da, 1)[0] : this.queue.shift();
    if (id !== undefined) this.show(id, true);
  }

  /** neues Spiel: Karte weg, Warteschlange leer */
  reset() {
    this.queue = [];
    this.spaeter = -1;
    this.gewollt = false;
    clearTimeout(this.timer);
    this.shown = -1;
    document.getElementById('hud')?.style.removeProperty('--ik-h');
    this.box?.classList.add('hidden');
  }

  /**
   * Schmal (z. B. neben dem Schiffsfenster auf dem kleinen iPhone): kompakte Form mit kleinerem Kopf und zwei
   * Spalten; dazu Platz für die Meldungen darüber (sie rücken nach oben, solange die Karte steht)
   */
  private fit() {
    const box = this.box;
    if (!box || this.shown < 0 || box.classList.contains('hidden')) return;
    box.classList.toggle('eng', box.clientWidth < 330);
    document.getElementById('hud')?.style.setProperty('--ik-h', `${box.offsetHeight + 8}px`);
  }

  /** regelmäßig (HUD-Takt): eben erkundete Inseln abholen und ihre Karte zeigen */
  update() {
    this.fit();
    const now = performance.now(), dt = Math.min(1000, now - this.uhr), baut = this.baut();
    this.uhr = now;
    if (this.shown >= 0) {
      // Nest gefunden oder zerstört, während die Karte steht: Inhalt auffrischen
      if (this.box && this.nestStand !== !!bekanntesNest(this.ui.g, this.shown)) this.inhalt(this.shown);
      // beim Bauen klein machen (das Schild unten links bleibt), danach einmal wieder groß
      if (baut && !this.gewollt) this.klein(!this.wieder);
      else if (!document.hidden && !document.querySelector('#modal:not(.hidden), #worldMap:not(.hidden)')) {
        this.rest -= dt;
        if (this.rest <= 0 || (this.vonSelbst && this.queue.length && this.rest < ZEIT_ANFAHRT - ZEIT_WECHSEL)) this.hide();
      }
    } else if (!baut && this.spaeter >= 0) {
      this.show(this.spaeter);
      this.wieder = true;
      this.rest = ZEIT_WIEDER;
    }
    this.updateSchild();
    const ids = neuErkundet(this.ui.g);
    if (!ids.length) { if (this.shown < 0 && this.queue.length && !baut && this.box?.classList.contains('hidden')) this.next(); return; }
    for (const id of ids) if (id !== this.shown && !this.queue.includes(id)) this.queue.push(id);
    if (this.shown < 0) this.next();
  }
}
