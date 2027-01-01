# MiniLibX compatibility audit

Source reference: [official MLX CLXV 2.5 header](https://raw.githubusercontent.com/42school/mlx_CLXV/main/src/mlx.h). Campus version and Fedora Wayland behavior need confirmation. A candidate mapping is a source-level comparison.

| Current Pygame CE operation | MLX operation or unresolved detail |
| --- | --- |
| `display.init`, `set_mode`, `set_caption`, `display.quit` | `mlx_init`, `mlx_new_window` with title, `mlx_destroy_window` and `mlx_release`. The caption is set separately in Pygame. |
| `event.get`, key and close event fields | `mlx_loop`, `mlx_loop_hook` and per-event `mlx_hook`. Confirm key-press and close backend semantics. The convenience `mlx_key_hook` is documented as release-only. SDL Unicode fields have no documented direct MLX counterpart. Score entry only needs ASCII. |
| `display.flip` | Submit an image with `mlx_put_image_to_window`, then flush through the main loop or the documented sync API. Verify the selected backend. |
| `Surface`, `fill` | `mlx_new_image` and writes to the buffer exposed by `mlx_get_data_addr`. A whole-window clear also maps to `mlx_clear_window`. Rectangular fill is a buffer operation. |
| `image.load` | `mlx_png_file_to_image` in CLXV. Its header warns that PNG support is incomplete. Test the prepared files on the campus build. |
| `Surface.convert`, `convert_alpha` | MLX exposes image byte layout. There is no exposed convenience conversion function in the referenced header. Verify acceptance or remove the convenience calls. |
| `Surface.blit` | Whole bitmap presentation maps to `mlx_put_image_to_window`. Atlas subrectangle copying and offscreen composition need a pixel-buffer implementation or explicit acceptance as equivalent. Runtime sprites use baked binary alpha. |
| `display.get_driver`, `image.save` | Used only in `tools/capture.py` for test evidence, outside the game executable. |

The game uses Python's monotonic clock and sleeps, and implements pathfinding, collision, interpolation and animation timing in its own code. Pillow image preparation runs offline. Final compliance remains open until M4 resolves the uncertain operations against the target library.

## Isolated Moss Court target

The prototype uses the same candidate CLXV window, input-event, PNG-load, buffer-copy, alpha-composition and present mappings above. Held movement keys (`key.get_pressed`) correspond to a held-key table maintained by press and release hooks. Surface dimensions supply image bounds; MLX can retain dimensions at load time. Fractional PNG alpha on sprites, contact shadows and light needs software source-over composition in image buffers. Campus backend verification remains open. Materials, Arial lettering and scaling are prepared offline. Capture additionally pumps the event queue, serializes RGB pixels and saves a PNG for review.

## Classic Moss Court pilot

The pilot composes static ground, shadows, foot-anchored sprites and localized torch light with prepared PNG atlas blits. Sprite scaling and material preparation run offline. The lighting pilot builds its falloff masks in software when the applicable settings or geometry change. Its runtime operations fall under the existing surface, fill, clipped-image copy and presentation mappings. Partial alpha still requires verification on the campus MLX backend.

Classic Level 1 chooses among prepared atlas sizes after a window resize. The existing display-mode and bitmap-blit APIs present the result. SDL resize notifications and desktop-size discovery still need comparison with the campus MLX backend. The preview uses no runtime image scaling.

The woodland backdrop is resized in Python from RGB byte buffers when the fitted image dimensions change. Pygame reads and constructs the pixel buffers and performs the existing blit. The equivalent MLX-side operation is creating and accessing an image buffer with `mlx_new_image` and `mlx_get_data_addr`. No Pygame graphical transform is used.

The Cheat Bar reuses prepared bitmap glyphs and the existing footer bands. Fullscreen centers fixed-layout screens by copying an unscaled image into the display buffer. Moss Court still fits its board to the native display area. The fullscreen window-mode operation was already present for Moss Court. This change makes it the startup default on supported desktops and exposes the same toggle throughout the application.

Moss Court lighting creates bounded stamp buffers with `pygame.image.frombytes`, copies or views image regions with `subsurface` and `copy`, and uses `BLEND_RGB_ADD` and `BLEND_RGB_MULT` in the static cache. The candidate MLX equivalents are image allocation through `mlx_new_image`, row or clipped region access through `mlx_get_data_addr`, and software channel addition or multiplication. Addition saturates at 255. These lighting operations preserve the sprite alpha channel and need no shader or graphical transform. The campus backend still needs verification.

The boundary pilot uses prepared size pages, clipped atlas copies and the existing world depth order. External rock faces, moss masks and arch sizing are baked offline. At runtime the renderer selects a page and copies registered sprite rectangles, using the audited image-buffer operations above. It adds no runtime projection, sprite transform or shader.

The full-HD temple study composes the supplied sheets offline with Pillow. Its preview uses the existing CPU image-buffer import, clipped alpha copy and depth-sorted atlas blits. MiniLibX equivalents are a prepared image buffer populated through `mlx_get_data_addr` and final window presentation with `mlx_put_image_to_window`. The full-scene fit uses integer layout arithmetic.

The full-HD interior sockets and footprint shadows use native-size atlas regions. Clipping at the floor boundary changes only source rectangles and destination offsets. The corresponding MiniLibX operation is a bounded copy through the image data buffer. The approved full-HD surround is an offline cache of the existing modular composition at its original projection. The runtime uses the existing image-load and buffer-blit paths.

The continuous wall layout emits source rectangles from an offline Pygame-compatible atlas, with the same clipped image copies and ground-depth sorting as the existing renderer. Runtime candidates in MiniLibX remain rectangle copies through `mlx_get_data_addr` and presentation through `mlx_put_image_to_window`. Source resampling and perspective correction are offline.


The opt-in Blender wall preview uses offline renders of the 15 nonempty topology masks and eight engraved elbow alternatives. Runtime placement uses the existing maze-edge graph, depth order, floor clipping, and PNG atlas blits. The matching MiniLibX operation is the existing bounded pixel-buffer copy and alpha composition. Blender is used only during asset preparation.


The procedural 2.5D preview builds disjoint ground rectangles, then composes cap, face, terminal and detail planes into a static atlas per maze. It uses surface allocation, rectangle fills, clipped alpha blits, and RGBA buffer reads and writes for edge wear. Candidate CLXV equivalents are `mlx_new_image`, `mlx_get_data_addr`, bounded software pixel writes and source-over copies, followed by the existing image presentation. The experimental renderer uses no runtime resampling, shader, or 3D API. The campus backend verification remains pending.


The Blender component preview substitutes individually baked RGBA rectangles into the existing procedural depth atlas. Native image regions and offsets use the same clipped copy, alpha compositing, and image-buffer equivalents. Geometry sculpting, orthographic rendering, lighting and ambient occlusion are entirely offline. The varied joint layout uses integer arithmetic and the existing proportional surface packing.

## Sunveil HD review

The opt-in experiments/sunveil launcher uses pre-baked RGBA PNG pages, rectangular clipping, a contact shadow blit to the cached floor and the existing depth-sorted atlas blitter. These use the PNG decode, offscreen source-over buffer copy and presentation equivalents above. All artwork resampling, profiling and color processing run offline. The validation and capture tools alone inspect pixel values and serialize frames. Campus backend validation remains open.

The optional Sunveil Threshold surround uses native atlas copies under a transparent portal, the existing ambient pixel multiply and additive torch buffer operations, and a precomputed RGBA contact stamp. MiniLibX equivalents are bounded image-buffer copies, integer channel blends and presentation through the existing image path. All facade scaling and masking occur in the offline kit bake.

Sunlight reuses the Sunveil depth pass, game clock and contact stamps. Each frame uses native rectangular copies of the water highlight atlas and bounded additive RGB light buffers before the first depth sprite. Foot shadows use source-over alpha at the existing shadow depth. These correspond to software channel operations in an MLX image buffer before presentation. No runtime resampling or GPU effects. The optional video encoder runs solely during offline review capture.

The southern panorama uses one pre-registered background blit. Subsurfaces constrain existing additive torch buffer writes to the unchanged court and the two newly registered lamps below it. Each maps to a clipped region of an MLX image with its original stride. Resampling and comparison readback are offline only.

TempleCourt uses the existing Sunveil image copies, contact stamps and additive cascade/torch buffers. The continuous floor bypasses the old tile copies at HD. Atlas material preparation, background registration and flow masks run offline. No new runtime graphics operations.

TempleCourt polish uses small cached RGBA stamps and the existing glint atlas region. Surface.set_alpha scales source coverage before source-over blits, equivalent to multiplying each pixel alpha by the stamp opacity in the MLX image buffer. The fixed basin overlays use existing RGB addition once during setup.

### Classic theme presentation

The shared Classic renderer presents painted scenes in a fixed art coordinate space. Canvas preparation and depth ordering use the existing image operations. At a different viewport size, one aspect-preserving software resample is equivalent to filtering source pixels into an MLX image buffer before presentation. The HUD is drawn at the native window size. Modular themes continue to use native baked sprite sizes.

Classic Levels 1 and 2 use registered stone region copies, software resampling, RGB multiplication and RGBA blits to extend the display margins and overlay the HUD. These reuse the image-buffer equivalents above. The inlay and icon bake runs offline. No new runtime graphics API is required.

Whisperwood reuses clipped image copies and software scaling for scenery extending under the HUD. Forest engravings change source rectangles in the wall atlas. Both use the existing MiniLibX image-buffer equivalents.

Classic 5 and 6 use the same software image copies as Whisperwood. Wall rise changes integer placement and clipping intersects two rectangles before the existing source copy. Both use ordinary coordinate arithmetic on MiniLibX image buffers. Atlas tinting and antialiased stamps are offline work.

Classic 7 and 8 reuse the audited software copies and resampling. Paired wave engravings only change source offsets for two existing image copies. No additional runtime graphics operations are required.

Classic 9 and 10 select existing wall image rectangles by position and connectivity. This adds no new runtime graphics operations. The extra headroom over the throne and supersampled ornament artwork are baked offline.

Classic reliefs use Surface.premul_alpha and BLEND_PREMULTIPLIED for software filtering and source-over copies. The MiniLibX image-buffer equivalents multiply color by coverage before filtering and add the destination weighted by remaining coverage. BLEND_RGBA_MULT and BLEND_RGBA_ADD use bounded channel arithmetic. The offscreen tile buffer, clipped copies and smoothscale reuse the existing pixel-buffer equivalents. No new window or GPU primitives are required. Campus backend execution remains unverified.

Enemy preview uses existing cached sprite scaling, alpha blits and rectangular pixel fills for optional sight samples. The corresponding software operations use an MLX image buffer and final image presentation. No new backend validation was performed.

The Classic Vision overlay uses a temporary 2x RGBA polygon buffer and smoothscale for edge coverage. On MLX this requires software polygon rasterization and averaging via mlx_get_data_addr followed by the existing image blit. No native MLX polygon API is assumed. Campus backend verification remains pending.
