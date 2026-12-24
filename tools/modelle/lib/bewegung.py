"""Bewegungen: Schlüsselposen, weich verbunden, mit Fuß-Lösung; am Ende je Bild (30/s) fest eingebacken.

Drehungen in Grad als (nicken, drehen, neigen), in den Achsen der ganzen Figur (nicht des Knochens):
  nicken  + = oberes Ende nach vorn kippen (Rumpf beugt sich vor). Bei hängenden Gliedern (Arm, Bein) heißt + nach HINTEN.
  drehen  + = zu seiner linken Seite drehen
  neigen  + = oberes Ende zu seiner linken Seite kippen (hängender linker Arm: − = vom Körper weg)
Verschiebungen (x, y, z) in Modelleinheiten: x links, y hinten (vorn = −y), z oben.
phase = 0..1 über die ganze Dauer.
"""
import bpy
import numpy as np
from mathutils import Matrix


def dreh(n=0.0, d=0.0, g=0.0):
    a, b, c = np.radians([n, d, g])
    Rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Rz = np.array([[np.cos(b), -np.sin(b), 0], [np.sin(b), np.cos(b), 0], [0, 0, 1]])
    Ry = np.array([[np.cos(c), 0, np.sin(c)], [0, 1, 0], [-np.sin(c), 0, np.cos(c)]])
    return Rz @ Rx @ Ry


def gegen(w):
    """Winkel für die andere Körperseite spiegeln."""
    return (w[0], -w[1], -w[2])


class Rig:
    """Skelett in Zahlen: Ruhelage, Eltern; rechnet Posen ohne Blender (schnell)."""

    def __init__(self, skelett):
        self.ob = skelett
        self.namen = [b.name for b in skelett.data.bones]
        self.nr = {n: i for i, n in enumerate(self.namen)}
        self.eltern = [self.nr[b.parent.name] if b.parent else -1 for b in skelett.data.bones]
        self.kopf = np.array([b.head_local[:] for b in skelett.data.bones])
        self.ruhe = np.array([np.array(b.matrix_local.to_3x3()) for b in skelett.data.bones])
        self.reihe = sorted(range(len(self.namen)), key=self._tiefe)

    def _tiefe(self, i):
        t = 0
        while self.eltern[i] >= 0:
            i, t = self.eltern[i], t + 1
        return t

    def rechne(self, R, t):
        """R: Drehung je Knochen (gegen die Eltern, Figur-Achsen), t: Verschiebung je Knochen → (D, H) absolut."""
        D, H = np.empty_like(self.ruhe), np.empty_like(self.kopf)
        for i in self.reihe:
            e = self.eltern[i]
            if e < 0:
                D[i], H[i] = R[i], self.kopf[i] + t[i]
            else:
                D[i] = D[e] @ R[i]
                H[i] = H[e] + D[e] @ (self.kopf[i] - self.kopf[e] + t[i])
        return D, H

    def punkt(self, D, H, knochen, p):
        """Wohin wandert ein Punkt p (Ruhelage), der fest am Knochen hängt?"""
        i = self.nr[knochen]
        return H[i] + D[i] @ (np.asarray(p, float) - self.kopf[i])


def zweigelenk(A, C, l1, l2, pol):
    """Mittelpunkt (Knie/Ellenbogen) zwischen A und C, gebeugt in Richtung pol. Zu weit weg → gestreckt."""
    v = C - A
    d = np.linalg.norm(v)
    u = v / max(d, 1e-9)
    d = np.clip(d, abs(l1 - l2) + 1e-5, (l1 + l2) * 0.99995)
    x = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = np.sqrt(max(l1 * l1 - x * x, 0))
    p = pol - u * (pol @ u)
    p /= max(np.linalg.norm(p), 1e-9)
    return A + u * x + p * h, A + u * d


def _rahmen(a, n):
    """Achsen eines Gliedes: entlang a, dazu die Achse n, um die Knie oder Ellenbogen knickt. (Die Knickachse und nicht die
    Zeigerichtung nehmen: sonst klappt ein stark angewinkeltes Bein plötzlich um.)"""
    a = a / np.linalg.norm(a)
    n = n - a * (n @ a)
    n /= max(np.linalg.norm(n), 1e-9)
    return np.stack([a, n, np.cross(a, n)], 1)


