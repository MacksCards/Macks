// Diplomatie (Paket M2): links die Gegner, die man kennt (und die Piraten), rechts der gewählte – Charakter, Stimmung mit
// den wichtigsten Gründen, Krieg, Frieden oder Handelsvertrag. Knöpfe gibt es nur für das, was gerade etwas bewirkt.
// Die Regeln stehen in src/diplomatie.ts, src/piraten.ts und src/combat.ts. Das Spiel steht, solange das Fenster offen ist.
import './diplomacy.css';
import { atWar, buyProtection, declareWar, defenseAdvice, peacePrice, pirateAdvice, pirates, protectionPrice, strength } from '../combat';
import { persoenlichkeit } from '../ai';
import {
  angebot, angebotAblehnen, er, forderung, friedenSchliessen, gegner, geschenkGrenze, geschenkWirkung, kannFragen, schenken, stimmungVon,
  tributAblehnen, tributZahlen, vertrag, vertragAnbieten,
} from '../diplomatie';
import { HUMAN } from '../game';
import type { Player } from '../game';
import { bekanntesNest, heuer, minuten as min, nest, nestOrt, nestWeg, piratenAufSee, schutzRest } from '../piraten';
import { sound } from '../audio';
import type { UI } from '../ui';
import { fmt } from './util';

/** − und + ändern das Geschenk um so viele Taler */
const SCHRITT = 250;
const farbe = (p: Player) => '#' + p.color.toString(16).padStart(6, '0');

export class Diplomacy {
  /** gewählter Gegner (Spielernummer) */
  private wer = -1;
  /** Geschenk wird gerade eingestellt (Taler; 0 = nein) */
  private gabe = 0;

  constructor(private ui: UI) {}

  /** bekannte Gegner, dann die Piraten */
  private liste(): Player[] {
    const g = this.ui.g;
    const l = g.players.filter((p) => p.ai && !p.pirate && !p.trader && !p.natives && this.ui.met(p.id));
    const pir = pirates(g);
    if (pir && (g.pirateSeen || bekanntesNest(g) || nestWeg(g))) l.push(pir);
    return l;
  }

  open(wer = -1) {
    this.gabe = 0;
    this.wer = wer;
    const l = this.liste(), g = this.ui.g;
    // zuerst, wer gerade etwas will oder mit wem Krieg herrscht
    if (!l.some((p) => p.id === this.wer)) this.wer = (l.find((p) => forderung(g, p.id)) ?? l.find((p) => angebot(g, p.id)) ?? l.find((p) => gegner(g, p.id) && atWar(g, HUMAN, p.id)) ?? l[0])?.id ?? -1;
    this.render();
  }

  private render() {
    const ui = this.ui, g = ui.g, l = this.liste(), p = g.players[this.wer];
    const links = l.map((q) => {
      const an = q.id === this.wer;
      let z: string;
      if (q.pirate) z = nestWeg(g) ? '🏳️ Nest zerstört' : schutzRest(g) || heuer(g) ? '🕊️ Ruhe' : '☠️ gefährlich';
      else if (q.defeated) z = '🏳️ besiegt';
      else if (atWar(g, HUMAN, q.id)) z = '⚔️ Krieg';
      else if (forderung(g, q.id)) z = '⚠️ fordert Taler';
      else if (q.warnAt !== undefined) z = '⚠️ rüstet';
      else if (angebot(g, q.id)) z = '📜 Angebot';
      else z = vertrag(g, q.id) ? '📜 Vertrag' : '🕊️ Frieden';
      return `<button class="btn dwer${an ? ' on' : ''}" data-wer="${q.id}" aria-pressed="${an}"><span><i class="dot" style="background:${q.pirate ? '#111' : farbe(q)}"></i>${q.pirate ? 'Piraten' : q.name}</span><small>${z}</small></button>`;
    }).join('');
    const rechts = !p ? '<p class="sub">Du kennst noch niemanden. Erkunde die Inseln mit deinem Schiff.</p>' : p.pirate ? this.piraten() : this.gabe ? this.geschenk(p) : this.gegner(p);
    const box = ui.dialog({ title: '🤝 Diplomatie', cls: 'dipl', body: `<div class="dliste">${links}</div><div class="dinfo">${rechts}</div>` });
    this.bind(box);
  }

