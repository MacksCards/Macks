// Fenster am Piratennest (Paket M2): Schutz kaufen, Nahrung bringen oder die Piraten gegen einen Gegner schicken. Öffnet sich
// mit einem Schiff vor dem Nest (Tipp auf das Nest oder „Verhandeln“ im Schiffsfenster). Regeln: src/piraten.ts.
import './partner.css';
import { protectionPrice } from '../combat';
import { gegner } from '../diplomatie';
import type { Building, Check, Ship } from '../game';
import {
  FUTTER, FUTTER_T, HEUER, SCHUTZ, anheuern, bekanntesNest, heuer, heuerPreis, kannFutter, kannHeuer, kannSchutz, nahrungBringen, nestBau, schutzKaufen,
  schutzRest, verhandeln,
} from '../piraten';
import { sound } from '../audio';
import type { UI } from '../ui';
import { fmt } from './util';

const min = (s: number) => { const m = Math.max(1, Math.ceil(s / 60)); return m === 1 ? '1 Minute' : `${m} Minuten`; };

export class PiratenFenster {
  /** gewählter Gegner für den Auftrag */
  private ziel = -1;
  constructor(private ui: UI) {}

  /** Gebäude des Piratennests? */
  isNest(b: Building): boolean { return nestBau(b.type); }

  open(s: Ship) {
    const ui = this.ui, g = ui.g, n = bekanntesNest(g);
    if (!n) return;
    const c = verhandeln(g, s), h = heuer(g), rest = schutzRest(g);
    let t = `<p class="sub">Du verhandelst mit der ${s.name}.</p>`;
    if (h) t += `<p class="phinw gut">⚔️ Sie jagen für dich die Schiffe von ${g.players[h.ziel].name} – noch ${min(h.bis - g.time)}. So lange lassen sie dich in Ruhe.</p>`;
    else if (rest) t += `<p class="phinw gut">🕊️ Sie lassen dich in Ruhe – noch ${min(rest)}.</p>`;
    if (!c.ok) t += `<p class="phinw">${c.reason}</p>`;
    else {
      const karte = (id: string, titel: string, text: string, knopf: string, k: Check) => `<div class="pkarte"><b>${titel}</b><small>${text}</small>${k.ok ? `<button class="btn wide ok" id="${id}">${knopf}</button>` : `<p class="phinw">${k.reason}</p>`}</div>`;
      t += '<div class="pkarten">';
      t += karte('pSchutz', '💰 Schutz kaufen', `Sie lassen dich ${SCHUTZ / 60} Minuten in Ruhe. Der Preis richtet sich nach deinem Geld.`, `${fmt(protectionPrice(g))} Taler zahlen`, kannSchutz(g, s));
      t += karte('pFutter', '🍖 Nahrung bringen', `Für ${FUTTER_T} t Nahrung aus dem Laderaum: ${FUTTER / 60} Minuten Ruhe.`, `${FUTTER_T} t Nahrung geben`, kannFutter(g, s));
      const ziele = g.players.filter((p) => gegner(g, p.id) && ui.met(p.id));
      if (ziele.length) {
        if (!ziele.some((p) => p.id === this.ziel)) this.ziel = ziele[0].id;
        const wahl = ziele.length > 1 && kannHeuer(g, s, this.ziel).ok ? `<div class="pwahl" role="group" aria-label="Gegen wen?">${ziele.map((p) => `<button class="btn${p.id === this.ziel ? ' on' : ''}" data-pz="${p.id}" aria-pressed="${p.id === this.ziel}"><i class="dot" style="background:#${p.color.toString(16).padStart(6, '0')}"></i>${p.name}</button>`).join('')}</div>` : '';
        t += karte('pHeuer', '⚔️ Gegen einen Gegner schicken', `${HEUER / 60} Minuten jagen sie nur dessen Schiffe – er erfährt nicht, wer dahintersteckt.${wahl}`, `${fmt(heuerPreis(g))} Taler zahlen`, kannHeuer(g, s, this.ziel));
      }
      t += '</div>';
    }
    const box = ui.dialog({ title: '🏴‍☠️ Piratennest', cls: 'partner piraten', body: t });
    const auf = (sel: string, fn: () => Check, gut: string) => box.querySelector(sel)?.addEventListener('click', () => {
      const r = fn();
      if (r.ok) sound.play('muenzen');
      ui.toast(r.ok ? gut : r.reason ?? '', r.ok ? 'good' : 'bad');
      this.open(s); ui.renderInfo();
    });
    auf('#pSchutz', () => schutzKaufen(g, s), `🕊️ Die Piraten lassen dich ${SCHUTZ / 60} Minuten in Ruhe`);
    auf('#pFutter', () => nahrungBringen(g, s), `🍖 Die Piraten sind satt – ${FUTTER / 60} Minuten Ruhe`);
    auf('#pHeuer', () => anheuern(g, s, this.ziel), `⚔️ Die Piraten segeln gegen ${g.players[this.ziel]?.name ?? ''}`);
    box.querySelectorAll<HTMLElement>('[data-pz]').forEach((bt) => bt.addEventListener('click', () => { this.ziel = Number(bt.dataset.pz); sound.play('klick'); this.open(s); }));
  }
}
