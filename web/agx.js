// Blender-matched AgX. three's built-in AgX uses an older contrast curve and lands about 10 display levels
// brighter in the darks than Blender 5.3. This refits the curve (eval/agx_match.py measures both) and installs it as
// CustomToneMapping.
import { CustomToneMapping, ShaderChunk } from 'three';

export const AGX_CURVE = [0.01073, -0.79824, 11.79816, -56.28034, 126.14117, -122.17638, 42.3202];   // x^0 .. x^6

const GLSL = `vec3 CustomToneMapping( vec3 color ) {
	const mat3 inset = mat3( 0.856627153315983, 0.137318972929847, 0.11189821299995,
		0.0951212405381588, 0.761241990602591, 0.0767994186031903, 0.0482516061458583, 0.101439036467562, 0.811302368396859 );
	const mat3 outset = mat3( 1.1271005818144368, - 0.1413297634984383, - 0.14132976349843826,
		- 0.11060664309660323, 1.157823702216272, - 0.11060664309660294, - 0.016493938717834573, - 0.016493938717834257, 1.2519364065950405 );
	color = inset * ( LINEAR_SRGB_TO_LINEAR_REC2020 * ( color * toneMappingExposure ) );
	vec3 x = clamp( ( log2( max( color, vec3( 1e-10 ) ) ) + 12.47393 ) / 16.5, 0.0, 1.0 );
	x = ${AGX_CURVE.slice().reverse().map((c) => c.toFixed(5)).reduce((acc, c) => `( ${acc} * x + ${c} )`)};
	color = pow( max( outset * x, vec3( 0.0 ) ), vec3( 2.2 ) );
	return clamp( LINEAR_REC2020_TO_LINEAR_SRGB * color, 0.0, 1.0 );
}`;

const STUB = 'vec3 CustomToneMapping( vec3 color ) { return color; }';

// Returns the tone-mapping constant to use; falls back to three's own AgX if the hook ever moves.
export function installAgX(fallback) {
  const chunk = ShaderChunk.tonemapping_pars_fragment;
  if (!chunk.includes(STUB)) { console.warn('AgX hook not found; using the built-in curve'); return fallback; }
  ShaderChunk.tonemapping_pars_fragment = chunk.replace(STUB, GLSL);
  return CustomToneMapping;
}