  /** ein Gegner */
  private gegner(p: Player): string {
    const g = this.ui.g, id = p.id, c = persoenlichkeit(p), me = g.players[HUMAN];
    let h = `<div class="dkopf"><b>${p.name}</b><span>${c.titel}</span></div>`;
    if (p.defeated) return h + '<p class="sub">Ist aus dem Spiel ausgeschieden.</p>';
    const war = atWar(g, HUMAN, id), s = stimmungVon(g, id), ford = forderung(g, id), ang = angebot(g, id);
    h += `<p class="dchar">${c.text}</p>`;
    h += `<div class="dlage"><span class="${war ? 'neg' : ''}">${war ? '⚔️ Krieg' : vertrag(g, id) ? '📜 Frieden mit Handelsvertrag' : '🕊️ Frieden'}</span><span>${s.gesicht} <b>${s.wort}</b></span><span title="Soldaten, Türme und Schiffskanonen">🛡️ Stärke ${strength(g, id)} · du ${strength(g, HUMAN)}</span></div>`;
    h += `<ul class="dgrund">${s.gruende.slice(0, 3).map((x) => `<li class="${x.punkte > 0 ? 'pos' : x.punkte < 0 ? 'neg' : ''}"><i>${x.punkte > 0 ? '＋' : x.punkte < 0 ? '－' : '•'}</i>${x.text}</li>`).join('')}</ul>`;
    const k: string[] = [];
    if (p.warnAt !== undefined && !war) {
      const reicht = !!ford && me.money >= ford.betrag;
      h += `<div class="dbox bad"><p>⚠️ Rüstet zum Krieg – noch ${min(p.warnAt - g.time)}. ${ford ? `Für <b>${fmt(ford.betrag)} Taler</b> lässt ${er(p)} es bleiben.${reicht ? '' : ` Dir fehlen ${fmt(ford.betrag - me.money)}.`}` : defenseAdvice(g) || 'Kommt es zum Krieg, kannst du hier Frieden anbieten.'}</p>${ford ? `<div class="dkn">${reicht ? '<button class="btn ok" id="dTrib">💰 Zahlen</button>' : ''}<button class="btn" id="dNein">Ablehnen</button></div>` : ''}</div>`;
    } else if (ang) h += `<div class="dbox"><p>📜 ${p.name} bietet dir einen Handelsvertrag an (noch ${min(ang - g.time)}).</p><div class="dkn"><button class="btn ok" id="dVer">Annehmen</button><button class="btn" id="dAngX">Ablehnen</button></div></div>`;
    if (war) {
      const preis = peacePrice(g, id);
      if (me.money >= preis) k.push(`<button class="btn ok" id="dFried">🕊️ Frieden schließen<small>${preis ? `Tribut: ${fmt(preis)} Taler` : `${er(p) === 'sie' ? 'Sie' : 'Er'} nimmt ohne Tribut an`}</small></button>`);
      else h += `<p class="sub">🕊️ Frieden kostet ${fmt(preis)} Taler – dir fehlen ${fmt(preis - me.money)}. Bist du deutlich stärker, kostet er nichts.</p>`;
    } else {
      if (vertrag(g, id)) {
        const kontor = this.kontor(id);
        h += `<p class="sub">⚓ ${kontor ? `Lege mit einem Schiff vor ${er(p) === 'sie' ? 'ihrem' : 'seinem'} Kontor an, um zu handeln – auch als Halt einer Handelsroute.` : `${er(p) === 'sie' ? 'Ihr' : 'Sein'} Kontor hast du noch nicht entdeckt. Suche es mit einem Schiff, dann kannst du dort handeln.`} ${er(p) === 'sie' ? 'Ihre' : 'Seine'} Schiffe handeln nach den Aufträgen an deinem Kontor. Viel Handel stimmt ${er(p) === 'sie' ? 'sie' : 'ihn'} freundlich – dann fängt ${er(p)} von sich aus keinen Krieg an.</p>`;
        if (kontor) k.push('<button class="btn" id="dKon">📍 Kontor zeigen</button>');
      } else if (!ang && p.warnAt === undefined) {
        const f = kannFragen(g, id);
        if (f.ok) k.push('<button class="btn ok" id="dVer">📜 Handelsvertrag anbieten</button>');
        else h += `<p class="sub">📜 ${f.reason}</p>`;
      }
      if (me.money >= SCHRITT && this.maxGabe(p) >= SCHRITT) k.push('<button class="btn" id="dGabe">🎁 Taler schenken</button>');
      k.push('<button class="btn danger" id="dKrieg">⚔️ Krieg erklären</button>');
    }
    return `${h}<div class="dkn">${k.join('')}</div>`;
  }

