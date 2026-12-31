// Bedienoberfläche (HTML über dem 3D-Bild) – der Kern: Tippen, Auswahl, Meldungen, Rückfragen, Fensterrahmen.
// Die einzelnen Teile liegen als Bausteine in src/ui/, jeder mit eigener Gestaltung (src/ui/*.css):
//   hud.ts       Oberleiste, linke Baumenü-Spalte, Warenleiste, Aufgabe, Pause/Tempo, Zoom und Kompass
//   build.ts     Bau-, Wege- und Abriss-Werkzeug, Hinweisleiste, Baumenü-Karten
//   info.ts      Gebäude-, Haus-, Kontor- und Insel-Info
//   ship.ts      Schiffsfenster
//   units.ts     Soldaten- und Flottenfenster (Gruppen, Rahmen, Aufstellung, Ausmustern, Patrouille)
//   windows.ts   Menü, Weltkarte, Hilfe, Verloren-Fenster
//   diplomacy.ts Diplomatie; piraten.ts und partner.ts Fenster vor Ort (Piratennest, Kontor eines Vertragspartners)
// Gerüste für spätere Arbeitspakete (ihr Einstieg bleibt versteckt, solange sie leer sind):
//   stats.ts (Tipp auf Geld/Einwohner), log.ts (Glocke 🔔), fleet.ts (⛵ und Inselname),
//   trade.ts (Reiter „Handel“ im Kontor, Routen im Schiff), settings.ts (Neues Spiel),
//   score.ts (Menüpunkt „Punkte“), natives.ts (Tipp auf eine Häuptlingshütte)
import './ui/fonts.css';
import { BUILDINGS, GoodId, UNITS } from './data';
import { atWar, declareWar, orderAttack, orderBoard, orderFell, orderMove, stopPatrol, whiteFlag } from './combat';
import { formation } from './bedienung';
import { T } from './world';
import { Building, DOCK_RANGE, Game, HUMAN, Ship, ShotKind, Unit } from './game';
import { Input } from './input';
import { View } from './render/scene';
import { LAND_Y } from './render/terrain';
import { sound } from './audio';
import { $, Art, Ort, costText, el } from './ui/util';
import { Hud } from './ui/hud';
import { BuildTool, Mode } from './ui/build';
import { InfoPanel } from './ui/info';
import { ShipPanel } from './ui/ship';
import { UnitsPanel } from './ui/units';
import { Windows } from './ui/windows';
import { Diplomacy } from './ui/diplomacy';
import { PiratenFenster } from './ui/piraten'; // (M2)
import { PartnerFenster } from './ui/partner'; // (M2)
import { amNest, bezahlt, bezahltText, friedenVorbei, nest } from './piraten'; // (M2)
import { partnerAm, partnerKontor, vertrag } from './diplomatie'; // (M2)
import { StatsWindow } from './ui/stats';
import { metRival } from './stats';
import { LogBook } from './ui/log';
import { FleetWindow } from './ui/fleet';
import { TradePanel } from './ui/trade';
import { SettingsWindow } from './ui/settings';
import { ScoreWindow } from './ui/score';
import { NativesWindow } from './ui/natives';
// (L5) Inselkarte beim Anfahren und Antippen einer Insel
import { Inselkarte } from './ui/inselkarte';
import { inselAmPunkt } from './erkunden';
import { amDorf, angriffFragen, angriffsFolgen, dorfLand, dorfRadius, dorfVon } from './natives'; // (S4)
import { dockAt } from './trade';

export { costText };
export type { Mode };

/** Einstellungen für ein Fenster in der Bildmitte (siehe UI.dialog) */
export interface DialogOpts {
  title: string;
  /** Inhalt – scrollt, wenn er nicht passt */
  body: string;
  /** Fuß mit dem Hauptknopf (Los geht's, Schließen, Weiterspielen) – bleibt immer unten sichtbar */
  foot?: string;
  /** zusätzliche CSS-Klasse für die Box (z. B. 'help', 'menu') */
  cls?: string;
  /** false = Rückfrage: kein ✕, Tipp auf den dunklen Hintergrund schließt nicht */
  dismiss?: boolean;
}

export class UI {
  mode: Mode = { kind: 'none' };
  selected: Building | null = null;
  showStorage = false;
  paused = false;
  speed = 1;
  selShip: Ship | null = null;
  /** mehrere gewählte eigene Schiffe (Flotte, ab zwei); bei nur einem Schiff steht es in selShip */
  selShips: Ship[] = [];
  /** ausgewählte eigene Soldaten */
  selUnits: Unit[] = [];
  /** Waren, die gerade eine Rolle spielen (Warenleiste, Lager) */
  relevant = new Set<GoodId>();
  islandInfo: number | null = null;
  /** Infofenster eingeklappt (▾) – gilt, bis etwas anderes gewählt wird */
  infoFolded = false;
  /** Schiffsfenster von selbst eingeklappt (vor dem ersten Kontor, auf See): klappt an einer Küste von selbst auf */
  private autoFold = false;
  /** Gesten auf der Karte und sanfte Kamerafahrten */
  readonly input: Input;

  // ---------- Bausteine ----------
  readonly hud: Hud;
  readonly build: BuildTool;
  readonly info: InfoPanel;
  readonly ship: ShipPanel;
  readonly units: UnitsPanel;
  readonly windows: Windows;
  readonly diplomacy: Diplomacy;
  readonly piraten: PiratenFenster;
  readonly partner: PartnerFenster;
  readonly stats: StatsWindow;
  readonly log: LogBook;
  readonly fleet: FleetWindow;
  readonly trade: TradePanel;
  readonly settings: SettingsWindow;
  readonly score: ScoreWindow;
  readonly natives: NativesWindow;
  readonly inselkarte: Inselkarte;

  /** wofür das Infofenster gerade aufgebaut ist (andere Auswahl = neu aufbauen und aufklappen) */
  private infoKey = '';
  /** eigenes Gebäude, das das gewählte Schiff gerade ansteuert – ein zweiter Tipp darauf öffnet die Info */
  private shipGoal: number | null = null;
  /** darf das offene Fenster per ✕ oder Tipp auf den Hintergrund geschlossen werden? */
  private modalDismiss = false;
  private lostShown = false;

