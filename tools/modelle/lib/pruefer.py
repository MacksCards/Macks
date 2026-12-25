"""Prüfer: liest das fertige GLB (ohne Blender) und misst, ob es die Vorgaben einhält – auch, ob die Füße rutschen.

Aufruf allein: python tools/modelle/lib/pruefer.py public/models/figuren/<id>.glb
"""
import io
import json
import os
import sys
import numpy as np

GRENZEN = dict(dreiecke=6000, fern=1200, knochen=32, gewichte=4, bild=1024, rutschen=0.01, zucken=55)
ART = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
ANZ = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)


class Glb:
    def __init__(self, pfad):
        import struct
        d = open(pfad, 'rb').read()
        n = struct.unpack('<I', d[12:16])[0]
        self.j, self.b = json.loads(d[20:20 + n]), d[28 + n:]
        self.groesse = len(d)

    def feld(self, i):
        a = self.j['accessors'][i]
        v = self.j['bufferViews'][a['bufferView']]
        t, k = ART[a['componentType']], ANZ[a['type']]
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        st = v.get('byteStride')
        if st and st != k * t().itemsize:
            r = np.stack([np.frombuffer(self.b, t, k, o + q * st) for q in range(a['count'])])
        else:
            r = np.frombuffer(self.b, t, a['count'] * k, o).reshape(-1, k)
        if a.get('normalized'):
            r = np.maximum(r.astype(np.float64) / np.iinfo(t).max, -1)
        return r

    def bild(self, i):
        from PIL import Image
        v = self.j['bufferViews'][self.j['images'][i]['bufferView']]
        o = v.get('byteOffset', 0)
        return Image.open(io.BytesIO(self.b[o:o + v['byteLength']]))


def _q(q):
    x, y, z, w = (q / np.linalg.norm(q)).tolist()
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _slerp(a, b, t):
    c = a @ b
    if c < 0:
        b, c = -b, -c
    if c > 0.99999:
        q = a + (b - a) * t
        return q / np.linalg.norm(q)
    w = np.arccos(min(c, 1))
    return (np.sin((1 - t) * w) * a + np.sin(t * w) * b) / np.sin(w)


