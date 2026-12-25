// Inselkarte (Regel 17): kleine Karte unten mit Name, Größe, Klima, Besitzer, Pflanzen mit Fruchtbarkeits-Balken
// und den Vorkommen im Berg. Sie erscheint einmal, wenn ein eigenes Schiff zum ersten Mal nah an eine Insel fährt,
// und jedes Mal, wenn man eine entdeckte Insel antippt. Sie verschwindet von selbst oder per Tipp und lässt den
// Rest der Karte frei – das Steuern des Schiffs geht ungestört weiter.
// Derselbe Inhalt (inselHtml) steht auch im Infofenster und auf der großen Weltkarte.
import './inselkarte.css';
import type { Game } from '../game';
import { inselInfo, markErkundet, neuErkundet, type InselInfo } from '../erkunden';
import { VOLK, bekanntesDorf, warenText } from '../natives'; // (S4)
import { bekanntesNest } from '../piraten'; // (M2)
import { sound } from '../audio';
import { el } from './util';
import type { UI } from '../ui';

/** so lange (echte Millisekunden) steht die Karte beim Anfahren bzw. nach einem Tipp */
const ZEIT_ANFAHRT = 9000, ZEIT_TIPP = 12000;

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

export class Inselkarte {
  private box: HTMLElement | null = null;
  private timer = 0;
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
  }

  /**
   * Karte zeigen. anfahrt = beim ersten Anfahren (kurz, mit leisem Klang); sonst nach einem Tipp.
   * Ein Tipp zählt auch als erkundet (die Karte erscheint dann beim Anfahren nicht noch einmal).
   */
  show(id: number, anfahrt = false) {
    const g = this.ui.g, box = this.box;
    if (!box || !g.islands[id]) return;
    if (!anfahrt) markErkundet(g, id);
    box.innerHTML = inselHtml(g, id, 'karte');
    box.classList.remove('hidden', 'out');
    box.classList.toggle('neu', anfahrt);
    this.shown = id;
    this.fit();
    requestAnimationFrame(() => this.fit());
    clearTimeout(this.timer);
    this.timer = window.setTimeout(() => this.hide(), anfahrt ? ZEIT_ANFAHRT : ZEIT_TIPP);
    if (anfahrt) sound.play('nachricht');
  }

  hide() {
    clearTimeout(this.timer);
    const box = this.box;
    this.shown = -1;
    document.getElementById('hud')?.style.removeProperty('--ik-h');
    if (!box || box.classList.contains('hidden')) { this.next(); return; }
    box.classList.add('out');
    this.timer = window.setTimeout(() => { box.classList.add('hidden'); box.classList.remove('out'); this.next(); }, 250);
  }

  /** nächste Insel aus der Warteschlange */
  private next() {
    const id = this.queue.shift();
    if (id !== undefined) this.show(id, true);
  }

  /** neues Spiel: Karte weg, Warteschlange leer */
  reset() {
    this.queue = [];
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
    const ids = neuErkundet(this.ui.g);
    if (!ids.length) return;
    for (const id of ids) if (id !== this.shown && !this.queue.includes(id)) this.queue.push(id);
    if (this.shown < 0) this.next();
  }
}