def verlauf(schluessel, schleife=True, weich=True):
    """Funktion phase → Wert, glatt durch die Schlüssel {phase: wert}. In Schleifen ohne Sprung am Ende.
    weich=False: kein Überschwingen (Schläge, Anhalten)."""
    from scipy.interpolate import CubicSpline, PchipInterpolator
    ph = sorted(schluessel)
    W = np.array([np.atleast_1d(np.asarray(schluessel[p], float)) for p in ph])
    if len(ph) == 1:
        return lambda x: W[0]
    x = np.array(ph, float)
    if schleife:
        if weich:
            s = CubicSpline(np.r_[x, x[0] + 1], np.vstack([W, W[:1]]), bc_type='periodic')
        else:
            k = PchipInterpolator(np.r_[x - 1, x, x + 1], np.vstack([W, W, W]))
            return lambda q: k(q % 1.0)
        return lambda q: s((q - x[0]) % 1.0 + x[0])
    if weich:
        s = CubicSpline(x, W, bc_type='clamped')
    else:
        s = PchipInterpolator(x, W)
    return lambda q: s(np.clip(q, x[0], x[-1]))


class Bewegung:
    def __init__(self, rig, name, dauer, weg=0.0, schleife=True, weich=True, **extra):
        self.rig, self.name, self.schleife, self.weich, self.weg = rig, name, schleife, weich, weg
        self.bilder = max(2, round(dauer * 30))
        self.dauer = self.bilder / 30
        self.extra = extra  # landet in der Meta-Datei (z. B. treffer=0.45)
        self.dreh_k, self.lage_k = {}, {}
        self.fuesse, self.haende, self.zusatz = [], [], []
        self.dehnung = 0.985  # so weit darf sich ein Bein höchstens strecken
        self.absenken = True

    def pose(self, phase, lage=None, beide=None, **knochen):
        """Schlüsselpose: knochen=(nicken, drehen, neigen). beide={'oberarm': (…)} setzt links so und rechts gespiegelt.
        lage={'huefte': (x, y, z)} verschiebt Knochen. Nur genannte Knochen bekommen hier einen Schlüssel."""
        for k, w in (beide or {}).items():
            knochen.setdefault(k + '_l', w)
            knochen.setdefault(k + '_r', gegen(w))
        for k, w in knochen.items():
            if k not in self.rig.nr:
                raise KeyError(f'Knochen {k} gibt es nicht')
            self.dreh_k.setdefault(k, {})[phase] = w
        for k, w in (lage or {}).items():
            self.lage_k.setdefault(k, {})[phase] = w
        return self

    def halbschritt(self, phase, lage=None, **knochen):
        """Pose und ihr Spiegelbild eine halbe Schleife später (Gehen: links wie rechts)."""
        self.pose(phase, lage, **knochen)

        def um(k):
            return k[:-2] + ('_r' if k.endswith('_l') else '_l') if k[-2:] in ('_l', '_r') else k
        self.pose((phase + 0.5) % 1, {k: (-v[0], v[1], v[2]) for k, v in (lage or {}).items()} or None, **{um(k): gegen(v) for k, v in knochen.items()})
        return self

    def fuss(self, oben, unten, rest, bahn, pol=(0, -1, 0)):
        """Bein lösen: oben/unten = die zwei Knochen, die sich anpassen; rest = Knochen danach bis zum Boden.
        bahn(phase) → (Drehungen {rest-Knochen: 3×3 absolut}, Knochen, Punkt in Ruhelage, Zielpunkt)."""
        self.fuesse.append((oben, unten, list(rest), bahn, np.asarray(pol, float)))
        return self

    def hand(self, seite, ziel, pol=(0.3, 1, -0.4), dreh_hand=None, an=None):
        """Hand (Griffpunkt) an einen Ort führen. ziel: Punkt oder Funktion(phase) → Punkt; an: Knochen, an dem das Ziel
        klebt (z. B. 'werkzeug_r': linke Hand hält denselben Stiel; ziel dann in Ruhelage dieses Knochens).
        pol: wohin der Ellenbogen zeigt; dreh_hand: Drehung der Hand (n, d, g) gegen den Unterarm lassen → None."""
        self.haende.append((seite, ziel, np.asarray(pol, float) * [1 if seite == 'l' else -1, 1, 1], dreh_hand, an))
        return self

    # --- rechnen ---
    def _roh(self, ph):
        r = self.rig
        R = np.tile(np.eye(3), (len(r.namen), 1, 1))
        t = np.zeros((len(r.namen), 3))
        for k, f in self._fd.items():
            R[r.nr[k]] = dreh(*f(ph))
        for k, f in self._fl.items():
            t[r.nr[k]] = f(ph)
        for z in self.zusatz:
            z(ph, R, t)
        return R, t

    def _bein(self, ph, D, H, f):
        """Zielpunkt des Knöchels aus der Bahn: von der Sohle rückwärts die festen Knochen hoch."""
        r = self.rig
        oben, unten, rest, bahn, pol = f
        dreh_abs, kn, p, ziel = bahn(ph)
        i = r.nr[kn]
        kopf = np.asarray(ziel) - dreh_abs[kn] @ (np.asarray(p) - r.kopf[i])
        while i != r.nr[rest[0]]:
            e = r.eltern[i]
            kopf = kopf - dreh_abs[r.namen[e]] @ (r.kopf[i] - r.kopf[e])
            i = e
        return dreh_abs, kopf

    def rechne(self):
        """Alle Bilder ausrechnen: Liste (R, t)."""
        r = self.rig
        self._fd = {k: verlauf(v, self.schleife, self.weich) for k, v in self.dreh_k.items()}
        self._fl = {k: verlauf(v, self.schleife, self.weich) for k, v in self.lage_k.items()}
        n = self.bilder
        phasen = np.arange(n + 1) / n
        roh = [self._roh(p) for p in phasen]
        ih = r.nr.get('huefte', r.reihe[0])
        if self.fuesse and self.absenken:
            # Becken so weit senken, dass jedes Bein seinen Fuß erreicht (sonst würde der Fuß abheben)
            runter = np.zeros(n + 1)
            for j, p in enumerate(phasen):
                R, t = roh[j]
                D, H = r.rechne(R, t)
                for f in self.fuesse:
                    o, u = r.nr[f[0]], r.nr[f[1]]
                    _, kn = self._bein(p, D, H, f)
                    l = np.linalg.norm(r.kopf[u] - r.kopf[o]) + np.linalg.norm(r.kopf[r.nr[f[2][0]]] - r.kopf[u])
                    d = H[o] - kn
                    q = np.hypot(d[0], d[1])
                    hoch = np.sqrt(max((l * self.dehnung) ** 2 - q * q, 0))
                    runter[j] = max(runter[j], d[2] - hoch)
            self.abgesenkt = float(runter.max())
            if self.abgesenkt > 0:
                g = runter.copy()
                k = np.array([1, 4, 6, 4, 1]) / 16
                for _ in range(8 if self.schleife else 3):
                    q = g[:-1] if self.schleife else np.r_[g[0], g[0], g, g[-1], g[-1]]
                    g2 = sum(w * np.roll(q, s) for w, s in zip(k, range(-2, 3))) if self.schleife else np.convolve(q, k, 'valid')
                    g = np.maximum(np.r_[g2, g2[0]] if self.schleife else g2, runter)
                for j in range(n + 1):
                    roh[j][1][ih] += [0, 0, -g[j]]
        aus = []
        for j, p in enumerate(phasen):
            R, t = roh[j]
            D, H = r.rechne(R, t)
            for f in self.fuesse:
                self._loese_bein(p, R, D, H, f)
            D, H = r.rechne(R, t)
            for h in self.haende:
                self._loese_arm(p, R, D, H, h)
                D, H = r.rechne(R, t)
            aus.append((R, t))
        if self.schleife:
            aus[-1] = aus[0]
        return aus

    def _setze(self, R, D, i, soll):
        e = self.rig.eltern[i]
        R[i] = D[e].T @ soll
        D[i] = soll

    def _loese_bein(self, ph, R, D, H, f):
        r = self.rig
        oben, unten, rest, _, pol = f
        o, u, k = r.nr[oben], r.nr[unten], r.nr[rest[0]]
        dreh_abs, kn = self._bein(ph, D, H, f)
        a0, b0 = r.kopf[u] - r.kopf[o], r.kopf[k] - r.kopf[u]
        p = D[r.eltern[o]] @ pol  # Knie zeigt dorthin, wohin das Becken zeigt
        M, C = zweigelenk(H[o], kn, np.linalg.norm(a0), np.linalg.norm(b0), p)
        self.fehler = max(getattr(self, 'fehler', 0), float(np.linalg.norm(C - kn)))
        n, n0 = np.cross(C - H[o], p), np.cross(a0 + b0, pol)
        self._setze(R, D, o, _rahmen(M - H[o], n) @ _rahmen(a0, n0).T)
        self._setze(R, D, u, _rahmen(C - M, n) @ _rahmen(b0, n0).T)
        for x in rest:
            self._setze(R, D, r.nr[x], dreh_abs[x])

    def _loese_arm(self, ph, R, D, H, h):
        r = self.rig
        seite, ziel, pol, dh, an = h
        o, u, k = r.nr[f'oberarm_{seite}'], r.nr[f'unterarm_{seite}'], r.nr[f'hand_{seite}']
        z = ziel(ph) if callable(ziel) else ziel
        z = np.asarray(z, float)
        if an:
            z = r.punkt(D, H, an, z)
        a0, b0 = r.kopf[u] - r.kopf[o], r.kopf[k] - r.kopf[u]
        bo = r.ob.data.bones[f'hand_{seite}']
        griff = (np.array(bo.tail_local) - np.array(bo.head_local)) * 0.7  # Handfläche statt Gelenk soll am Ziel liegen
        if dh is not None:
            R[k] = dreh(*(dh(ph) if callable(dh) else dh))
        p = D[r.nr['brust']] @ pol
        lin = (a0 + b0) / np.linalg.norm(a0 + b0)
        p0 = a0 - lin * (a0 @ lin)  # wohin der Ellenbogen in Ruhelage zeigt
        if np.linalg.norm(p0) < 1e-4:
            p0 = pol
        kn = z - (z - H[o]) / max(np.linalg.norm(z - H[o]), 1e-6) * np.linalg.norm(griff)
        for _ in range(25):  # Handgelenk schrittweise so legen, dass der Griff genau trifft
            M, C = zweigelenk(H[o], kn, np.linalg.norm(a0), np.linalg.norm(b0), p)
            n, n0 = np.cross(C - H[o], p), np.cross(a0 + b0, p0)
            self._setze(R, D, o, _rahmen(M - H[o], n) @ _rahmen(a0, n0).T)
            self._setze(R, D, u, _rahmen(C - M, n) @ _rahmen(b0, n0).T)
            daneben = z - (C + D[u] @ R[k] @ griff)
            if np.linalg.norm(daneben) < 1e-4:
                break
            kn = C + daneben
        self.handfehler = max(getattr(self, 'handfehler', 0), float(np.linalg.norm(daneben)))  # > 0: Ziel außer Reichweite

    def backen(self):
        """Als Blender-Aktion festschreiben (je Bild ein Schlüssel, Drehungen als Quaternion)."""
        r = self.rig
        bild = self.rechne()
        ob = r.ob
        if not ob.animation_data:
            ob.animation_data_create()
        alt = bpy.data.actions.get(self.name)
        if alt:
            bpy.data.actions.remove(alt)
        akt = bpy.data.actions.new(self.name)
        akt.use_fake_user = True
        ob.animation_data.action = akt
        letzt = {}
        bewegt = {i for i in range(len(r.namen)) if any(np.abs(b[1][i]).max() > 1e-7 for b in bild)}
        for j, (R, t) in enumerate(bild):
            for i, n in enumerate(r.namen):
                pb = ob.pose.bones[n]
                q = Matrix((r.ruhe[i].T @ R[i] @ r.ruhe[i]).tolist()).to_quaternion()
                if n in letzt and q.dot(letzt[n]) < 0:
                    q.negate()
                letzt[n] = q
                pb.rotation_quaternion = q
                pb.keyframe_insert('rotation_quaternion', frame=j)
                if i in bewegt:
                    pb.location = tuple(r.ruhe[i].T @ t[i])
                    pb.keyframe_insert('location', frame=j)
        ob.animation_data.action = None
        for pb in ob.pose.bones:
            pb.matrix_basis.identity()
        self.aktion = akt
        return akt


