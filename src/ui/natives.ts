// Fenster an der Häuptlingshütte (Paket S4): was das Dorf wünscht, was es dafür gibt, Vorrat und Kurs. Getauscht wird
// mit einem Schiff vor der Hütte oder über das eigene Kontor auf der Insel; geht etwas nicht, steht der Grund dabei.
// Die Regeln stehen in src/natives.ts. Einstieg: Tipp auf die Häuptlingshütte (ui.ts) oder „Tauschen“ im Schiffsfenster.
import './natives.css';
import { GOOD, type GoodId } from '../data';
import type { Building, Ship } from '../game';
import { VOLK, bekommt, dorfVon, open as angebot, quellen, tauschen, vorrat, wunsch, type NativeVillage, type Quelle } from '../natives';
import { sound } from '../audio';
import type { UI } from '../ui';
import { Part } from './util';

/** − und + ändern die Menge um so viele Tonnen */
const SCHRITT = 5;
const zahl = (n: number) => n.toLocaleString('de-DE', { maximumFractionDigits: 1 });

export class NativesWindow implements Part {
  /** gewählte Menge je Ware (fehlt = so viel wie möglich) */
  private n: Partial<Record<GoodId, number>> = {};
  /** gewähltes Schiff oder Kontor (Nummer), wenn mehrere zum Tauschen da sind */
  private mit = -1;

  constructor(readonly ui: UI) {}

  get ready(): boolean { return true; }

  /** Häuptlingshütte? */
  isHut(b: Building): boolean { return b.type === 'haeuptling'; }

  /** Fenster öffnen; ship = mit diesem Schiff tauschen (aus dem Schiffsfenster) */
  open(b: Building, ship?: Ship) {
    this.n = {};
    this.mit = ship?.id ?? -1;
    this.render(b);
  }

  private quelle(v: NativeVillage): { alle: Quelle[]; q: Quelle | null } {
    const alle = quellen(this.ui.g, v);
    return { alle, q: alle.find((x) => this.nr(x) === this.mit) ?? alle[0] ?? null };
  }

  private nr(q: Quelle): number { return q.art === 'schiff' ? q.ship.id : q.kontor.id; }

  private render(b: Building) {
    const ui = this.ui, g = ui.g, a = angebot(g, b);
    if (!a) { ui.closeModal(); return; }
    const v = a.village;
    const box = ui.dialog({
      title: `🪶 Dorf ${v.name}`, cls: 'natives', body: this.html(b) });
    box.querySelectorAll<HTMLElement>('[data-nq]').forEach((bt) => bt.addEventListener('click', () => {
      this.mit = Number(bt.dataset.nq); this.n = {};
      sound.play('klick');
      this.render(b);
    }));
    const { q } = this.quelle(v);
    const max = (w: GoodId) => wunsch(g, v, q, w).max;
    const jetzt = (w: GoodId) => Math.min(max(w), this.n[w] ?? max(w));
    box.querySelectorAll<HTMLElement>('[data-nd]').forEach((bt) => bt.addEventListener('click', () => {
      const [w, d] = bt.dataset.nd!.split(':') as [GoodId, string];
      this.n[w] = d === 'max' ? undefined : Math.max(1, Math.min(max(w), jetzt(w) + Number(d)));
      sound.play('klick');
      this.render(b);
    }));
    box.querySelectorAll<HTMLElement>('[data-nt]').forEach((bt) => bt.addEventListener('click', () => {
      const w = bt.dataset.nt as GoodId;
      if (!q) return;
      const t = tauschen(g, v, q, w, jetzt(w));
      if (!t.ok) { ui.toast(t.reason ?? 'Das geht gerade nicht', 'bad'); this.render(b); return; }
      this.n = {};
      sound.play('kisten');
      const her = GOOD[v.gives[0]];
      ui.toast(`🤝 ${t.gegeben} t ${GOOD[w].icon} ${GOOD[w].name} gegen ${t.bekommen} t ${her.icon} ${her.name} getauscht`, 'good');
      this.render(b);
      ui.renderInfo();
    }));
  }

  /** Inhalt des Fensters */
  html(b: Building): string {
    const g = this.ui.g, a = angebot(g, b), v = dorfVon(g, b);
    if (!a || !v) return '';
    const isl = g.islands[v.island]?.name ?? '';
    if (v.hostile) {
      return `<p class="sub">Das Volk der ${VOLK} auf ${isl}.</p><p class="nagrund">Nach deinem Angriff handeln die ${VOLK} nie wieder mit dir.</p>`;
    }
    const her = GOOD[v.gives[0]], l = vorrat(g, v), { alle, q } = this.quelle(v);
    const name = (x: Quelle) => (x.art === 'schiff' ? `⛵ ${x.ship.name}` : `⚓ Kontor ${isl}`);
    let h = `<p class="sub">Der Häuptling der ${VOLK} auf ${isl} tauscht Ware gegen Ware – ohne Taler.</p>`;
    h += `<div class="nagibt"><span>Sie geben <b>${her.icon} ${her.name}</b></span><span>Vorrat <b>${l.t} t</b> <small>von ${l.max} t, +${zahl(l.jeMin)} t je Minute</small></span></div>`;
    if (alle.length > 1) {
      h += `<div class="naq" role="group" aria-label="Womit tauschen?">${alle.map((x) => `<button class="btn${x === q ? ' on' : ''}" data-nq="${this.nr(x)}" aria-pressed="${x === q}">${name(x)}</button>`).join('')}</div>`;
    } else if (q) h += `<p class="sub">Du tauschst mit: <b>${name(q)}</b></p>`;
    if (!a.ok) h += `<p class="nagrund">${a.reason}</p>`;
    h += '<div class="nakarten">';
    for (const w of v.wants) {
      const x = wunsch(g, v, q, w), d = GOOD[w], n = Math.min(x.max, this.n[w] ?? x.max);
      h += `<div class="nakarte"><div class="nakopf"><b>${d.icon} ${d.name}</b><small>sie wünschen noch ${x.bedarf} t${q ? ` · du hast ${x.hast} t` : ''}</small></div>`;
      if (x.max > 0) {
        h += `<div class="namenge"><button class="btn" data-nd="${w}:-${SCHRITT}" aria-label="${d.name}: weniger"${n <= 1 ? ' aria-disabled="true"' : ''}>−</button>`
          + `<b>${n} t ${d.icon} → ${bekommt(v, n)} t ${her.icon}</b>`
          + `<button class="btn" data-nd="${w}:${SCHRITT}" aria-label="${d.name}: mehr"${n >= x.max ? ' aria-disabled="true"' : ''}>+</button></div>`
          + `<button class="btn wide ok" data-nt="${w}">🤝 ${n === x.max ? 'Alles Mögliche tauschen' : 'Tauschen'}</button>`;
      } else if (a.ok) h += `<p class="nagrund">${x.grund ?? ''}</p>`;
      h += '</div>';
    }
    h += `</div><p class="sub">Kurs: für 1 t gibt es 1,5 t.${v.rest ? ' Eine halbe Tonne von letztem Mal ist dir gutgeschrieben.' : ''}</p>`;
    return h;
  }
}