  constructor(public g: Game, public view: View, readonly onNewGame: (g: Game) => void) {
    this.log = new LogBook(this);
    this.hud = new Hud(this);
    this.build = new BuildTool(this);
    this.info = new InfoPanel(this);
    this.ship = new ShipPanel(this);
    this.units = new UnitsPanel(this);
    this.windows = new Windows(this);
    this.diplomacy = new Diplomacy(this);
    this.piraten = new PiratenFenster(this);
    this.partner = new PartnerFenster(this);
    this.stats = new StatsWindow(this);
    this.fleet = new FleetWindow(this);
    this.trade = new TradePanel(this);
    this.settings = new SettingsWindow(this);
    this.score = new ScoreWindow(this);
    this.natives = new NativesWindow(this);
    this.inselkarte = new Inselkarte(this);
    this.buildDom();
    this.input = new Input($('#c'), view, {
      tap: (x, y) => this.tap(x, y),
      // Wege werden per Tippen gebaut (Start, Ziel, ✓). Ein Finger verschiebt die Karte – nur wer einen
      // Ziehpunkt auf dem geplanten Weg anfasst, biegt damit den Weg (gebaut wird erst mit ✓)
      wantsPaint: (x, y) => this.build.wantsDrag(x, y),
      paintStart: (x, y) => this.build.dragStart(x, y),
      paintMove: (x, y) => this.build.dragMove(x, y),
      paintEnd: (cancel, tap) => this.build.dragEnd(cancel, tap),
      // Doppeltipp = nur zoomen: ein zurückgehaltener Tipp im Wege-Werkzeug (Knick weg, neues Ziel) entfällt
      doubleTap: () => { this.build.cancelPendingTap(); return false; },
    });
    // Kompassnadel folgt jeder Drehung sofort
    this.input.onCamera = () => { this.hud.needle(); this.build.cameraMoved(); };
    this.bindGame();
  }

  bindGame() {
    const v = this.view;
    this.g.ev = {
      added: (b) => { v.addBuilding(b); if (b.type === 'kontor' || b.type === 'markt') v.onTerritory(); },
      // (S4) auch Hütten der Ureinwohner haben Land: Grenze mit ihnen verschwinden lassen
      removed: (b) => { v.removeBuilding(b); if (b.type === 'markt' || b.type === 'kontor' || dorfRadius(b.type) || this.piraten?.isNest(b)) v.onTerritory(); if (this.selected === b) this.select(null); if (b.owner === HUMAN) sound.play('abriss'); },
      // Kontor/Marktplatz wechselt den Besitzer (Eroberung): Gebietsgrenze neu zeichnen
      changed: (b) => { v.changedBuilding(b); if (b.type === 'kontor' || b.type === 'markt') v.onTerritory(); },
      roads: () => v.onRoadsChanged(),
      trees: () => v.onTreesChanged(),
      felder: () => v.onFieldsChanged(), // (L4)
      felled: (k) => { v.onFelled(k); if (this.g.seen[k]) sound.play('baum', { x: k % this.g.size, z: Math.floor(k / this.g.size) }); },
      seen: () => v.onSeen(),
      // Meldung aus dem Spiel, auf Wunsch mit Ort (für den Meldungsverlauf)
      message: (t: string, k?: Art, at?: Ort) => this.toast(t, k ?? 'info', at),
      shot: (kind, fx, fy, tx, ty, hit) => this.onShot(kind, fx, fy, tx, ty, hit),
      sunk: (s) => { v.ships.sink(s.id); if (this.visible(s.x, s.y)) sound.play('versenkt', { x: s.x, z: s.y }); if (this.selShip === s) this.selectShip(null); if (this.selShips.includes(s)) this.selectShipsById(this.selShips.filter((o) => o !== s).map((o) => o.id)); },
      died: (u) => { v.onUnitDied(u); if (this.visible(u.x, u.y)) sound.play('fall', { x: u.x, z: u.y }); },
      chop: (u) => { if (this.visible(u.x, u.y)) sound.play('axt', { x: u.x, z: u.y }); },
    };
  }

  /** liegt ein Ort im entdeckten Gebiet? */
  visible(x: number, y: number) {
    const k = this.g.idx(Math.floor(x), Math.floor(y));
    return k >= 0 && k < this.g.seen.length && this.g.seen[k] === 1;
  }

  private onShot(kind: ShotKind, fx: number, fy: number, tx: number, ty: number, hit: boolean) {
    if (!this.visible(fx, fy) && !this.visible(tx, ty)) return;
    // Blitz und Rauch genau an der Mündung der Waffe (Musketier, Kanonier)
    const ab = kind === 'muskete' || kind === 'kanone' ? this.view.units.muendung(fx, fy, kind) : null;
    this.view.fx.shot(kind, fx, fy, tx, ty, hit, ab);
    const at = { x: fx, z: fy };
    if (kind === 'schwert') sound.play('schwert', at);
    else if (kind === 'muskete') sound.play('muskete', at);
    else sound.play('kanone', at);
  }

  setGame(g: Game) {
    this.g = g;
    // Meldungen des vorigen Spiels wegräumen (wichtige blieben sonst stehen, bis man sie antippt)
    document.getElementById('logToasts')?.replaceChildren();
    document.getElementById('toasts')?.replaceChildren();
    this.selUnits = [];
    this.selShips = [];
    this.bindGame();
    this.setMode({ kind: 'none' });
    this.select(null);
    this.view.ships.selected = null;
    this.inselkarte.reset();
  }

  // ---------- DOM ----------

