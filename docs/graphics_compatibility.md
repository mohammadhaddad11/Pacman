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
| `display.get_driver`, `image.save` | Used only in `scripts/capture.py` for test evidence, outside the game executable. |

The game uses Python's monotonic clock and sleeps, and implements pathfinding, collision, interpolation and animation timing in its own code. Pillow image preparation runs offline. Final compliance remains open until M4 resolves the uncertain operations against the target library.

## Isolated Moss Court target

The prototype uses the same candidate CLXV window, input-event, PNG-load, buffer-copy, alpha-composition and present mappings above. Held movement keys (`key.get_pressed`) correspond to a held-key table maintained by press and release hooks. Surface dimensions supply image bounds; MLX can retain dimensions at load time. Fractional PNG alpha on sprites, contact shadows and light needs software source-over composition in image buffers. Campus backend verification remains open. Materials, Arial lettering and scaling are prepared offline. Capture additionally pumps the event queue, serializes RGB pixels and saves a PNG for review.

## Classic Moss Court pilot

The pilot composes static ground, shadows, foot-anchored sprites and localized torch light with prepared PNG atlas blits. Sprite scaling, opacity falloff and material preparation run offline. Its runtime operations fall under the existing surface, fill, clipped-image copy and presentation mappings. Partial alpha still requires verification on the campus MLX backend.
