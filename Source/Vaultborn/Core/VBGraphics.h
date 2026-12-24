// Vaultborn - graphics quality presets and the player's picture options.
//
// A preset is one of the engine's five scalability levels applied to every quality group at once (view distance,
// anti-aliasing, shadows, global illumination, reflections, post-processing, textures, effects, foliage, shading).
// What each level turns on or off is the engine's table (Engine/Config/BaseScalability.ini); the project does not
// keep a second one. There is no settings screen yet: the console commands below are the whole interface.
//
//   vb.Graphics.Preset                 shows the preset in use
//   vb.Graphics.Preset high            low | medium | high | epic | cinematic (or 0..4): applies it and keeps it
//   vb.Graphics.MotionBlur 0           0 = no motion blur on the game camera, 1 = a little (the default)

#pragma once

#include "CoreMinimal.h"

namespace VBGraphics
{
	/** Number of presets: Low, Medium, High, Epic, Cinematic. */
	inline constexpr int32 PresetCount = 5;

	/** "Low" .. "Cinematic"; "Custom" for anything else. */
	VAULTBORN_API const TCHAR* GetPresetName(int32 Preset);

	/** The preset in use, 0..4; -1 when the quality groups are not all on the same level. */
	VAULTBORN_API int32 GetPreset();

	/**
	 * Applies a preset now. bKeep: also write it to the player's settings file, so the next start uses it
	 * (a test that only passes through the presets does not keep them).
	 */
	VAULTBORN_API void SetPreset(int32 Preset, bool bKeep);

	/** Motion blur for the game camera, as the post-process "amount": 0 when the player has switched it off. */
	VAULTBORN_API float GetMotionBlurAmount();
}