# --- Fußbahnen ---
def sohle_messen(ob, rig, seite, knochen=('fuss', 'zehen')):
    """Ferse, Ballen und Spitze der Sohle aus dem Netz lesen (Punkte in Ruhelage, auf Höhe des tiefsten Punkts)."""
    from . import szene
    P = szene.punkte(ob)
    gr = [ob.vertex_groups[f'{k}_{seite}'].index for k in knochen if f'{k}_{seite}' in ob.vertex_groups]
    da = np.array([sum(g.weight for g in v.groups if g.group in gr) > 0.5 for v in ob.data.vertices])
    F = P[da]
    boden = F[F[:, 2] < F[:, 2].min() + 0.006]
    x = boden[:, 0].mean()
    z = F[:, 2].min()
    zeh = rig.kopf[rig.nr[f'zehen_{seite}']]
    return dict(ferse=np.array([x, boden[:, 1].max(), z]), spitze=np.array([x, boden[:, 1].min(), z]), ballen=np.array([x, zeh[1], z]))


def gehbahn(rig, seite, weg, sohle, beginn=0.0, stand=0.60, auftritt=-18, abdruck=52, hub=0.05, mitte=0.0, spur=None, aussen=5, voll=0.16, hebt=0.52, zehen_max=38):
    """Schritt eines Schuhs mit Abrollen: Ferse setzt auf → Sohle liegt → Ferse hebt, Zehen liegen noch → Spitze löst sich.
    weg = Strecke je Schleife; beginn = Phase des Fersenauftritts; stand = Anteil am Boden;
    mitte = Lage der Schrittmitte (− = weiter vorn); spur = halbe Spurbreite (None = wie in Ruhelage), aussen = Grad nach außen."""
    fu, ze = f'fuss_{seite}', f'zehen_{seite}'
    s = 1 if seite == 'l' else -1
    dx = 0.0 if spur is None else s * spur - sohle['ballen'][0]
    Z = dreh(0, s * aussen, 0)
    kn = rig.kopf[rig.nr[ze]]
    lage_mitte = np.array([dx, mitte - (sohle['ferse'][1] + sohle['spitze'][1]) / 2 + 0.0, -sohle['ferse'][2]])
    # Kippwinkel der Sohle über die Standzeit u (0..1)
    from scipy.interpolate import PchipInterpolator
    kipp = PchipInterpolator([0, voll * 0.5, voll, hebt, (hebt + 1) / 2, 1], [auftritt, auftritt * 0.42, 0, 0, abdruck * 0.36, abdruck])

    def stehen(u):
        """Lage beim Stehen (u = 0..1 der Standzeit), noch ohne Bodenlauf: Drehung Fuß, Zehen, fester Punkt."""
        w = float(kipp(u))
        if w <= 0:
            return Z @ dreh(w), Z @ dreh(w), fu, sohle['ferse']
        if w <= zehen_max:
            return Z @ dreh(w), Z.copy(), ze, kn
        return Z @ dreh(w), Z @ dreh(w - zehen_max), ze, sohle['spitze']

    def boden(p):
        return Z @ (p - sohle['ballen']) + sohle['ballen'] + lage_mitte

    def absolut(u):
        """Fußgelenk (Kopf des Fußknochens) beim Stehen."""
        Df, Dz, k, p = stehen(u)
        lauf = np.array([0, weg * stand * (u - 0.5), 0])
        ziel = boden(p) + lauf
        if k == fu:
            return Df, Dz, ziel - Df @ (p - rig.kopf[rig.nr[fu]])
        zk = ziel - Dz @ (p - kn)
        return Df, Dz, zk - Df @ (kn - rig.kopf[rig.nr[fu]])

    h = 1e-3
    P0, P1 = absolut(1.0)[2], absolut(0.0)[2]
    sw = 1 - stand
    v0 = (absolut(1.0)[2] - absolut(1 - h)[2]) / h / stand * sw
    v1 = (absolut(h)[2] - absolut(0.0)[2]) / h / stand * sw
    v0 = np.array([v0[0], v0[1] * 0.6, max(v0[2], 0.0)])
    v1 = np.array([v1[0], v1[1], min(v1[2], 0.0) * 0.6])  # beim Aufsetzen läuft der Fuß schon mit dem Boden mit
    winkel = PchipInterpolator([0, 0.18, 0.55, 0.85, 1], [abdruck, abdruck * 0.8, 2, auftritt * 0.9, auftritt])
    zeh = PchipInterpolator([0, 0.3, 1], [max(abdruck - zehen_max, 0) - abdruck, -6, 0])

    def schwingen(u):
        a, b, c, d = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2
        q = a * P0 + b * v0 + c * P1 + d * v1
        q = q + np.array([0, 0, hub * np.sin(np.pi * u) ** 2 * (1 - 0.35 * u)])
        Df = Z @ dreh(float(winkel(u)))
        Dz = Df @ dreh(float(zeh(u)))
        # Sohle bleibt in der Luft über dem Boden
        tief = min((q + Df @ (sohle[k] - rig.kopf[rig.nr[fu]]))[2] for k in ('ferse', 'ballen'))
        zk = q + Df @ (kn - rig.kopf[rig.nr[fu]])
        tief = min(tief, (zk + Dz @ (sohle['spitze'] - kn))[2])
        frei = 0.012 * np.sin(np.pi * u)
        if tief < frei:
            q = q + np.array([0, 0, frei - tief])
        return Df, Dz, q

    def bahn(ph):
        x = (ph - beginn) % 1.0
        Df, Dz, q = absolut(x / stand) if x < stand else schwingen((x - stand) / sw)
        return {fu: Df, ze: Dz}, fu, rig.kopf[rig.nr[fu]], q
    bahn.stand = (beginn, stand)
    return bahn