  /** ein entdecktes Kontor des Gegners */
  private kontor(id: number) {
    const g = this.ui.g;
    return g.buildings.find((b) => b.type === 'kontor' && b.owner === id && g.seen[g.idx(b.x, b.y)]);
  }

  /** so viel nimmt er höchstens einzustellen (eine Stufe über „zu viel“, damit man die Grenze sieht) */
  private maxGabe(p: Player): number {
    const g = this.ui.g;
    const m = Math.floor(Math.min(g.players[HUMAN].money, geschenkGrenze(p) + SCHRITT) / SCHRITT) * SCHRITT;
    return geschenkWirkung(g, p.id, Math.min(m, geschenkGrenze(p))) === 'nichts' ? 0 : m;
  }

  /** Geschenk einstellen: die Wirkung steht vorher da */
  private geschenk(p: Player): string {
    const g = this.ui.g, n = this.gabe, w = geschenkWirkung(g, p.id, n), max = this.maxGabe(p);
    const was = {
      viel: ['pos', `😊 ${p.name} wird sich sehr freuen.`], etwas: ['pos', `🙂 ${p.name} wird sich freuen.`], wenig: ['', `😐 Das beeindruckt ${p.name} nur wenig.`],
      nichts: ['', `😐 So wenig bewirkt nichts.`], beleidigt: ['neg', `😠 Zu viel auf einmal: Das wirkt wie Bestechung und beleidigt ${p.name}.`],
    }[w];
    return `<div class="dkopf"><b>🎁 Taler schenken</b><span>${p.name}</span></div>
      <p class="sub">Geschenke heben die Stimmung. Jedes weitere wirkt weniger, und mit der Zeit verblassen sie. Du hast ${fmt(g.players[HUMAN].money)} Taler.</p>
      <div class="dmenge"><button class="btn" data-gd="-1" aria-label="weniger"${n <= SCHRITT ? ' aria-disabled="true"' : ''}>−</button><b>💰 ${fmt(n)} Taler</b><button class="btn" data-gd="1" aria-label="mehr"${n >= max ? ' aria-disabled="true"' : ''}>+</button></div>
      <p class="dwirk ${was[0]}">${was[1]}</p>
      <div class="dkn"><button class="btn" id="dZur">◂ Zurück</button>${w === 'nichts' || w === 'beleidigt' ? '' : '<button class="btn ok" id="dGib">🎁 Schenken</button>'}</div>`;
  }

  private piraten(): string {
    const g = this.ui.g, rest = schutzRest(g), h = heuer(g), n = bekanntesNest(g);
    let t = '<div class="dkopf"><b>🏴‍☠️ Piraten</b></div>';
    if (nestWeg(g)) return `${t}<p>Ihr Nest ist zerstört. Neue Piratenschiffe kommen nicht mehr.${piratenAufSee(g) ? ' Ein Schiff von ihnen ist aber noch unterwegs und überfällt weiter – versenke es.' : ''}</p>`;
    if (h) t += `<div class="dbox"><p>⚔️ Sie jagen für dich die Schiffe von ${g.players[h.ziel].name} – noch ${min(h.bis - g.time)}. ${rest > h.bis - g.time ? `Dich lassen sie noch ${min(rest)} in Ruhe.` : 'So lange lassen sie dich in Ruhe.'}</p></div>`;
    else if (rest) t += `<div class="dbox"><p>🕊️ Die Piraten lassen dich in Ruhe – noch ${min(rest)}.</p></div>`;
    else t += `<p>Sie überfallen Schiffe und beschießen schlecht bewachte Küsten. ${pirateAdvice(g).replace(' (Menü ☰)', '')}</p>`;
    if (n) {
      t += `<p class="sub">Ihr Nest liegt auf ${g.islands[n.island]?.name ?? 'einer Insel'}. Lege dort mit einem Schiff ohne Kanonen (oder mit weißer Flagge 🏳️) an, um zu verhandeln. Fällt das Nest, kommen keine Piraten mehr.</p><div class="dkn"><button class="btn ok" id="dNest">📍 Nest zeigen</button></div>`;
    } else if (nest(g)) t += '<p class="sub">Irgendwo auf einer abgelegenen Insel haben sie ihr Nest. Wer es findet, kann dort verhandeln – oder es zerstören.</p>';
    else if (!rest) t += `<div class="dkn">${g.players[HUMAN].money >= protectionPrice(g) ? `<button class="btn" id="dProt">💰 Schutz kaufen<small>${fmt(protectionPrice(g))} Taler, 20 Minuten</small></button>` : `<p class="sub">Schutz für 20 Minuten kostet ${fmt(protectionPrice(g))} Taler.</p>`}</div>`;
    return t;
  }