  private buildDom() {
    const hud = $('#hud');
    this.hud.build(hud);
    this.build.buildPanel(hud);
    // Infofenster: feste Kopfknöpfe (▾ einklappen, ✕ schließen), darunter der wechselnde Inhalt
    const info = el('div', 'info hidden', `<div class="ibar"><div class="ititle" id="infoTitle"></div><button class="btn sq" id="infoFold" aria-label="Einklappen">▾</button><button class="btn sq close" id="infoX" aria-label="Schließen">✕</button></div><div class="ibody" id="infoBody"></div><div class="ifoot hidden" id="infoFoot"></div>`);
    info.id = 'info';
    hud.appendChild(info);
    $('#infoX').addEventListener('click', () => this.select(null));
    $('#infoFold').addEventListener('click', () => { this.autoFold = false; this.infoFolded = !this.infoFolded; this.renderInfo(); });
    this.hud.buildBottom(hud);
    // (L5) Inselkarte unten – nach dem Infofenster, damit sie ihm per CSS ausweicht
    this.inselkarte.mount(hud);
    // oben in der Mitte: Bauhinweis (nicht antippbar) und darunter die Meldungen
    const topmid = el('div', 'topmid', '');
    topmid.id = 'topmid';
    hud.appendChild(topmid);
    this.build.buildHint(hud, topmid);
    topmid.appendChild(el('div', 'toasts', '')).id = 'toasts';
    // jeder Knopf klickt hörbar
    hud.addEventListener('pointerdown', (e) => { if ((e.target as HTMLElement).closest('button')) sound.play('klick'); });
    const modal = el('div', 'modal hidden', '');
    modal.id = 'modal';
    // Tipp auf den dunklen Hintergrund schließt Menü, Karte und Hilfe (nicht die Rückfragen)
    modal.addEventListener('click', (e) => { if (e.target === modal && this.modalDismiss) this.closeModal(); });
    hud.appendChild(modal);
  }

  // ---------- Modi (Bauen, Wege, Abreißen: siehe ui/build.ts) ----------

  setMode(m: Mode) { this.build.setMode(m); }

  // Für Tests und ältere Skripte: Weg-Zustand des Bau-Werkzeugs
  get roadStart() { return this.build.roadStart; }
  set roadStart(v: [number, number] | null) { this.build.roadStart = v; }
  get roadCells() { return this.build.roadCells; }
  get roadEndSet() { return this.build.roadEndSet; }
  roadTo(t: [number, number]) { this.build.roadTo(t); }

  // ---------- Tippen ----------

  private tap(x: number, y: number) {
    if (this.build.catOpen) { this.build.closeCat(); return; }
    if (this.mode.kind !== 'none') { this.inselkarte.klein(true); this.build.tap(x, y); return; } // selbst geöffnete Inselkarte wegklappen
    const g = this.g;
    this.selUnits = this.selUnits.filter((u) => g.units.includes(u) && u.ship === undefined);
    const sel = this.selUnits;
    // gewählte Schiffe: ein einzelnes (selShip) oder eine Flotte (selShips)
    const fleet = this.selShips.length ? this.selShips : this.selShip ? [this.selShip] : [];
    // Soldat antippen
    const unit = this.view.pickUnit(x, y);
    if (unit) {
      if (unit.owner === HUMAN) { sound.play('klick'); if (!sel.includes(unit)) this.selectUnits([unit]); return; }
      if (sel.length) { this.attack(unit.owner, () => { orderAttack(g, sel, unit.id); sound.play('marsch'); this.toast(`⚔️ Angriff auf ${UNITS[unit.type].name}`, 'info'); }); return; }
      this.toast(`${UNITS[unit.type].icon} ${UNITS[unit.type].name} von ${g.players[unit.owner]?.name}`, 'info');
      return;
    }
    // Schiff antippen → auswählen / einsteigen / angreifen
    const ship = this.view.pickShip(x, y) ?? this.shipNear(x, y);
    if (ship && ship.owner === HUMAN) {
      sound.play('klick');
      if (sel.length) {
        orderBoard(g, sel, ship);
        this.toast(`🪖 Soldaten gehen an Bord der ${ship.name}`, 'info');
        this.select(null);
        return;
      }
      // (U4) ein weiteres eigenes Schiff nimmt es zur Auswahl dazu (Flotte); ein gewähltes nochmal antippen nimmt es heraus
      if (fleet.length && !(fleet.length === 1 && fleet[0] === ship)) {
        const ids = fleet.includes(ship) ? fleet.filter((s) => s !== ship).map((s) => s.id) : [...fleet.map((s) => s.id), ship.id];
        this.selectShipsById(ids);
        if (ids.length > 1 && !fleet.includes(ship)) this.toast(`⛵ ${ids.length} Schiffe gewählt`, 'info');
        return;
      }
      this.selectShip(ship); return;
    }
    if (ship) {
      const name = ship.type === 'pirat' ? 'Piratenschiff' : g.players[ship.owner]?.trader ? 'Händlerschiff (neutral)' : `Schiff von ${g.players[ship.owner]?.name}`;
      if (fleet.length) { this.fleetAttack(fleet, ship.owner, ship.id, name); return; }
      const kan = sel.filter((u) => u.type === 'kanonier');
      if (kan.length) { this.attack(ship.owner, () => orderAttack(g, kan, ship.id)); return; }
      this.toast(`⛵ ${name}`, 'info');
      return;
    }
    const t = this.view.pick(x, y, true);
    let b = t ? this.g.buildingAt(t[0], t[1]) : undefined;
    // (S4) Gebäude im Nebel verrät ein Tipp nicht
    if (b && b.owner !== HUMAN && !g.seen[g.idx(b.x, b.y)]) b = undefined;
    // Soldaten ausgewählt: angreifen, Bäume fällen oder hinlaufen
    if (sel.length && t) {
      if (b && b.owner !== HUMAN) {
        this.attack(b.owner, () => { orderAttack(g, sel, b.id); sound.play('marsch'); this.toast(`⚔️ Angriff auf ${BUILDINGS[b.type].name}`, 'info'); }, b.island);
        return;
      }
      const gt = this.view.pick(x, y, false) ?? t;
      const k = g.idx(gt[0], gt[1]);
      // (U4) Tipp auf Wald: Bäume fällen (Kanoniere haben keine Axt – nur sie gewählt: hinlaufen)
      if (!b && g.tiles[k] === T.Wald && sel.some((u) => u.type !== 'kanonier')) {
        const fell = () => {
          const n = orderFell(g, sel, k);
          if (n) { sound.play('marsch'); this.toast(`🪓 ${n === 1 ? 'Ein Soldat fällt' : `${n} Soldaten fällen`} Bäume – zum Hinlaufen auf freies Land tippen`, 'info'); }
          else this.toast('Dort kommen die Soldaten nicht an die Bäume', 'bad');
        };
        // (S4) die Bäume im Dorf der Ureinwohner bleiben stehen
        if (dorfLand(g, k)) { this.toast('🪶 Dieser Wald gehört dem Dorf der Ureinwohner', 'info'); return; }
        // im Frieden auf fremdem Gebiet nur nach Rückfrage
        const ow = g.own[k];
        if (ow >= 0 && ow !== HUMAN && !atWar(g, HUMAN, ow)) {
          this.ask('🪓 Bäume auf fremdem Land fällen?', `Der Wald liegt im Gebiet von ${g.players[ow]?.name ?? 'einem Nachbarn'}, mit dem Frieden herrscht. Er wird das nicht gern sehen.`, '🪓 Trotzdem fällen', fell);
          return;
        }
        fell();
        return;
      }
      if (g.tiles[k] !== 0) {
        const n = orderMove(g, sel, gt[0] + 0.5, gt[1] + 0.5, formation(g));
        if (n) sound.play('marsch'); else this.toast('Dorthin kommen die Soldaten nicht', 'bad');
        return;
      }
    }
    // gewählte Schiffe + fremdes Gebäude → beschießen (alle mit Kanonen)
    // ((S4) die Häuptlingshütte ist zuerst der Ort zum Tauschen: Ziel erst, wenn der Friede schon gebrochen ist)
    const reden = !!b && fleet.length === 1 && (this.piraten.isNest(b) ? whiteFlag(g, fleet[0]) : !!partnerKontor(g, b)); // (M2) unter weißer Flagge verhandeln, beim Partner handeln
    const tausch = reden || !!b && this.natives.isHut(b) && !dorfVon(g, b)?.hostile;
    if (fleet.length && b && !tausch && b.owner !== HUMAN && fleet.some((s) => (s.guns ?? 0) > 0)) { this.fleetAttack(fleet, b.owner, b.id, BUILDINGS[b.type].name); return; }
    // Flotte: aufs Meer oder an die Küste – in einer Linie hinfahren
    if (this.selShips.length) {
      const gt = this.view.pick(x, y, false) ?? t;
      if (!gt) { this.toast('Dort ist die Karte zu Ende – tippe aufs Meer oder auf eine Insel', 'info'); return; }
      const n = this.units.fleetMove(this.selShips, gt[0] + 0.5, gt[1] + 0.5);
      if (n) { sound.play('glocke'); this.toast(`⛵ ${n} Schiffe fahren in einer Linie`, 'info'); }
      else this.toast('Dorthin findet kein Schiff einen Weg', 'bad');
      return;
    }
    // Schiff ausgewählt: aufs Meer, aufs Land oder auf ein Gebäude getippt → hinsegeln
    if (this.selShip) { this.shipTap(x, y, t, b); return; }
    if (b) {
      sound.play('klick');
      // Häuptlingshütte der Ureinwohner: eigenes Fenster (sobald es Inhalt hat)
      if (this.natives.ready && this.natives.isHut(b)) { this.select(null); this.natives.open(b); return; }
      this.select(b);
      return;
    }
    // (L5) entdeckte Insel – Land, Strand oder das flache Wasser direkt an der Küste – zeigt die Inselkarte unten.
    // Im eigenen Baugebiet schließt ein Tipp zuerst, was offen ist (Infofenster, Inselkarte); erst ein Tipp, wenn
    // nichts offen ist, zeigt die Karte. Gebäude, Schiffe und Soldaten wurden oben schon behandelt (sie gehen vor).
    const isl = t ? inselAmPunkt(g, t[0] + 0.5, t[1] + 0.5, 1.5) : -1;
    if (isl >= 0) {
      const open = this.selected || this.showStorage || this.islandInfo !== null || this.inselkarte.shown >= 0;
      if (this.g.area[g.idx(t![0], t![1])] && open) { this.inselkarte.hide(); this.select(null); return; }
      sound.play('klick');
      this.showIsland(isl, t ?? undefined);
      return;
    }
    this.inselkarte.hide();
    this.select(null);
  }

