# Sunveil · Classic Level 1

Launch Play.cmd for seed 42 at 1920×1080. Use Play.cmd --seed 137 for another layout. Close the preview and start Run Game.bat to return to the previous implementation. This experiment requires the HD court, the supplied mazegenerator package and Pygame CE. The launcher does not install anything.

Each non-perimeter maze edge has a midpoint and two shared endpoints. A four-bit mask selects the visible faces. Opposite sockets are paired by construction. The doubled grid advances 62×37 pixels and the projected face extends 33 pixels. Its bottom stays four pixels clear of the next disconnected wall. At the north sill a 43-pixel shoulder replaces the old fragment. At the south sill a 31-pixel return stops flush. Side attachments terminate at the court bounds. Existing actor projection and depth order are retained.

Original AI-assisted artwork was created for this preview with OpenAI image generation. plain.png, original.png, crowns.png and garden.png are the source sheets. bake.py uses Pillow and NumPy offline to register the cap, lip, ashlar, foliage, jewel and shadow artwork into page.png and shade.png. No third-party game textures or prior preview atlases are required by the new wall layer. Existing Moss Court background, actors and game assets remain in place.

Run python -m prototypes.sunveil.validate from the project root to audit coverage. Run python prototypes/sunveil/preview.py --capture --seed 42 to capture the live game after 90 updates and the previous renderer on the same snapshot. HD is the review target. Other view sizes and levels use the existing game path.

## Open southern passage

Use Threshold.cmd at 1920×1080 for the full-bleed seed 42 preview. Play.cmd retains the first Sunveil treatment. Run python -m prototypes.sunveil.bake_threshold to rebuild threshold.png and footing.png offline from the supplied Moss Court Final Environment Kit and the original HD facade layout. Run python prototypes/sunveil/threshold.py --capture --seed 42 to compare the same live snapshot in screenshots/threshold. The passage reuses floor0 through floor3 from the HD game atlas. Only the lighting pass ignores the center sill. The engine retains its boundary.

## Environmental lighting review

Sunlight.cmd runs the opt-in seed 42 lighting pass. Threshold.cmd returns to the approved full-bleed frame. Run python -m prototypes.sunveil.bake_light offline to build reveals.png from the kit north facade, the original flush inlay drawing, contact.png and the 16-frame current.png light page from threshold.png. The wall page is unchanged. Run python prototypes/sunveil/sunlight.py --movie for an eight-second gameplay capture with scripted directional key inputs. Only recording requires imageio-ffmpeg. Use --capture for stills.

## Southern panorama

Passage.cmd starts the unified south facade preview. Sunlight.cmd retains the previous entrance. The complete south-final.png painting was created using OpenAI image generation with the existing Sunveil gameplay capture as the art reference. South-study and south-master are prior source studies. Run python -m prototypes.sunveil.bake_south to fit one continuous viewport of the panorama and register the unchanged outer regions in south-court.png. The two lower torch lights use the new brazier centers. The collision boundary remains closed. Run python prototypes/sunveil/passage.py --movie to produce the seed 42 comparison and silent gameplay recording.