def standbahn(rig, seite, dx=0.0, dy=0.0, aussen=8, hebe=None):
    """Fuß bleibt stehen (Ruhe, Arbeiten). dx/dy verschieben den Stand; hebe(phase) → (Ferse anheben in Grad)."""
    fu, ze = f'fuss_{seite}', f'zehen_{seite}'
    s = 1 if seite == 'l' else -1
    Z = dreh(0, s * aussen, 0)
    kn = rig.kopf[rig.nr[ze]]
    ziel = kn + [s * dx, dy, 0]

    def bahn(ph):
        w = float(hebe(ph)) if hebe else 0.0
        return {fu: Z @ dreh(w), ze: Z}, ze, kn, ziel
    return bahn


def trittbahn(rig, rest, sohlpunkt, weg, beginn=0.0, stand=0.62, hub=0.05, mitte=0.0, seitlich=0.0, winkel=None, abknicken=50, huflaenge=0.07):
    """Schritt eines Tierbeins: der Huf steht flach und fest, die Knochen darüber folgen eigenen Winkeln.
    rest = Knochen vom Sprung-/Fußwurzelgelenk bis zum Huf (letzter = Huf); sohlpunkt = Mitte der Hufsohle (Ruhelage).
    winkel = {knochen: {phase im Schritt (0 = Auftritt): nicken in Grad}} – absolut gegen die Ruhelage, nur für die
    Knochen über dem Huf. Der Huf selbst knickt nur in der Luft ab (abknicken in Grad) und bleibt dabei über dem Boden.
    huflaenge = Länge der Sohle von Ballen bis Spitze (lieber etwas zu lang)."""
    from scipy.interpolate import PchipInterpolator
    huf = rest[-1]
    f = {k: verlauf(v, weich=False) for k, v in (winkel or {}).items()}
    p = np.asarray(sohlpunkt, float)
    basis = p + [seitlich, mitte, -p[2]]
    sw = 1 - stand
    y0, y1 = weg * stand / 2, -weg * stand / 2
    v = weg * sw
    knick = PchipInterpolator([0, 0.32, 0.75, 1], [0, abknicken, -5, 0])

    def bahn(ph):
        x = (ph - beginn) % 1.0
        D = {k: dreh(float(f[k](x)[0])) if k in f else np.eye(3) for k in rest}
        if x < stand:
            D[huf] = np.eye(3)
            q = basis + [0, y1 + weg * x, 0]
        else:
            u = (x - stand) / sw
            a, b, c, d = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2
            q = basis + [0, a * y0 + b * v + c * y1 + d * v, hub * np.sin(np.pi * u) ** 1.3]
            D[huf] = dreh(float(knick(u)))
            # Spitze und Ballen des Hufs dürfen nicht in den Boden tauchen
            tief = min((D[huf] @ np.array([0, s * huflaenge / 2, 0]))[2] for s in (-1, 1)) + q[2]
            frei = 0.016 * np.sin(np.pi * u) ** 0.6  # Huf löst sich zügig, schleift nicht nach
            if tief < frei:
                q = q + np.array([0, 0, frei - tief])
        return D, huf, p, q
    bahn.stand = (beginn, stand)
    return bahn
