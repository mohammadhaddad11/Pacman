# Classic themes

The campaign manifest is assets/game/classic-themes.json. The worlds are ordered and each contains two level slots. The renderer combines campaign defaults, optional world defaults and the level entry in that order. All ten Classic slots now have registered painted scenes.

A modular theme can select a background in assets/game, a tileset stem, four floor tile keys from that tileset, decorations, an actor atlas stem, two slime visual variants and the ambient effects it uses. Atlas metadata uses the existing Moss Court sprite rectangles and anchors. The enemy visuals leave AI and movement in the engine. A missing background uses the existing modular background. An empty ambient array uses the standard renderer effects.

A painted scene additionally supplies its art dimensions, maze dimensions, projection, wall and contact atlases, plus any water and torch registrations. Its background includes the floor. Scene assets live beside the Sunveil art. The renderer fits the full composition into the space between HUD and footer and preserves the original pixels at its reference size. Custom maze dimensions that differ from a painted scene's registration use the stage's modular tileset and floor.

Whisperwood uses a scenery-only ImageGen edit of the supplied forest concept (codex-clipboard-c6dc628e-3fb3-435c-8ceb-4464927419a1.png). The 1824×1026 plate includes 65 pixels above the scene for the canopy and 32 below for the fence and roots. The shared renderer uses this extra area under the HUD. The 110×74 pitch keeps the 1430-pixel field width and adds four pixels at the bottom relative to 11×7.

The separate Whisperwood atlas adapts court-final-stone.png offline to 55-pixel half cells. Columns 15, 17 and 19 use plain stone from their adjacent tiles. The former baked engraving columns are retained for provenance.

Duskwood Hollow uses the same registration as Whisperwood. Its independent plate is an ImageGen scenery-only edit of the supplied owl forest concept (codex-clipboard-3bdf7a8d-4bde-4cf2-8fa5-884fbc6e8b60.png). The mist, lanterns and mushrooms are painted into the background. It shares the plain Whisperwood stone atlas.

## Crystalfall Cavern and Emberdeep Mine

The independent 1824×1026 scenery plates are ImageGen edits of the supplied cavern and mine concepts (clipboard IDs cef677c3-185b-4d4e-9b4d-3f23a132134a and 738c7405-da7a-4fbe-8a35-31dee21dbb98). The waterfall, crystals and lantern lighting are painted. Offline atlas preparation used plain moonlit-stone.png courses, cool slate and warm gray palettes and new vector ornament stamps drawn at 6× resolution. Columns 15 and 19 carry the framed amethyst or crossed picks. Columns 42–46 hold the five engraved designs per level.

The optional wall_rise sets the pixel distance from a projected wall node to its cap. The original default is 31. Crystalfall uses 24 at 110×74 pitch and Emberdeep uses 21 at 96×66. For the mine, 15×9 whole-cell steps span 1440×594. The optional wall_clip trims only the outer wall ends by five pixels per side and one vertically to match the 1430×592 visible field at (197,190). The mine uses the 112 actor atlas and 27-pixel gems in proportion to the smaller pitch. Actor scale factors are unchanged.

## Sunspire Temple and Falcon Dunes

The working titles follow the painted subjects. ImageGen removed gameplay elements from the supplied Level 7 lion temple (ba3c76c7-e93c-47b4-ae00-c0645573fb0c) and Level 8 falcon ruins (bef780b1-878a-4df7-9aac-f870746e91fa) references. Their separate plates align with the same visible field as Emberdeep Mine. The sandstone atlases use plain court-final-stone.png courses with individual palettes and new supersampled vector stamps drawn at 6× resolution. Level 7 uses gold solar medallions and stepped cuts. Level 8 uses gold wind emblems on blue tiles. The older paired stamps remain in the atlas as source material.

## Ravenhold Keep and Crownfall Throne

These working titles identify the storm fortress and crown throne references. Separate ImageGen plates use the supplied concepts (66d8b169-afa9-4c19-a66f-8af9c1a7453a and f12f7f0b-74cd-4aa7-9106-c1df6853373f). Level 10 leaves space above the large crown for the timer. Lightning, mist, lanterns and candles are painted scenery. Plain moonlit-stone.png courses supply the texture for two tinted atlases with new 6× supersampled vector ornaments.

The 84×60 pitch centers 17×10 cells at (198,186) within the same exterior. Integer half-cells leave one spare pixel on each side of the 1430×592 clip. A 19-pixel rise, sprite pitch 96 and 24-pixel gem height suit the denser grid.

## Shared wall reliefs

The active decoration path supersedes the baked ornaments described above. Each theme names a crest, one or more engraving masters, and the bottom of the visible stone top in classic-themes.json. Original atlases remain intact. Legacy inlay slots resolve to plain neighboring tiles. The 21 standalone PNGs in assets/sunveil/ornaments come from new ImageGen artwork based on the approved contact sheet (94a7ca78-8ea5-4cfb-bdd5-e9b3c60b7505) and the stage 7–10 briefs. The crops use alpha bounds with a two-pixel guard. Their longest sides range from 299 to 554 px. Level 10 alternates sword and chain cuts. Level 6 uses paired pick strikes.

The original sources used several incompatible approaches. Level 1 copied 64×42 glyphs after lighting. Level 2 reduced a 256×176 diamond to 64×44 then sampled the inner 42 rows. Later atlases included small, already projected stamps. The sun master had been drawn into a 46×32 destination on a 48-pixel stone with a top ending around row 28. Different sizing, baked positioning and lighting made the marks inconsistent.

The new path copies the original tile, reserves the upper bevel and side clearance, and fits the alpha-trimmed design with a single uniform scale. It uses the same upright alignment across wall directions. The depth anchor and profile are unchanged. A dark contact edge seats the crest. Recessed marks add a light lower lip and retain some underlying stone color. A bounded cache stores premultiplied source images and directly filtered reliefs. Resizing uses the existing whole-scene presentation pass. It never uses a previous viewport as a source.

| Levels | Half-cell width | Top ends before row | Main artwork height limit |
| --- | ---: | ---: | ---: |
| 1–2 | 65 | 40 | 34 |
| 3–4 | 55 | 37 | 31 |
| 5 | 55 | 32 | 26 |
| 6–8 | 48 | 28 | 22 |
| 9–10 | 42 | 25 | 19 |

The renderer omits clipped stones and border attachments from the candidate pool. Farthest-point selection spaces the marks without consuming game randomness. Each class receives the nearest integer to 5% of the visible wall count, limited by available complete caps. The modular fallback uses the central joint dimensions of its own atlas.