  /** (U4) gewählte Schiffe greifen ein Ziel an: alle mit Kanonen gemeinsam (Rückfrage, solange Frieden herrscht) */
  private fleetAttack(fleet: Ship[], owner: number, id: number, name: string) {
    const armed = fleet.filter((s) => (s.guns ?? 0) > 0);
    if (!armed.length) { this.toast(fleet.length > 1 ? 'Keines der Schiffe hat Kanonen – lade sie am Kontor' : 'Dein Schiff hat keine Kanonen – lade sie am Kontor', 'bad'); return; }
    this.attack(owner, () => {
      const n = this.units.fleetAttack(armed, id);
      sound.play('glocke');
      this.toast(n > 1 ? `💣 ${n} Schiffe greifen ${name} an` : `💣 ${armed[0].name} greift ${name} an`, 'info');
    }, this.g.byId.get(id)?.island);
  }

  /** gewähltes Schiff steuern: Meer, Land (zur Küste) oder ein eigenes Gebäude (dort anlegen) */
  private shipTap(x: number, y: number, t: [number, number] | null, b: Building | undefined) {
    const g = this.g, s = this.selShip!;
    if (b && b.owner === HUMAN) {
      // zweiter Tipp auf dasselbe Gebäude – oder das Schiff liegt schon dort: Gebäude-Info öffnen
      if (this.shipGoal === b.id || this.shipAt(s, b)) { this.select(b); return; }
      const d = BUILDINGS[b.type];
      this.shipGoal = b.id;
      stopPatrol(g, s); // (U4)
      if (this.sailTo(s, b)) {
        sound.play('glocke');
        this.toast(`⛵ Kurs auf ${d.icon} ${d.name} – nochmal tippen zeigt die Info`, 'info');
      } else this.toast('Dorthin findet das Schiff keinen Weg – nochmal tippen zeigt die Info', 'bad');
      return;
    }
    // (S4) Häuptlingshütte der Ureinwohner: hinsegeln; liegt das Schiff schon dort (oder zweiter Tipp), öffnet sich der Tausch
    const dorf = b && this.natives.isHut(b) ? dorfVon(g, b) : null;
    if (b && dorf) {
      if (this.shipGoal === b.id || amDorf(g, s, dorf)) { this.natives.open(b, s); return; }
      this.shipGoal = b.id;
      stopPatrol(g, s);
      const at = dockAt(g, b);
      if ((at && g.moveShip(s, at[0], at[1])) || this.sailTo(s, b)) {
        sound.play('glocke');
        this.toast(`⛵ Kurs auf 🪶 Dorf ${dorf.name} – nochmal tippen zeigt den Tausch`, 'info');
      } else this.toast('Dorthin findet das Schiff keinen Weg – nochmal tippen zeigt den Tausch', 'bad');
      return;
    }
    // (M2) Piratennest oder Kontor eines Vertragspartners: hinsegeln; liegt das Schiff schon dort, öffnet sich das Fenster
    const zumNest = !!b && this.piraten.isNest(b), partner = b ? partnerKontor(g, b) : null;
    if (b && (zumNest || partner)) {
      if (zumNest ? amNest(g, s) : partnerAm(g, s) === b) { if (zumNest) this.piraten.open(s); else this.partner.open(s, b); return; }
      if (this.shipGoal === b.id) { this.select(b); return; } // zweiter Tipp unterwegs: Info
      this.shipGoal = b.id;
      stopPatrol(g, s);
      const n = nest(g), ziel = zumNest && n ? g.byId.get(n.haupt) ?? b : b, at = dockAt(g, ziel);
      if ((at && g.moveShip(s, at[0], at[1])) || this.sailTo(s, ziel)) {
        sound.play('glocke');
        this.toast(zumNest ? '⛵ Kurs auf das Piratennest – dort angekommen antippen und verhandeln' : `⛵ Kurs auf das Kontor von ${partner!.name} – dort angekommen antippen und handeln`, 'info');
      } else this.toast('Dorthin findet das Schiff keinen Weg', 'bad');
      return;
    }
    const gt = this.view.pick(x, y, false) ?? t;
    // außerhalb der Karte: kurze Meldung, das Schiff bleibt gewählt
    if (!gt) { this.toast('Dort ist die Karte zu Ende – tippe aufs Meer oder auf eine Insel', 'info'); return; }
    this.shipGoal = null;
    const k = g.idx(gt[0], gt[1]);
    const water = g.tiles[k] === 0;
    // Ziel im Nebel: immer dieselbe Meldung – sie verrät nicht, ob dort Land ist
    const fog = !g.seen[k];
    stopPatrol(g, s); // (U4) ein anderer Fahrbefehl beendet die Patrouille
    if (this.steer(s, gt[0] + 0.5, gt[1] + 0.5)) { this.toast(fog || water ? '⛵ Kurs gesetzt' : '⛵ Kurs zur Küste', 'info'); sound.play('glocke'); }
    else this.toast('Dorthin findet das Schiff keinen Weg', 'bad');
  }

