// Fenster am Piratennest (Paket M2): Schutz kaufen, Nahrung bringen oder die Piraten gegen einen Gegner schicken. Öffnet sich
// mit einem Schiff vor dem Nest (Tipp auf das Nest oder „Verhandeln“ im Schiffsfenster). Regeln: src/piraten.ts.
import './partner.css';
import { protectionPrice } from '../combat';
import { gegner } from '../diplomatie';
import type { Building, Check, Ship } from '../game';
import {
  FUTTER, FUTTER_T, HEUER, SCHUTZ, anheuern, bekanntesNest, bezahltText, heuer, heuerPreis, kannFutter, kannHeuer, kannSchutz, minuten as min, nahrungBringen, nestBau, schutzKaufen,
  schutzRest, verhandeln,
} from '../piraten';
import { sound } from '../audio';
import type { UI } from '../ui';
import { fmt } from './util';


/** so lange nach dem Bezahlen zählt ein weiterer Tipp nicht (ms) */
const DOPPELTIPP = 700;

export class PiratenFenster {
  /** gewählter Gegner für den Auftrag */
  private ziel = -1;
  /** gerade bezahlt (echte Zeit): Ein Doppeltipp darf nicht zweimal kaufen */
  private eben = -1e9;
  constructor(private ui: UI) {}

  /** Gebäude des Piratennests? */
  isNest(b: Building): boolean { return nestBau(b.type); }

  open(s: Ship) {
    const ui = this.ui, g = ui.g, n = bekanntesNest(g);
    if (!n) return;
    const c = verhandeln(g, s), h = heuer(g), rest = schutzRest(g);
    let t = `<p class="sub">Dein Schiff „${s.name}“ liegt vor ihrem Nest.</p>`;
    if (h) t += `<p class="phinw gut">⚔️ Sie jagen für dich die Schiffe von ${g.players[h.ziel].name} – noch ${min(h.bis - g.time)}. ${rest > h.bis - g.time ? `Dich lassen sie noch ${min(rest)} in Ruhe.` : 'So lange lassen sie dich in Ruhe.'}</p>`;
    else if (rest) t += `<p class="phinw gut">🕊️ Sie lassen dich in Ruhe – noch ${min(rest)}.</p>`;
    if (!c.ok) t += `<p class="phinw">${c.reason}</p>`;
    else {
      const karte = (id: string, titel: string, text: string, knopf: string, k: Check) => `<div class="pkarte"><b>${titel}</b><small>${text}</small>${k.ok ? `<button class="btn wide ok" id="${id}">${knopf}</button>` : `<p class="phinw">${k.reason}</p>`}</div>`;
      const ziele = g.players.filter((p) => gegner(g, p.id) && ui.met(p.id));
      t += `<div class="pkarten${ziele.length ? '' : ' zwei'}">`;
      t += karte('pSchutz', '💰 Schutz kaufen', `Sie lassen dich ${SCHUTZ / 60} Minuten in Ruhe. Der Preis richtet sich nach deinem Geld.`, `${fmt(protectionPrice(g))} Taler zahlen`, kannSchutz(g, s));
      t += karte('pFutter', '🍖 Nahrung bringen', `Für ${FUTTER_T} t Nahrung aus dem Laderaum: ${FUTTER / 60} Minuten Ruhe.`, `${FUTTER_T} t Nahrung geben`, kannFutter(g, s));
      if (ziele.length) {
        if (!ziele.some((p) => p.id === this.ziel)) this.ziel = ziele[0].id;
        const wahl = ziele.length > 1 && kannHeuer(g, s, this.ziel).ok ? `<div class="pwahl" role="group" aria-label="Gegen wen?">${ziele.map((p) => `<button class="btn${p.id === this.ziel ? ' on' : ''}" data-pz="${p.id}" aria-pressed="${p.id === this.ziel}"><i class="dot" style="background:#${p.color.toString(16).padStart(6, '0')}"></i>${p.name}</button>`).join('')}</div>` : '';
        t += karte('pHeuer', '⚔️ Gegen einen Gegner schicken', `${HEUER / 60} Minuten jagen sie nur dessen Schiffe – er erfährt nicht, wer dahintersteckt.${wahl}`, `${fmt(heuerPreis(g))} Taler zahlen`, kannHeuer(g, s, this.ziel));
      }
      t += '</div>';
    }
    const box = ui.dialog({ title: '🏴‍☠️ Piratennest', cls: 'partner piraten', body: t });
    /** frage: Haben sie schon Ruhe versprochen, wird vor dem Verlängern gefragt */
    const auf = (sel: string, fn: () => Check, gut: () => string, frage?: [string, string, string]) => box.querySelector(sel)?.addEventListener('click', () => {
      if (performance.now() - this.eben < DOPPELTIPP) return;
      const los = () => {
        const r = fn();
        if (r.ok) { sound.play('muenzen'); this.eben = performance.now(); }
        ui.toast(r.ok ? gut() : r.reason ?? '', r.ok ? 'good' : 'bad');
        this.open(s); ui.renderInfo();
      };
      if (frage && schutzRest(g) > 0) ui.ask(frage[0], `${bezahltText(g)} ${frage[1]}`, frage[2], los, () => this.open(s));
      else los();
    });
    auf('#pSchutz', () => schutzKaufen(g, s), () => `🕊️ Die Piraten lassen dich ${min(schutzRest(g))} in Ruhe`,
      ['🕊️ Schutz verlängern?', `Für ${fmt(protectionPrice(g))} Taler kommen ${SCHUTZ / 60} Minuten dazu.`, `💰 ${fmt(protectionPrice(g))} Taler zahlen`]);
    auf('#pFutter', () => nahrungBringen(g, s), () => `🍖 Die Piraten sind satt – sie lassen dich ${min(schutzRest(g))} in Ruhe`,
      ['🍖 Noch mehr Nahrung geben?', `Für ${FUTTER_T} t Nahrung kommen ${FUTTER / 60} Minuten dazu.`, `🍖 ${FUTTER_T} t geben`]);
    auf('#pHeuer', () => anheuern(g, s, this.ziel), () => `⚔️ Die Piraten segeln gegen ${g.players[this.ziel]?.name ?? ''}`);
    box.querySelectorAll<HTMLElement>('[data-pz]').forEach((bt) => bt.addEventListener('click', () => { this.ziel = Number(bt.dataset.pz); sound.play('klick'); this.open(s); }));
  }
}