  private bind(box: HTMLElement) {
    const ui = this.ui, g = ui.g, id = this.wer, p = g.players[id];
    const auf = (sel: string, fn: () => void) => box.querySelector(sel)?.addEventListener('click', fn);
    box.querySelectorAll<HTMLElement>('[data-wer]').forEach((bt) => bt.addEventListener('click', () => { this.wer = Number(bt.dataset.wer); this.gabe = 0; sound.play('klick'); this.render(); }));
    box.querySelectorAll<HTMLElement>('[data-gd]').forEach((bt) => bt.addEventListener('click', () => {
      this.gabe = Math.max(SCHRITT, Math.min(this.maxGabe(p), this.gabe + Number(bt.dataset.gd) * SCHRITT));
      sound.play('klick'); this.render();
    }));
    const zeigen = (o: { x: number; y: number }) => { ui.closeModal(); ui.input.flyTo({ tx: o.x, tz: o.y }, 650); };
    auf('#dVer', () => {
      const r = vertragAnbieten(g, id);
      sound.play(r.ok ? 'muenzen' : 'klick');
      ui.toast(r.ok ? `📜 ${p.name}: „${r.text}“ Ihr habt jetzt einen Handelsvertrag.` : r.text, r.ok ? 'good' : 'info');
      this.render();
    });
    auf('#dAngX', () => { angebotAblehnen(g, id); sound.play('klick'); this.render(); });
    auf('#dTrib', () => {
      const r = tributZahlen(g, id);
      if (r.ok) sound.play('muenzen'); else ui.toast(r.reason ?? '', 'bad');
      this.render();
    });
    auf('#dNein', () => { tributAblehnen(g, id); sound.play('klick'); this.render(); });
    auf('#dFried', () => {
      const r = friedenSchliessen(g, id);
      ui.toast(r.ok ? `🕊️ Frieden mit ${p.name}` : r.reason ?? '', r.ok ? 'good' : 'bad');
      if (r.ok) sound.play('muenzen');
      this.render();
    });
    auf('#dGabe', () => { this.gabe = Math.min(this.maxGabe(p), 2 * SCHRITT); sound.play('klick'); this.render(); });
    auf('#dZur', () => { this.gabe = 0; sound.play('klick'); this.render(); });
    auf('#dGib', () => {
      const r = schenken(g, id, this.gabe);
      sound.play(r.ok ? 'muenzen' : 'klick');
      ui.toast(r.text, r.ok ? 'good' : 'bad');
      this.gabe = 0; this.render();
    });
    auf('#dKrieg', () => ui.ask(`⚔️ Krieg gegen ${p.name}?`, `Dann greifen dich die Soldaten, Türme und Schiffe dieses Gegners an.${vertrag(g, id) ? ' Euer Handelsvertrag endet sofort.' : ''} Frieden kostet danach meist Tribut.`, '⚔️ Krieg erklären',
      () => { declareWar(g, HUMAN, id); sound.play('alarm'); this.open(id); }, () => this.open(id)));
    auf('#dKon', () => {
      const k = this.kontor(id);
      if (!k) return;
      const [x, y] = g.center(k);
      zeigen({ x, y });
    });
    auf('#dNest', () => { const n = bekanntesNest(g); if (n) zeigen(nestOrt(g, n)); });
    auf('#dProt', () => {
      const r = buyProtection(g);
      ui.toast(r.ok ? '🏴‍☠️ Die Piraten lassen dich 20 Minuten in Ruhe' : r.reason ?? '', r.ok ? 'good' : 'bad');
      if (r.ok) sound.play('muenzen');
      this.render();
    });
  }
}
