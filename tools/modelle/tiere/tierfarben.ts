// Farbvarianten für Pferd, Schwein und Hirsch ohne neue Bilder. Das Fellbild ist hell und fast grau gebacken; die Farbe kommt hier dazu.
//   COLOR_0 im GLB ist keine Farbe, sondern sagt, welche Farbe eine Stelle bekommt:
//     Rot = Besitzerfarbe (Satteldecke), Grün = Fell, Blau = Langhaar und dunkle Abzeichen (Mähne, Schweif, Unterbeine)
//   Blau-Kanal des Rauheitsbilds = diese Stelle bleibt, wie gebacken (Hufe, Augen, Leder, Blesse, Borte)
//   Deckkraft des Farbbilds: unter 0,5 = ausgeschnitten (Haarspitzen); nur mit „fleck“ (Schwein): 0,6 = Fleck, 1 = Grundfarbe
// Die Farben stehen in <tier>.json unter „varianten“. Ohne diese Anpassung sähe man die Maske als grelle Farben!
import * as THREE from 'three';

export interface TierVariante { name: string; fell: string; lang: string; fleck?: string; haeufig: number }

/** Material auf eine Variante stellen (je Variante und Besitzer eine Kopie nehmen: mat.clone()). */
export function tierfarben(mat: THREE.MeshStandardMaterial, v: TierVariante, besitzer = new THREE.Color('#a8322a')): THREE.MeshStandardMaterial {
  const u = {
    uFell: { value: new THREE.Color(v.fell) }, uLang: { value: new THREE.Color(v.lang) },
    uFleck: { value: new THREE.Color(v.fleck ?? v.fell) }, uBesitzer: { value: besitzer },
  };
  mat.vertexColors = true;
  const fleckig = v.fleck !== undefined;
  mat.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 uFell;\nuniform vec3 uLang;\nuniform vec3 uFleck;\nuniform vec3 uBesitzer;')
      .replace('#include <color_fragment>', `{
        vec3 k = vColor.rgb / max(1.0, vColor.r + vColor.g + vColor.b);
        vec3 fell = uFell;
        ${fleckig ? 'fell = mix(uFleck, uFell, smoothstep(0.66, 0.94, diffuseColor.a));' : ''}
        vec3 ton = uBesitzer * k.r + fell * k.g + uLang * k.b + vec3(1.0 - k.r - k.g - k.b);
        #ifdef USE_ROUGHNESSMAP
          ton = mix(ton, vec3(1.0), texture2D(roughnessMap, vRoughnessMapUv).b);
        #endif
        diffuseColor.rgb *= ton;
      }`);
  };
  mat.customProgramCacheKey = () => `tier-farben-v1-${fleckig}`;
  return mat;
}
