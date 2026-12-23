// Schwierigkeit beim Spielstart (Paket P1). Entscheidung des Nutzers vom 31.10.2026:
// leicht / normal / schwer mit 20 000 / 15 000 / 10 000 Talern Startgeld; Standard „normal“:
// Computergegner wachsen bis zu den Kaufleuten, besiedeln 2 bis 3 Inseln und greifen nur nach
// einer Vorwarnung an; Ereignisse (Feuer, Pest …) standardmäßig „mild“.
// Die Werte für die Computergegner (höchste Stufe, Zahl der Inseln, Angriff, Tempo, Soldaten) liest
// das Paket KI2 über kiGrenzen() (src/ai.ts, src/combat.ts). Dazu wirken Startgeld, Kasse der Gegner,
// Belohnung der Aufgaben und die Schonzeit vor den Piraten.
import type { Game, Schwierigkeit } from './game';

export interface Stufenwerte {
  /** Anzeige im Fenster „Neues Spiel“ */
  name: string;
  /** kurze Erklärung (einfaches Deutsch) */
  text: string;
  /** Startgeld des Spielers (Taler) */
  startgeld: number;
  /** Startkasse der Computergegner im Verhältnis zum bisherigen Startgeld */
  kiKasse: number;
  /** Belohnung für erledigte Aufgaben (Faktor) */
  belohnung: number;
  /** höchste Bewohnerstufe der Computergegner (0 = Pioniere … 4 = Aristokraten) */
  kiStufe: number;
  /** so viele Inseln besiedeln die Computergegner: mindestens, höchstens (die Heimat mitgezählt) */
  kiInseln: [number, number];
  /** Angriffe der Computergegner: nur nach Vorwarnung; „spaet“ = erst nach einer langen Schonzeit */
  kiAngriff: 'spaet' | 'vorwarnung';
  /** Tempo: ein Gegner hat höchstens Spieler-Einwohner × Faktor + Zuschlag */
  kiTempo: [number, number];
  /** Faktor für die Zahl der Soldaten der Gegner */
  kiTruppen: number;
  /** Söldner der Gegner (Soldaten ohne Burg, nur Computergegner, KI2b): „krieg“ = nur im Krieg und nach einer
   *  Vorwarnung, „eroberin“ = dazu hält die Eroberin schon im Frieden einige */
  kiSoeldner: 'krieg' | 'eroberin';
  /** Faktor für die Zeit zwischen zwei Bau-Entscheidungen der Gegner (größer = sie bauen langsamer, KI2c) */
  kiDenk: number;
  /** Faktor für die Zahl der Wohnhäuser, die ein Gegner je Insel baut (KI2c: „leicht“ kleinere Städte) */
  kiHaeuser: number;
  /** Spielsekunden, bevor frühestens Piraten auftauchen (mindestens die Schonzeit des Kampfteils) */
  piratenAb: number;
  /** (KI2e) Pionier-Bremse der Gegner: Anteil der Pionierhäuser, ab dem sie keine neuen Wohnhäuser bauen, solange ihre
   *  Aufstiege gesperrt sind („erst aufsteigen, dann ausbreiten“; 1 = aus – „leicht“ breitet sich einfach aus) */
  kiBremse: number;
  /** (KI2e) Gegner planen Aufstiege geschickt: kaufen fehlende Aufstiegswaren und Baumaterial für fertige Häuser schon mit
   *  kleiner Kasse. Bei „leicht“ nicht (erst mit ihrer vollen Reserve) – dort steigen ihre Häuser langsamer auf. */
  kiGeschickt: boolean;
}

export const SCHWIERIGKEIT: Readonly<Record<Schwierigkeit, Stufenwerte>> = Object.freeze({
  leicht: {
    name: 'Leicht', text: 'Mehr Geld. Gegner nur bis Bürger, wenig Soldaten. Piraten erst nach einer Stunde.',
    startgeld: 20000, kiKasse: 0.75, belohnung: 1, kiStufe: 2, kiInseln: [1, 2], kiAngriff: 'spaet', kiTempo: [1.1, 100], kiTruppen: 0.5, kiSoeldner: 'krieg', kiDenk: 1.5, kiHaeuser: 0.6, piratenAb: 3600, kiBremse: 1, kiGeschickt: false,
  },
  normal: {
    name: 'Normal', text: 'Gegner wachsen bis zu Kaufleuten, besiedeln 2–3 Inseln, warnen vor Angriffen.',
    startgeld: 15000, kiKasse: 1, belohnung: 1, kiStufe: 3, kiInseln: [2, 3], kiAngriff: 'vorwarnung', kiTempo: [1.3, 150], kiTruppen: 1, kiSoeldner: 'eroberin', kiDenk: 1, kiHaeuser: 1, piratenAb: 1800, kiBremse: 0.4, kiGeschickt: true,
  },
  schwer: {
    name: 'Schwer', text: 'Wenig Geld, halbe Belohnung. Gegner bis Aristokraten, bis 4 Inseln, mehr Soldaten.',
    startgeld: 10000, kiKasse: 1.5, belohnung: 0.5, kiStufe: 4, kiInseln: [3, 4], kiAngriff: 'vorwarnung', kiTempo: [1.6, 250], kiTruppen: 1.4, kiSoeldner: 'eroberin', kiDenk: 0.85, kiHaeuser: 1.1, piratenAb: 1800, kiBremse: 0.3, kiGeschickt: true,
  },
});

export const STUFEN: readonly Schwierigkeit[] = ['leicht', 'normal', 'schwer'];

/** Werte zur gewählten Schwierigkeit (unbekannter Wert = normal) */
export function stufe(s: Schwierigkeit | string | undefined): Stufenwerte {
  return SCHWIERIGKEIT[(s as Schwierigkeit)] ?? SCHWIERIGKEIT.normal;
}

/** Grenzen der Computergegner in diesem Spiel (Paket KI2) */
export function kiGrenzen(g: Game): { stufe: number; inseln: [number, number]; angriff: Stufenwerte['kiAngriff']; tempo: [number, number]; truppen: number; soeldner: Stufenwerte['kiSoeldner']; denk: number; haeuser: number; bremse: number; geschickt: boolean } {
  const w = stufe(g.opts.schwierigkeit);
  return { stufe: w.kiStufe, inseln: w.kiInseln, angriff: w.kiAngriff, tempo: w.kiTempo, truppen: w.kiTruppen, soeldner: w.kiSoeldner, denk: w.kiDenk, haeuser: w.kiHaeuser, bremse: w.kiBremse, geschickt: w.kiGeschickt };
}