  /** Noch kein Kontor und das Schiff liegt an keiner Küste, an der es eines gründen könnte */
  private shipAtSea(s: Ship): boolean {
    const g = this.g;
    return !g.kontor(HUMAN) && (s.path.length > 0 || g.shipNearIsland(s) < 0);
  }

  /** Karte so rücken, dass das Land vor dem Schiff frei zu sehen ist (nur, wenn man gerade auf das Schiff schaut) */
  private showCoast(s: Ship) {
    const g = this.g, isl = g.islands[g.shipNearIsland(s)], r = this.view.rig;
    if (!isl || Math.hypot(r.tx - s.x, r.tz - s.y) > r.dist) return;
    const d = Math.hypot(isl.cx - s.x, isl.cy - s.y) || 1, f = Math.min(1, 8 / d);
    this.keepLeft(s.x + (isl.cx - s.x) * f, s.y + (isl.cy - s.y) * f);
  }

  /** Pfeil „Unerkundet“ bei gewähltem Schiff: dorthin segeln */
  sailToward(s: Ship, x: number, y: number) {
    this.shipGoal = null;
    stopPatrol(this.g, s);
    if (this.steer(s, x, y)) { this.toast('⛵ Kurs auf eine unerkundete Insel', 'info'); sound.play('glocke'); }
    else this.toast('Dorthin findet das Schiff keinen Weg', 'bad');
  }

  /** Kurs auf einen Punkt; geht das nicht, dann so weit wie möglich in diese Richtung (auf der Linie vom Schiff dorthin) */
  private steer(s: Ship, x: number, y: number): boolean {
    const g = this.g;
    if (g.moveShip(s, x, y)) return true;
    for (let f = 0.9; f > 0.05; f -= 0.1) {
      const px = s.x + (x - s.x) * f, py = s.y + (y - s.y) * f;
      const tx = Math.floor(px), ty = Math.floor(py);
      if (g.inMap(tx, ty) && g.isWater(g.idx(tx, ty)) && g.moveShip(s, px, py)) return true;
    }
    return false;
  }

  /** Schiff liegt schon an diesem Gebäude (am Kontor: in Ladereichweite) */
  private shipAt(s: Ship, b: Building): boolean {
    if (s.path.length) return false;
    const g = this.g;
    if (b.type === 'kontor') return g.shipDock(s) === b;
    const [cx, cy] = g.center(b);
    return Math.hypot(cx - s.x, cy - s.y) <= BUILDINGS[b.type].size / 2 + 3.5;
  }

  /** zum Gebäude segeln: an das nächste erreichbare Wasserfeld daneben (beim Kontor in Ladereichweite) */
  private sailTo(s: Ship, b: Building): boolean {
    const g = this.g, [cx, cy] = g.center(b);
    const R = b.type === 'kontor' ? DOCK_RANGE : BUILDINGS[b.type].size / 2 + 3;
    const cand: [number, number, number][] = [];
    for (let y = Math.floor(cy - R); y <= Math.ceil(cy + R); y++) for (let x = Math.floor(cx - R); x <= Math.ceil(cx + R); x++) {
      if (!g.inMap(x, y) || !g.isWater(g.idx(x, y))) continue;
      const d = Math.hypot(x + 0.5 - cx, y + 0.5 - cy);
      if (d <= R) cand.push([x, y, d + Math.hypot(x + 0.5 - s.x, y + 0.5 - s.y) * 0.01]);
    }
    cand.sort((a, c) => a[2] - c[2]);
    // erste paar Kandidaten probieren (ein Teich hinter dem Kontor ist nicht erreichbar)
    for (const [x, y] of cand.slice(0, 6)) if (g.moveShip(s, x + 0.5, y + 0.5)) return true;
    // kein Wasser in der Nähe (Gebäude im Landesinneren): so nah wie möglich an die Küste
    return g.moveShip(s, cx, cy);
  }

