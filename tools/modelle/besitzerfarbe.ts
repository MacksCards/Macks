// Besitzerfarbe auf selbst modellierten Figuren (Soldaten): Die Punktfarbe COLOR_0 im GLB ist keine Farbe,
// sondern eine Maske – weiß = Stoff bekommt die Farbe des Besitzers, schwarz = bleibt, wie gebacken.
// Ohne diese Anpassung würde three.js die Maske mit dem Bild malnehmen und alles Feste schwarz zeichnen!
import * as THREE from 'three';

export function besitzerfarbe(mat: THREE.MeshStandardMaterial, farbe: THREE.Color): THREE.MeshStandardMaterial {
  mat.vertexColors = true;
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uBesitzer = { value: farbe };
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 uBesitzer;')
      .replace('#include <color_fragment>', 'diffuseColor.rgb *= mix(vec3(1.0), uBesitzer, vColor.r);');
  };
  mat.customProgramCacheKey = () => 'figur-besitzer-v1';
  return mat;
}
