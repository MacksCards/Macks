// Farbvarianten der Schafe ohne neue Bilder: Vlies und Haut (Kopf, Ohren, Beine) bekommen je eine Farbe, die mit dem
// Bild malgenommen wird. Welche Punkte zum Vlies gehören, steht im vierten Wert der Punktfarbe COLOR_0 (1,0 = Vlies, 0,6 = Haut);
// die ersten drei Werte tönen Wollsaum und Locken passend zu ihrer Stelle.
// Ohne diese Anpassung sieht das Schaf ganz normal hell aus. Die Farben stehen in schaf.json unter „varianten“.
import * as THREE from 'three';

export interface SchafVariante { name: string; vlies: string; haut: string; haeufig: number }

/** Material auf eine Variante stellen (für jede Variante eine Kopie des Materials nehmen: mat.clone()). */
export function schaffarben(mat: THREE.MeshStandardMaterial, v: { vlies: string; haut: string }): THREE.MeshStandardMaterial {
  const vlies = { value: new THREE.Color(v.vlies) }, haut = { value: new THREE.Color(v.haut) };
  mat.vertexColors = true;
  // Wolle streut das Licht: Schatten auf dem Tier selbst sind darum weicher und nie ganz dunkel (sonst sähe der Schatten des
  // Kopfes am Hals aus wie ein aufgemalter Fleck). Fehlt die Stelle in einer anderen three-Fassung, bleibt alles wie üblich.
  const licht = THREE.ShaderChunk.lights_fragment_begin.replace(
    /(directLight\.color \*= \( directLight\.visible && receiveShadow \) \? )(getShadow\([^;]*\))( : 1\.0;)/g, '$1mix( 0.5, 1.0, $2 )$3');
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uVlies = vlies;
    sh.uniforms.uHaut = haut;
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 uVlies;\nuniform vec3 uHaut;')
      .replace('#include <lights_fragment_begin>', licht)
      // Wolle leuchtet im Schatten warm nach, statt das kalte Blau des Himmels anzunehmen
      .replace('#include <aomap_fragment>', `#include <aomap_fragment>
        reflectedLight.indirectDiffuse *= mix(vec3(1.0), vec3(1.34, 1.19, 0.97), smoothstep(0.7, 0.9, vColor.a));`)
      .replace('#include <color_fragment>', `{
        vec3 ton = mix(uHaut, uVlies, smoothstep(0.7, 0.9, vColor.a)) * vColor.rgb;
        #ifdef USE_ROUGHNESSMAP  // das feuchte Auge (als Einziges glatt) behält seine Farbe
          ton = mix(vec3(1.0), ton, smoothstep(0.2, 0.45, texture2D(roughnessMap, vRoughnessMapUv).g));
        #endif
        diffuseColor.rgb *= ton;
      }`);
  };
  mat.customProgramCacheKey = () => 'schaf-farben-v6';
  return mat;
}