  /** Schiff in Fingernähe (auch fremde) */
  private shipNear(x: number, y: number): Ship | undefined {
    const t = this.view.pick(x, y, false);
    if (!t) return undefined;
    let best: Ship | undefined, bd = 1.8;
    for (const s of this.g.ships) {
      if (s.owner !== HUMAN && !this.visible(s.x, s.y)) continue;
      const d = Math.hypot(s.x - t[0] - 0.5, s.y - t[1] - 0.5);
      if (d < bd) { bd = d; best = s; }
    }
    return best;
  }

  /** Angriff – herrscht noch Frieden, vorher fragen (island = Insel des Ziels, für die Folgen bei Ureinwohnern) */
  attack(owner: number, go: () => void, island = -1) {
    const g = this.g, p = g.players[owner];
    if (!p || owner === HUMAN) return;
    // der freie Händler ist neutral und lässt sich nicht angreifen (src/trade.ts)
    if (p.trader) { this.toast('Der freie Händler ist neutral – ihn kann man nicht angreifen', 'info'); return; }
    if (atWar(g, HUMAN, owner)) { go(); return; }
    // Ureinwohner: nur auf ausdrücklichen Befehl nach deutlicher Rückfrage, kein Krieg
    if (p.natives) {
      if (!angriffFragen(g, island)) { go(); return; } // (S4) dieses Dorf greift er schon an, die Folgen sind bekannt
      this.ask('🪶 Wirklich die Ureinwohner angreifen?', angriffsFolgen(g, island), '⚔️ Trotzdem angreifen', go);
      return;
    }
    if (p.pirate) {
      this.ask('🏴‍☠️ Die Piraten angreifen?', bezahlt(g) ? `${bezahltText(g)} Damit ist es dann sofort vorbei.` : 'Sie lassen dich gerade in Ruhe.', '⚔️ Angreifen', () => { friedenVorbei(g); go(); });
      return;
    }
    this.ask(`⚔️ Krieg gegen ${p.name}?`, 'Mit diesem Gegner herrscht Frieden. Ein Angriff bedeutet Krieg – dann greifen dich auch dessen Soldaten, Türme und Schiffe an.' + (vertrag(g, owner) ? ' Euer Handelsvertrag endet sofort.' : ''), '⚔️ Krieg erklären', () => { declareWar(g, HUMAN, owner); go(); });
  }

  // ---------- Auswahl ----------

  selectUnits(list: Unit[]) {
    // ein offenes Bau-, Wege- oder Abriss-Werkzeug endet, sobald etwas gewählt wird (sonst ginge der nächste Tipp ans Werkzeug)
    const mk = this.mode.kind;
    if (mk === 'build' || mk === 'road' || mk === 'demolish' || mk === 'field' || mk === 'felder') this.build.setMode({ kind: 'none' });
    this.select(null);
    this.selUnits = list;
    this.view.units.selected = new Set(list.map((u) => u.id));
    this.renderInfo();
    if (list.length) this.keepLeft(list[0].x, list[0].y);
  }

  selectShip(s: Ship | null) {
    // ein offenes Bau-, Wege- oder Abriss-Werkzeug endet, sobald etwas gewählt wird (sonst ginge der nächste Tipp ans Werkzeug)
    const mk = this.mode.kind;
    if (mk === 'build' || mk === 'road' || mk === 'demolish' || mk === 'field' || mk === 'felder') this.build.setMode({ kind: 'none' });
    this.select(null);
    this.selShip = s;
    this.view.ships.selected = s ? s.id : null;
    this.renderInfo();
    if (s) this.keepLeft(s.x, s.y);
    if (s && !s.path.length && this.shipAtSea(s)) this.toast('⛵ Jetzt die Insel oder das Meer antippen', 'info');
  }

  /** (U4) eigene Schiffe wählen: eines = Schiffsfenster, mehrere = Flotte (gemeinsam fahren, angreifen, Patrouille) */
  selectShipsById(ids: readonly number[]) {
    const list = ids.map((id) => this.g.ships.find((s) => s.id === id && s.owner === HUMAN)).filter((s): s is Ship => !!s);
    if (list.length <= 1) { this.selectShip(list[0] ?? null); return; }
    this.select(null);
    this.selShips = list;
    for (const s of list) this.view.ships.multi.add(s.id);
    this.view.invalidate();
    this.renderInfo();
  }

  select(b: Building | null) {
    this.selected = b;
    this.showStorage = false;
    this.islandInfo = null;
    this.shipGoal = null;
    if (this.selShip) { this.selShip = null; this.view.ships.selected = null; }
    if (this.selShips.length) { this.selShips = []; this.view.ships.multi.clear(); this.view.invalidate(); } // (U4)
    if (this.selUnits.length) { this.selUnits = []; this.view.units.selected = new Set(); }
    this.view.setSelected(b);
    if (b) this.build.closeCat();
    this.renderInfo();
    if (b) { const [cx, cy] = this.g.center(b); this.keepLeft(cx, cy); }
  }

  /** Inselinfo zeigen: die Inselkarte unten (at = angetippte Stelle; die Kamera bleibt, wo sie ist) */
  showIsland(isl: number, at?: [number, number]) {
    void at;
    this.select(null);
    this.inselkarte.show(isl);
  }

  /** Lager & Bilanz der Insel im Blick */
  openStorage() {
    this.select(null);
    this.build.closeCat();
    this.showStorage = true;
    this.renderInfo();
  }

  /** Kamera sanft so verschieben, dass ein Punkt im freien Bereich liegt (nicht unter dem Infofenster) */
  keepLeft(x: number, y: number) {
    const v = this.view, cam = v.camera;
    v.updateCamera();
    cam.updateMatrixWorld();
    const p = cam.position.clone().set(x, LAND_Y, y).project(cam);
    if (p.z > 1) return; // hinter der Kamera
    const rc = v.renderer.domElement.getBoundingClientRect();
    const sx = rc.left + ((p.x + 1) / 2) * rc.width, sy = rc.top + ((1 - p.y) / 2) * rc.height;
    // freier Bereich: rechts der Baumenü-Spalte, links vom Infofenster, unter der Oberleiste
    const box = $('#info');
    const ir = box.classList.contains('hidden') ? null : box.getBoundingClientRect();
    const lr = document.querySelector<HTMLElement>('#hud .left')?.getBoundingClientRect();
    const tr = document.querySelector<HTMLElement>('#hud .top')?.getBoundingClientRect();
    const left = Math.max(rc.left, lr && lr.width ? lr.right : rc.left) + 24;
    const right = (ir && ir.width ? ir.left : rc.right) - 24;
    const top = (tr ? tr.bottom : rc.top) + 30, bottom = rc.bottom - 50;
    if (right - left < 60 || bottom - top < 60) return;
    const inX = sx >= left && sx <= right, inY = sy >= top && sy <= bottom;
    if (inX && inY) return; // schon gut zu sehen
    const at = v.groundPoint(inX ? sx : (left + right) / 2, inY ? sy : (top + bottom) / 2);
    if (!at) return;
    const r = v.rig, tx0 = r.tx, tz0 = r.tz, dx = x - at.x, dz = y - at.z;
    this.input.animate(380, (e) => { r.tx = tx0 + dx * e; r.tz = tz0 + dz * e; });
  }

