// Handel am Kontor eines Vertragspartners (Paket M2): links, was er verkauft, rechts, was er braucht – zu seinen Preisen, mit
// dem Schiff davor. Einstieg: Tipp auf sein Kontor oder „Handeln“ im Schiffsfenster. Regeln: src/diplomatie.ts.
import './partner.css';
import { GOOD, type GoodId } from '../data';
import { partnerAm, partnerHandel, partnerKontor, preisliste, type Posten } from '../diplomatie';
import { HUMAN } from '../game';
import type { Building, Ship } from '../game';
import { sound } from '../audio';
import type { UI } from '../ui';
import { fmt } from './util';

const MENGE = 10;

export class PartnerFenster {
  constructor(private ui: UI) {}

  open(s: Ship, k: Building) {
    const ui = this.ui, g = ui.g, p = partnerKontor(g, k);
    if (!p || partnerAm(g, s) !== k) { ui.toast('Das Schiff liegt nicht mehr am Kontor', 'info'); ui.closeModal(); return; }
    const l = preisliste(g, k), me = g.players[HUMAN];
    const frei = s.slots.filter((x) => !x.g).length;
    const zeile = (x: Posten, kauf: boolean) => {
      const an = Math.floor(g.shipCargo(s, x.g)), aus = !kauf && an < 1, max = kauf || aus ? x.t : Math.min(x.t, an);
      const kn = (n: number, text: string) => `<button class="btn" data-ph="${x.g}" data-n="${kauf ? n : -n}" aria-label="${text} ${GOOD[x.g].name} ${kauf ? 'kaufen' : 'verkaufen'}"${aus ? ' aria-disabled="true"' : ''}>${text}</button>`;
      return `<div class="pzeile"><span><b>${GOOD[x.g].icon} ${GOOD[x.g].name}</b><small>${x.preis} Taler je t · ${kauf ? `${x.t} t da` : `braucht ${x.t} t`} · an Bord ${an}</small></span>${kn(Math.min(MENGE, Math.max(1, max)), `${Math.min(MENGE, Math.max(1, max))} t`)}${kn(1000, 'Max')}</div>`;
    };
    const spalte = (titel: string, li: Posten[], kauf: boolean, leer: string) => `<div class="pkarte"><b>${titel}</b>${li.length ? li.map((x) => zeile(x, kauf)).join('') : `<small>${leer}</small>`}</div>`;
    // was man dabeihat, zuerst
    l.kauf.sort((a, b) => Number(g.shipCargo(s, b.g) > 0) - Number(g.shipCargo(s, a.g) > 0));
    const body = `<p class="sub">${s.name}: ${frei} von ${s.slots.length} Laderäumen frei · du hast ${fmt(me.money)} Taler</p><div class="pkarten zwei">`
      + spalte('⬆️ Du kaufst', l.verkauf, true, 'Gerade ist nichts übrig. Schau später wieder vorbei.') + spalte('⬇️ Du verkaufst', l.kauf, false, 'Gerade wird nichts gebraucht. Schau später wieder vorbei.') + '</div>';
    const box = ui.dialog({ title: `⚓ Kontor von ${p.name}`, cls: 'partner', body });
    box.querySelectorAll<HTMLElement>('[data-ph]').forEach((bt) => bt.addEventListener('click', () => {
      const gd = bt.dataset.ph as GoodId, r = partnerHandel(g, s, k, gd, Number(bt.dataset.n));
      if (r.tons) {
        sound.play(r.taler > 0 ? 'muenzen' : 'kisten');
        ui.toast(`${r.taler > 0 ? 'Verkauft' : 'Gekauft'}: ${r.tons} t ${GOOD[gd].icon} ${GOOD[gd].name} (${r.taler > 0 ? '+' : '−'}${fmt(Math.abs(r.taler))} Taler)`, 'good');
      } else ui.toast(r.grund ?? 'Das geht gerade nicht', 'bad');
      const y = box.querySelector('.dbody')?.scrollTop ?? 0;
      this.open(s, k); ui.renderInfo();
      const nb = document.querySelector('#modal .dbody');
      if (nb) nb.scrollTop = y;
    }));
  }
}