class Figur:
    """Netz mit Skelett aus dem GLB; punkte(clip, t) rechnet die Lage aller Punkte zu einer Zeit."""

    def __init__(self, pfad):
        g = self.g = Glb(pfad)
        j = g.j
        self.kn = j['nodes']
        self.eltern = {c: i for i, n in enumerate(self.kn) for c in n.get('children', [])}
        self.P, self.J, self.W, self.F, self.farbe = [], [], [], [], []
        o = 0
        starr = {n['mesh'] for n in j['nodes'] if 'mesh' in n and 'skin' not in n} if j.get('skins') else set()
        self.starr = starr
        for i_, m in enumerate(j['meshes']):
            if i_ in starr:   # eigener Netzknoten an einem Knochen (Axt, Last) – unten
                continue
            for p in m['primitives']:
                a = p['attributes']
                P = g.feld(a['POSITION']).astype(float)
                self.P.append(P)
                self.F.append(g.feld(p['indices']).reshape(-1, 3).astype(int) + o)
                if 'JOINTS_0' in a:
                    self.J.append(g.feld(a['JOINTS_0']).astype(int))
                    self.W.append(g.feld(a['WEIGHTS_0']).astype(float))
                if 'COLOR_0' in a:
                    self.farbe.append(g.feld(a['COLOR_0']))
                self.mehr = [k for k in a if k in ('JOINTS_1', 'WEIGHTS_1')]
                o += len(P)
        self.haut = bool(self.J)
        self._starre_teile(j, g)
        self.P, self.F = np.concatenate(self.P), np.concatenate(self.F)
        if self.haut:
            self.J, self.W = np.concatenate(self.J), np.concatenate(self.W)
            s = j['skins'][0]
            self.gelenke = s['joints']
            self.inv = g.feld(s['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
        self.clips = {}
        for a in j.get('animations', []):
            sp = {}
            for c in a['channels']:
                q = a['samplers'][c['sampler']]
                sp[(c['target']['node'], c['target']['path'])] = (g.feld(q['input']).ravel().astype(float), g.feld(q['output']).astype(float))
            self.clips[a['name']] = sp

    def _starre_teile(self, j, g):
        """Teile, die als eigener Knoten an einem Knochen hängen, wie Punkte mit vollem Gewicht auf diesem Knochen behandeln."""
        self.extra = []
        for i, n in enumerate(self.kn):
            if n.get('mesh') not in self.starr:
                continue
            gel = j['skins'][0]['joints']
            k = self.eltern[i]
            M = np.eye(4)
            M[:3, :3] = _q(np.array(n.get('rotation', [0, 0, 0, 1]), float)) * np.array(n.get('scale', [1, 1, 1]), float)
            M[:3, 3] = n.get('translation', [0, 0, 0])
            inv = g.feld(j['skins'][0]['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
            M = np.linalg.inv(inv[gel.index(k)]) @ M
            for p in j['meshes'][n['mesh']]['primitives']:
                P = g.feld(p['attributes']['POSITION']).astype(float) @ M[:3, :3].T + M[:3, 3]
                o = sum(len(q) for q in self.P)
                F = g.feld(p['indices']).reshape(-1, 3).astype(int) + o
                self.P.append(P)
                self.F.append(F)
                b = self.J[0].shape[1]
                self.J.append(np.full((len(P), b), gel.index(k)))
                self.W.append(np.tile(np.eye(b)[:1], (len(P), 1)))
                self.extra.append((n.get('name', '?'), len(F), self.kn[k].get('name', '?')))
        self.anzahl_haupt = len(self.P) and sum(len(q) for q in self.P) - sum(len(self.P[-1 - i]) for i in range(len(self.extra)))

    def dauer(self, clip):
        return max(t[-1] for t, _ in self.clips[clip].values())

    def _welt(self, clip, t):
        M = {}

        def lokal(i):
            n = self.kn[i]
            if 'matrix' in n:
                return np.array(n['matrix'], float).reshape(4, 4).T
            w = dict(translation=np.array(n.get('translation', [0, 0, 0]), float), rotation=np.array(n.get('rotation', [0, 0, 0, 1]), float), scale=np.array(n.get('scale', [1, 1, 1]), float))
            for k in w:
                s = self.clips[clip].get((i, k)) if clip else None
                if s:
                    x, y = s
                    b = int(np.clip(np.searchsorted(x, t, 'right') - 1, 0, len(x) - 1))
                    e = min(b + 1, len(x) - 1)
                    f = 0 if e == b else np.clip((t - x[b]) / (x[e] - x[b]), 0, 1)
                    w[k] = _slerp(y[b], y[e], f) if k == 'rotation' else y[b] + (y[e] - y[b]) * f
            m = np.eye(4)
            m[:3, :3] = _q(w['rotation']) * w['scale']
            m[:3, 3] = w['translation']
            return m

        def welt(i):
            if i not in M:
                M[i] = welt(self.eltern[i]) @ lokal(i) if i in self.eltern else lokal(i)
            return M[i]
        return np.array([welt(k) for k in self.gelenke])

    def punkte(self, clip=None, t=0.0, nur=None):
        P, J, W = (self.P, self.J, self.W) if nur is None else (self.P[nur], self.J[nur], self.W[nur])
        A = (self._welt(clip, t) @ self.inv)[:, :3]
        h = np.c_[P, np.ones(len(P))]
        return np.einsum('ij,ijkl,il->ik', W, A[J], h)


def fusspruefung(f, clip, weg, dauer, schleife=True, nah=0.004, hz=120, sohle=0.02, rollt=False):
    """Rutschen, Einsinken, Schweben. Der Boden läuft mit weg/dauer nach hinten (−z); ein Punkt, der den Boden berührt
    (tiefer als „nah“), muss mitlaufen. Gemessen wird die Abweichung je Berührung vom Aufsetzen bis zum Abheben."""
    n = max(8, int(round(dauer * hz)))
    zeit = np.arange(n + (0 if schleife else 1)) * dauer / n
    unten = (f.P[:f.anzahl_haupt] if f.extra else f.P)[:, 1].min()     # eigene Knoten (Netz, Leine) dürfen tiefer hängen als die Füße
    kand = np.nonzero(f.P[:, 1] < unten + (9 if rollt else sohle))[0]      # Räder: jeder Punkt kommt einmal unten an
    kand = kand[kand < f.anzahl_haupt] if f.extra else kand
    X = np.stack([f.punkte(clip, t, kand) for t in zeit])  # Zeit × Punkte × 3
    tief = X[:, :, 1].min(1)
    lauf = weg * (zeit / dauer)
    Z = X[:, :, 2] + lauf[:, None]  # im Boden gesehen: soll beim Berühren stehen
    B = X[:, :, 1] < nah
    N = len(zeit)
    schlimm, wo, lang = 0.0, None, []
    for p in range(len(kand)):
        b = B[:, p]
        if not b.any():
            continue
        if schleife and not b.all():
            s = int(np.argmin(b))
            ord_ = (np.arange(N) + s) % N
            z = np.where(ord_ < s, Z[ord_, p] + weg, Z[ord_, p])
        else:
            ord_ = np.arange(N)
            z = Z[:, p]
        x, bb = X[ord_, p, 0], b[ord_]
        i = 0
        while i < N:
            if bb[i]:
                k = i
                while k + 1 < N and bb[k + 1]:
                    k += 1
                if k - i >= 3:
                    d = np.hypot(np.ptp(z[i:k + 1]), np.ptp(x[i:k + 1]))
                    lang.append(d)
                    if d > schlimm:
                        schlimm, wo = d, (round(float(zeit[ord_[i]]), 3), round(float(zeit[ord_[k]]), 3), f.P[kand[p]].round(3).tolist())
                i = k + 1
            else:
                i += 1
    return dict(rutschen=float(schlimm), rutschen_mittel=float(np.mean(lang)) if lang else 0.0, wo=wo, einsinken=float(-min(tief.min(), 0)), schweben=float(max(tief.max(), 0)), beruehrungen=len(lang))


def zucken(f, clip):
    """Größte Drehung eines Knochens von einem Bild (1/30 s) zum nächsten, in Grad. Umklappende Beine fallen so auf."""
    n = max(2, int(round(f.dauer(clip) * 30)))
    W = np.stack([f._welt(clip, f.dauer(clip) * i / n)[:, :3, :3] for i in range(n + 1)])
    W = W / np.linalg.norm(W, axis=2, keepdims=True)
    c = (np.einsum('tkij,tkij->tk', W[1:], W[:-1]) - 1) / 2
    g = np.degrees(np.arccos(np.clip(c, -1, 1)))
    t, k = np.unravel_index(np.argmax(g), g.shape)
    return float(g[t, k]), f.g.j['nodes'][f.gelenke[k]].get('name', '?'), round(t / 30, 2)


def pruefe(pfad, grenze_dreiecke=None, still=False):
    """Alles prüfen. Liefert (in Ordnung?, Bericht als Text)."""
    fern = pfad.endswith('-fern.glb')
    f = Figur(pfad)
    j = f.g.j
    aus, ok = [], True

    def zeile(gut, text):
        nonlocal ok
        ok &= bool(gut)
        aus.append(('ok     ' if gut else 'FEHLER ') + text)
    mpfad = pfad.replace('-fern.glb', '.glb')[:-4] + '.json'
    meta = json.load(open(mpfad)) if os.path.exists(mpfad) else {}
    g = grenze_dreiecke or (GRENZEN['fern'] if fern else meta.get('grenze_dreiecke', GRENZEN['dreiecke']))
    lad = [z for n, z, _ in f.extra if n in meta.get('ladung', [])]     # von mehreren Ladungen ist immer nur eine zu sehen
    zu = len(f.F) - (sum(lad) - max(lad) if len(lad) > 1 else 0)
    zeile(zu <= g, f'{zu} Dreiecke (höchstens {g}), {len(f.P)} Punkte' + (f' – mit der größten Ladung, alle zusammen {len(f.F)}' if zu != len(f.F) else ''))
    zeile(len(j.get('materials', [])) == 1 and sum(len(m['primitives']) for m in j['meshes']) - len(f.extra) == 1, f"{len(j.get('materials', []))} Material, {sum(len(m['primitives']) for m in j['meshes'])} Netz-Teil (Ziel 1 und 1)")
    bilder = [(j['images'][i].get('mimeType'), f.g.bild(i).size, j['bufferViews'][j['images'][i]['bufferView']]['byteLength']) for i in range(len(j.get('images', [])))]
    zeile(all(b[0] == 'image/webp' and max(b[1]) <= GRENZEN['bild'] for b in bilder), 'Bilder: ' + ', '.join(f'{b[1][0]}×{b[1][1]} {b[2] / 1024:.0f} KB' for b in bilder))
    if f.extra:
        zeile(all(n in meta.get('teile', {}) for n, _, _ in f.extra), 'Eigene Knoten: ' + ', '.join(f'„{n}“ an {k} ({z} Dreiecke)' for n, z, k in f.extra))
    zeile(True, f'Datei {f.g.groesse / 1024:.0f} KB')
    H_ = f.P[:f.anzahl_haupt] if f.extra else f.P
    lo, hi = H_.min(0), H_.max(0)
    zeile(abs(lo[1]) < 0.01, f'Maße: Höhe {hi[1] - lo[1]:.3f}, Unterkante {lo[1]:.4f}, Breite {hi[0] - lo[0]:.3f}, Tiefe {hi[2] - lo[2]:.3f}')
    if f.haut:
        n = len(f.gelenke)
        zeile(n <= GRENZEN['knochen'] and len(j['skins']) == 1, f'{n} Knochen (höchstens {GRENZEN["knochen"]}), {len(j["skins"])} Haut')
        s = f.W.sum(1)
        zeile(not f.mehr and np.abs(s - 1).max() < 0.01, f'höchstens {int((f.W > 0).sum(1).max())} Gewichte je Punkt, Summe {s.min():.3f}–{s.max():.3f}')
        ruhe = f.punkte()
        zeile(np.abs(ruhe - f.P).max() < 1e-3, f'Ruhelage stimmt (Abweichung {np.abs(ruhe - f.P).max():.5f})')
    if f.farbe:
        c = np.concatenate(f.farbe)[:, 0].astype(float)
        zeile(True, f'Besitzerfarbe (COLOR_0): {(c > c.max() * 0.5).mean() * 100:.0f} % der Punkte')
    mb = {b['name']: b for b in meta.get('bewegungen', [])}
    if fern:
        zeile(not f.clips, 'Fern-Fassung ohne eigene Bewegungen (nutzt die der Nah-Fassung)') if not f.clips else None
    elif set(mb) != set(f.clips):
        zeile(False, f'Bewegungen im GLB {sorted(f.clips)} ≠ Meta-Datei {sorted(mb)}')
    for k in f.clips:
        b = mb.get(k, {})
        d = f.dauer(k)
        zeile(abs(d - b.get('dauer', d)) < 0.002, f'Bewegung „{k}“: {d:.3f} s, Weg {b.get("weg", 0)}')
        if b.get('schleife', True):
            a, e = f.punkte(k, 0), f.punkte(k, d)
            zeile(np.abs(a - e).max() < 2e-3, f'   nahtlos (Sprung {np.abs(a - e).max():.5f})')
        z, wer, wann = zucken(f, k)
        zeile(z < GRENZEN['zucken'], f'   kein Umklappen (schnellste Drehung {z:.0f}° je Bild: {wer} bei {wann} s)')
        m = fusspruefung(f, k, b.get('weg', 0.0), d, b.get('schleife', True), rollt=b.get('rollt', False))
        h = meta.get('hoehe', hi[1] - lo[1])
        boden = not b.get('luft', False)
        hoch = 0.07 if b.get('schwebephase') else 0.01   # Trab und Galopp: kurz sind alle Hufe in der Luft
        zeile(m['rutschen'] < GRENZEN['rutschen'] * h or not boden, f'   Fuß-Rutschen höchstens {m["rutschen"] / h * 100:.2f} % (Mittel {m["rutschen_mittel"] / h * 100:.2f} %) der Körpergröße, bei {m["wo"]}')
        zeile((m['einsinken'] < 0.01 * h and m['schweben'] < hoch * h) or not boden, f'   Einsinken {m["einsinken"] / h * 100:.2f} %, Schweben {m["schweben"] / h * 100:.2f} %')
    t = f'{os.path.basename(pfad)}: ' + ('ALLES IN ORDNUNG' if ok else 'NICHT IN ORDNUNG') + '\n  ' + '\n  '.join(aus)
    if not still:
        print(t, flush=True)
    return ok, t


if __name__ == '__main__':
    gut = [pruefe(p)[0] for p in sys.argv[1:]]
    sys.exit(0 if all(gut) else 1)