  // ---------- Infofenster ----------

  /** Inhalt des Infofensters setzen – nur wenn er sich geändert hat (sonst gehen Tipps auf Knöpfe verloren).
   *  foot = Knöpfe der festen Fußleiste (leer = keine Leiste).
   *  true = neu aufgebaut: dann die Knöpfe darin neu verbinden */
  setInfo(html: string, foot = ''): boolean {
    const body = $('#infoBody') as HTMLElement & { _h?: string };
    const key = html + '\u0000' + foot;
    if (body._h === key) return false;
    body._h = key;
    body.innerHTML = html;
    // Titel (erste Überschrift) in die feste Kopfzeile neben ▾ ✕ – so liegt beim Wischen nichts unter den Kopfknöpfen
    const title = $('#infoTitle');
    const first = body.firstElementChild;
    if (first?.tagName === 'H3') title.replaceChildren(first); else title.replaceChildren();
    // Fußleiste: Hauptknöpfe (Abreißen, Bewaffnen, Ausbilden, Bestellen …) bleiben beim Wischen stehen
    const f = $('#infoFoot');
    f.innerHTML = foot;
    f.classList.toggle('hidden', !foot);
    return true;
  }

  renderInfo() {
    const box = $('#info');
    const b = this.selected;
    if (this.selUnits.length) { this.selUnits = this.selUnits.filter((u) => this.g.units.includes(u) && u.ship === undefined); if (!this.selUnits.length) this.view.units.selected = new Set(); }
    // (U4) Flotte: versenkte Schiffe fallen heraus; bleibt eines übrig, gilt das Schiffsfenster
    if (this.selShips.length) {
      const alive = this.selShips.filter((s) => this.g.ships.includes(s));
      if (alive.length !== this.selShips.length) { this.selectShipsById(alive.map((s) => s.id)); return; }
    }
    if (!b && !this.showStorage && !this.selShip && !this.selShips.length && this.islandInfo === null && !this.selUnits.length) {
      box.classList.add('hidden');
      document.body.classList.remove('info-open', 'info-folded');
      this.infoKey = '';
      return;
    }
    // andere Auswahl: Inhalt sicher neu aufbauen (Knöpfe gehören zum neuen Objekt) und wieder aufklappen
    let fresh = false;
    const key = `${b?.id ?? ''}|${this.showStorage}|${this.selShip?.id ?? ''}|${this.islandInfo ?? ''}|${this.selUnits.map((u) => u.id).join(',')}|${this.selShips.map((s) => s.id).join(',')}`;
    if (key !== this.infoKey) {
      this.infoKey = key;
      // vor dem ersten Kontor bleibt die Karte frei: Das Schiffsfenster würde sonst die Insel verdecken, die man antippen will
      this.infoFolded = this.autoFold = !!this.selShip && this.shipAtSea(this.selShip);
      ($('#infoBody') as HTMLElement & { _h?: string })._h = undefined;
      fresh = true;
    }
    // Ankunft an einer Küste: Fenster mit „Kontor bauen“ aufklappen und die Insel daneben ins Bild rücken
    const da = this.autoFold && !(this.selShip && this.shipAtSea(this.selShip));
    if (da) this.autoFold = this.infoFolded = false;
    box.classList.remove('hidden');
    box.classList.toggle('folded', this.infoFolded);
    box.classList.toggle('slim', !this.selShip && (this.selUnits.length > 0 || this.selShips.length > 0));
    document.body.classList.add('info-open');
    document.body.classList.toggle('info-folded', this.infoFolded);
    const fold = $('#infoFold');
    fold.textContent = this.infoFolded ? '▸' : '▾';
    fold.setAttribute('aria-label', this.infoFolded ? 'Aufklappen' : 'Einklappen');
    if (this.selShip) this.ship.render(this.selShip);
    else if (this.selShips.length) this.units.renderFleet(this.selShips);
    else if (this.selUnits.length) this.units.render(this.selUnits);
    else if (this.islandInfo !== null) this.info.renderIsland(this.islandInfo);
    else this.info.render(b, this.showStorage);
    // neues Fenster beginnt oben (nicht dort, wohin man im vorigen gewischt hatte) – erst jetzt, wo es sichtbar
    // ist: bei einem versteckten Fenster übergeht der Browser das Zurücksetzen
    if (fresh) $('#infoBody').scrollTop = 0;
    if (da && this.selShip) this.showCoast(this.selShip);
  }

  // ---------- Fenster (Menü, Karte, Hilfe, Diplomatie: siehe ui/windows.ts, ui/diplomacy.ts) ----------

  openMap() { this.windows.openMap(); }
  openMenu() { this.windows.openMenu(); }
  openHelp() { this.windows.openHelp(); }
  openDiplomacy() { this.diplomacy.open(); }

  /** Gegner, die man schon getroffen hat – einmal bekannt, immer bekannt. Dieselbe Regel wie für seine Angebote und
   *  Forderungen (stats.metRival): Sonst käme eine Meldung, auf die man im Fenster „Diplomatie“ nicht antworten kann. */
  met(id: number): boolean { return metRival(this.g, id); }

  // ---------- Leisten ----------

  updateHud() {
    const g = this.g;
    this.hud.update();
    if (this.selShip || this.selShips.length || this.selUnits.length) this.renderInfo();
    // Niederlage: festes Fenster
    if (g.players[HUMAN].defeated && !this.lostShown) { this.lostShown = true; this.windows.showLost(); }
    if (!g.players[HUMAN].defeated) this.lostShown = false;
    this.build.refresh();
    if (this.selected || this.showStorage) this.renderInfo();
    this.hud.updateQuest();
    this.inselkarte.update();
  }

