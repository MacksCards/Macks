// Mehrere Teile einer Modelldatei (Hausrat im Dorf, Lager der Piraten) zu EINEM Körper zusammenfassen: ein Zeichenaufruf statt vieler.
import * as THREE from 'three';

/** mehrere Teile aus der Modelldatei zu einem Körper zusammenfassen (ein Zeichenaufruf) */
export function verbinden(quelle: THREE.Object3D, teile: { was: string; lage: THREE.Matrix4 }[], name: string): THREE.Mesh | null {
  const src: { m: THREE.Mesh; mat: THREE.Matrix4 }[] = [];
  let n = 0, ni = 0;
  for (const { was, lage } of teile) {
    const o = quelle.getObjectByName(was);
    o?.traverse((c) => {
      const m = c as THREE.Mesh;
      if (!m.isMesh) return;
      src.push({ m, mat: lage.clone().multiply(m.matrixWorld) });
      n += m.geometry.attributes.position.count; ni += m.geometry.index!.count;
    });
  }
  if (!src.length) return null;
  const P = new Float32Array(n * 3), N = new Int8Array(n * 4), U = new Float32Array(n * 2), C = new Uint8Array(n * 4), I = n > 65535 ? new Uint32Array(ni) : new Uint16Array(ni);
  const v = new THREE.Vector3(), nm = new THREE.Matrix3();
  let o = 0, oi = 0;
  for (const { m, mat } of src) {
    const a = m.geometry.attributes, idx = m.geometry.index!;
    nm.getNormalMatrix(mat);
    for (let i = 0; i < a.position.count; i++) {
      v.fromBufferAttribute(a.position, i).applyMatrix4(mat).toArray(P, (o + i) * 3);
      v.fromBufferAttribute(a.normal, i).applyMatrix3(nm).normalize();
      N[(o + i) * 4] = v.x * 127; N[(o + i) * 4 + 1] = v.y * 127; N[(o + i) * 4 + 2] = v.z * 127;
      U[(o + i) * 2] = a.uv.getX(i); U[(o + i) * 2 + 1] = a.uv.getY(i);
      C[(o + i) * 4] = a.color.getX(i) * 255; C[(o + i) * 4 + 1] = a.color.getY(i) * 255; C[(o + i) * 4 + 2] = a.color.getZ(i) * 255; C[(o + i) * 4 + 3] = 255;
    }
    for (let i = 0; i < idx.count; i++) I[oi + i] = idx.getX(i) + o;
    o += a.position.count; oi += idx.count;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(P, 3));
  geo.setAttribute('normal', new THREE.BufferAttribute(N, 4, true));
  geo.setAttribute('uv', new THREE.BufferAttribute(U, 2));
  geo.setAttribute('color', new THREE.BufferAttribute(C, 4, true));
  geo.setIndex(new THREE.BufferAttribute(I, 1));
  const mesh = new THREE.Mesh(geo, src[0].m.material);
  mesh.castShadow = mesh.receiveShadow = true;
  mesh.name = name;
  return mesh;
}
