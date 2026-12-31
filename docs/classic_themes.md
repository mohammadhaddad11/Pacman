# Classic themes

The campaign manifest is assets/game/classic-themes.json. The worlds are ordered and each contains two level slots. The renderer combines campaign defaults, optional world defaults and the level entry in that order. Levels 2 through 10 currently use shared existing artwork.

A modular theme can select a background in assets/game, a tileset stem, four floor tile keys from that tileset, decorations, an actor atlas stem, two slime visual variants and the ambient effects it uses. Atlas metadata uses the existing Moss Court sprite rectangles and anchors. The enemy visuals leave AI and movement in the engine. A missing background uses the existing modular background. An empty ambient array uses the standard renderer effects.

A painted scene additionally supplies its art dimensions, maze dimensions, projection, wall and contact atlases, plus any water and torch registrations. Its background includes the floor. Scene assets live beside the Sunveil art. The renderer fits the full composition into the space between HUD and footer and preserves the original pixels at its reference size. Custom maze dimensions that differ from a painted scene's registration use the stage's modular tileset and floor.