  togglePause() {
    this.paused = !this.paused;
    this.hud.updateSpeedBtn();
  }

  // ---------- Meldungen ----------

  /** kurze Meldung oben; jede Meldung geht auch in den Meldungsverlauf (mit Ort, falls bekannt) */
  toast(text: string, kind: Art = 'info', at?: Ort) {
    this.log.add(text, kind, at);
    // passendes Geräusch zur Meldung
    if (/freigeschaltet/i.test(text)) sound.play('freischalten');
    else if (/eingezogen/.test(text)) sound.play('aufstieg');
    else if (/Aufgabe erledigt|ausgebaut/.test(text)) sound.play('muenzen');
    else if (/Stapel/.test(text)) sound.play('horn');
    // (S3) Ereignisse: Feuer, Pest und Dürre mit Sturmglocke, Schatz mit Münzen
    else if (/^(🔥 Feuer|💀 Pest auf|☀️ Dürre)/u.test(text)) sound.play('alarm');
    else if (/^💰 Schatz/u.test(text)) sound.play('muenzen');
    else if (/^⚠️/.test(text) || /^⚔️ (Angriff|Dein Schiff|.* erklärt dir)/.test(text) || /Piraten gesichtet/.test(text)) sound.play('alarm');
    else if (/^(⚔️|💣) /.test(text)) { /* Befehl – eigener Klang */ }
    else if (/ausgebildet/.test(text)) sound.play('marsch');
    else if (/erobert!|besiegt|versenkt!/.test(text) && kind === 'good') sound.play('aufstieg');
    else if (kind === 'bad') sound.play('fehler');
    else if (kind === 'good' || /Kontor auf/.test(text)) sound.play('nachricht');
    // (U3) Einblendung links unten zeigt der Meldungsverlauf selbst (ui/log.ts, schon bei log.add oben)
    if (this.log.ready) return;
    const box = $('#toasts');
    // Art als eigene Klasse (toast-info …) – „info“ und „good“ allein sind schon Infofenster und Warenknöpfe
    const t = el('div', `toast toast-${kind}`, text);
    box.appendChild(t);
    // höchstens 3 Meldungen; wichtige (Warnungen, Krieg) bleiben am längsten stehen
    t.dataset.important = kind === 'bad' && /^(⚠️|⚔️ .* erklärt dir|🚩|🏴‍☠️)|verloren/.test(text) ? '1' : '';
    while (box.children.length > 3) {
      const kids = Array.from(box.children) as HTMLElement[];
      (kids.find((c) => !c.dataset.important && c !== t) ?? kids[0]).remove();
    }
    // wichtige oder lange Meldungen länger zeigen
    const ms = /^(⚠️|⚔️ .* erklärt dir|🚩|🏴‍☠️)|verloren/.test(text) ? 7500 : Math.min(6000, 2600 + Math.max(0, text.length - 40) * 45);
    setTimeout(() => t.classList.add('out'), ms);
    setTimeout(() => t.remove(), ms + 500);
  }

  /**
   * (U4) Meldung mit einem Knopf (z. B. „↩ Rückgängig“), steht ms lang. Eine neue ersetzt die vorige,
   * damit oben nie mehrere Knöpfe stehen. Geht auch in den Meldungsverlauf (ohne Knopf).
   */
  toastAction(text: string, label: string, run: () => void, ms = 8000) {
    // (U3 + U4) mit Meldungsverlauf: der Knopf steht in derselben Meldungszeile links unten
    if (this.log.ready) { this.log.action(text, label, run, ms); return; }
    this.log.add(text, 'info');
    const box = $('#toasts');
    box.querySelector('.toast.act')?.remove();
    const t = el('div', 'toast toast-info act', `<span></span><button class="btn">${label}</button>`);
    (t.firstElementChild as HTMLElement).textContent = text;
    t.dataset.important = '1';
    t.querySelector('button')!.addEventListener('click', () => { t.remove(); run(); });
    box.appendChild(t);
    while (box.children.length > 3) {
      const kids = Array.from(box.children) as HTMLElement[];
      (kids.find((c) => !c.dataset.important && c !== t) ?? kids[0]).remove();
    }
    setTimeout(() => t.classList.add('out'), ms);
    setTimeout(() => t.remove(), ms + 400);
  }

  // ---------- Fensterrahmen, Rückfragen ----------

  /** Fenster in der Bildmitte: Kopf mit Titel (und ✕), Inhalt scrollt, Fuß mit dem Hauptknopf bleibt unten sichtbar.
   *  Gibt die Box zurück, damit der Aufrufer seine Knöpfe verbinden kann. */
  dialog(o: DialogOpts): HTMLElement {
    const m = $('#modal');
    m.classList.remove('hidden');
    this.modalDismiss = o.dismiss !== false;
    m.innerHTML = `<div class="box ${o.cls ?? ''}" role="dialog" aria-modal="true">
      <div class="dhead"><h2>${o.title}</h2>${this.modalDismiss ? '<button class="btn sq dx" aria-label="Schließen">✕</button>' : ''}</div>
      <div class="dbody">${o.body}</div>${o.foot ? `<div class="dfoot">${o.foot}</div>` : ''}</div>`;
    m.querySelector('.dx')?.addEventListener('click', () => this.closeModal());
    return m.querySelector('.box') as HTMLElement;
  }

  /** Eigene Rückfrage (Browser-Dialoge sind nicht überall erlaubt). onNo: z. B. zurück zum vorigen Fenster */
  ask(title: string, text: string, yes: string, onYes: () => void, onNo?: () => void) {
    this.dialog({
      title, cls: 'ask', dismiss: false,
      body: `<p class="sub">${text}</p>`,
      foot: `<div class="row2"><button class="btn" id="askNo">Abbrechen</button><button class="btn danger" id="askYes">${yes}</button></div>`,
    });
    $('#askNo').addEventListener('click', () => { this.closeModal(); onNo?.(); });
    $('#askYes').addEventListener('click', () => { this.closeModal(); onYes(); });
  }

  closeModal() {
    if (!$('#modal').classList.contains('hidden')) sound.play('zu');
    $('#modal').classList.add('hidden');
    this.modalDismiss = false;
  }
}
