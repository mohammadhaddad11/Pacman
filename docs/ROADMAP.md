# Milestones

The workspace contains an implementation baseline produced before milestone approvals were introduced. Existing code can be verified or corrected in its own milestone. Start each new row with user approval and stop at its checkpoint.

| ID | Milestone | Measurable acceptance criteria |
| --- | --- | --- |
| M1 | Persistent context and setup | Record the subject, scope, actual architecture, assets, dependency findings and real check outcomes in the context files. Validate local links and create a Git checkpoint. |
| M2 | Assigned maze integration and core prototype | Confirm the assigned distribution and obtain or reconstruct its installable wheel from the supplied artifact without editing vendor source. Exercise its public API with `perfect=False`. Verify reproducible first-stage walls, random later seeds, supported dimensions, reciprocity, borders, connectivity, all spawn cells, blocked movement and clear external failures. Launch and move in Classic with the assigned package. |
| M3 | Complete Classic acceptance | Test config and CLI errors, movement and contact, collection, timed power, chase/flee/respawn, scoring, ten stages, pause, timeout, win/loss, score persistence and cheats. Exercise the screen flow and confirm Classic runs without Adventure imports. |
| M4 | Adventure renderer and reference level | Audit every runtime graphical operation against the campus MiniLibX version. Verify deterministic wall geometry and sprite layering, manifest-driven timing and static/single-frame fallbacks using current assets. Inspect the live Forest Sanctuary frame and fix readability or art defects. |
| M5 | Ten Adventure themes | Capture and inspect all ten stages. Verify each theme has visible material, decoration or silhouette differences, readable HUD and a documented asset source. |
| M6 | Advanced enemies | Test the four special maneuvers individually through warning, attack and cooldown, including walls, respawn and interruption by power. |
| M7 | Optional traps | Verify timing, telegraphs, wall bounds, safe damage handling, pause and the two independent settings. Confirm disabled systems leave the shared baseline rules intact. |
| M8 | Integration and polish | Run gameplay smoke checks for both modes on a graphical target, verify controls and score flow, capture screenshots and measure frame time. |
| M9 | Final verification and packaging | Pass exact lint, mypy and automated acceptance checks. Build and install the release ZIP in a clean environment with the assigned package. Verify Fedora/Wayland, review the README and document remaining blockers. Publish the private/unlisted build only after separate authorization and rights confirmation. |
