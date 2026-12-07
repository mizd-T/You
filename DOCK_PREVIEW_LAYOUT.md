# LCFloatingMenu 1.0.48 — Dock Preview Layout and Animation

> Evidence: ARM64 disassembly of FMDockPreviewView methods in the uploaded Mach-O. Static analysis only.

## 1. Core methods

| Method | VM address | Role |
|---|---:|---|
| measure | 0x7544c | Resolve preferences and measured dimensions |
| syncHeight | 0x7580c | Sync preview height constraint |
| reload | 0x758b4 | Re-measure/rebuild when content changes |
| layoutSubviews | 0x75948 | Layout and deferred rebuild |
| iconForSlot:size:apps: | 0x75bdc | Resolve/apply app icon for a preview slot |
| footerTile:compact:size: | 0x75ddc | Build footer/action tile |
| buildContents | 0x761c8 | Compose glass surface, app slots, footer content |
| build | 0x76f4c | Build preview scene |
| placeScene | 0x7763c | Position and scale the preview scene |
| applyProgress: | 0x77884 | Apply open/closed progress |
| setOpen:animated: | 0x78068 | Start/stop open animation |
| springFrame: | 0x78840 | CADisplayLink spring update |
| scheduleFade | 0x78b64 | Schedule idle fade |
| fade | 0x78cd4 | Fade idle preview |
| wake | 0x78db4 | Restore visibility and cancel fade |

## 2. Measurement and preference snapshot — measure

measure begins a preference snapshot with _FMBeginPreferenceSnapshotUsingValues and reads the current manager/preview state through the shared FMManager instance. The exact preference keys decoded from its call sites include:

| Key | How measure uses it |
|---|---|
| onLeft | Determines which screen edge the preview is attached to |
| compactMode | Selects compact/non-compact measurement path |
| panelScale | Read as float, clamped to 0.50–1.20 |
| menuExtension | Used as part of the measured drawer geometry |
| idleAlpha | Read and clamped to the 0.25–1.00 interval |
| fadedOpacity | Read through the orb-style preference helper |
| popAnimation | Read for the pop/reveal mode |

The method also queries FMManager.menuHeadroom:, FMManager.menuHeaderDepth, and FMManager.orbHeight. It gets pinnedApps; when no pinned apps are available it falls back to orderedAppsForMenu and takes up to the first four entries. The resulting app list is stored in the preview instance.

A 240-point internal height cap is loaded as a literal in the sizing path. The method combines headroom, header depth, extension, orb height, icon sizing and compact-mode state to calculate the preview's closed/open measurement. It also normalizes the preview's app/shape alpha values and closes the preference snapshot after the read transaction.

This is an important UI constraint: the preview is measured from the current menu state and host geometry, not a hard-coded single height.

## 3. Content construction — buildContents

buildContents obtains FMManager.shared and orderedAppsForMenu, creates the scene content view, and inserts a material/content surface produced by FMGlassContent. The preview uses the same menu appearance/theme helpers as the real menu.

The builder has a dedicated three-slot icon loop. Each slot is created through iconForSlot:size:apps:. The helper first attempts to get an app-specific icon view through the manager's icon provider path; if no app icon is available it creates a system-symbol fallback. The icon view is clipped and given a rounded/continuous corner treatment.

The footer is built through footerTile:compact:size:. That helper:
- creates a separate rounded tile view;
- uses a continuous corner curve;
- derives the background from a white tint/alpha path;
- checks UIAccessibilityIsReduceTransparencyEnabled and selects a fallback background treatment when needed;
- applies a thin border and icon tint.

This is not one monolithic Dock view. The glass scene, icon slots, footer tiles and preview state are separate components.

## 4. Placement and scaling — placeScene

placeScene reads the scene bounds and measured width/height, resets the scene view's transform, and adjusts its bounds to the current host view. It first scales the scene to fit the measured dimensions, then applies the current preview scale to the drawer/content surface.

The left/right edge state participates in the scene position calculation: the drawer is offset toward the selected edge and the bead/edge elements receive the corresponding horizontal orientation. The current progress and headroom/geometry values are used to place the preview surface and its internal elements. This is why changing the view hierarchy or replacing the entire scene with a simple bottom-aligned bar would not preserve the original interaction.

## 5. Open progress — applyProgress:

applyProgress: clamps the supplied progress to [0, 1] and stores it. It computes the drawer/content displacement and scale from the measured open/closed geometry, updates the bead/drawer position and transform, and updates the icon/footer element transforms and alpha. It uses CATransaction with disabled actions while applying the explicit progress so implicit Core Animation does not add a second interpolation.

The icon/slot views and divider/content views are kept in separate collections. The progress update iterates those collections to apply per-element transforms rather than animating only the whole preview container.

## 6. Open/close state — setOpen:animated:

setOpen:animated: updates the open state, increments a generation/counter used to invalidate stale work, calls wake, and then evaluates whether the animated path is allowed.

The animated path checks:
- the requested animated flag;
- the current orb-handle style and pop-animation preference;
- whether the preview has an attached window;
- UIAccessibilityIsReduceMotionEnabled.

When animation is not allowed, it stops the display link, clears its timing state, applies the exact endpoint progress (0 or 1), and schedules idle fading when the drawer is closed.

When the animated path is allowed, it removes stale layer animation state, chooses the spring parameters for the requested target, resets elapsed/timestamp state, creates a CADisplayLink targeting springFrame:, and adds it to the main run loop in NSRunLoopCommonModes. The method also updates the per-item transform state under a CATransaction with implicit actions disabled.

The target-specific spring values match the main drawer morph:

| Target | Omega | Zeta |
|---|---:|---:|
| Open | 13.659098493868665 | 0.68 |
| Closed | 15.707963267948966 | 0.82 |

## 7. Spring frame loop — springFrame:

Each callback reads the CADisplayLink timestamp and derives frame delta:

- when a previous timestamp exists, delta is capped at 0.05 seconds;
- when there is no usable previous timestamp, it uses a fallback step of approximately 1/60 second.

The method increments elapsed time and solves the damped spring state analytically. The under-damped branch uses exp and sin/cos with the damped natural frequency; a second branch handles the alternate damping regime. It then updates velocity/progress and calls applyProgress:.

The disassembled completion checks use:
- progress error threshold: 0.004;
- absolute velocity threshold: 0.15.

When both conditions are satisfied, the method applies the final progress exactly, invalidates/stops the display link, and schedules the idle fade when the preview is not open.

## 8. Idle fade lifecycle

scheduleFade, fade, and wake are separate methods:

- scheduleFade prepares the delayed fade after the preview is idle/closed;
- fade applies the faded presentation using the stored alpha values;
- wake clears the fade state/timer and restores the resting alpha when the preview is interacted with or reopened.

The preview therefore owns an independent fade lifecycle. A redesign should preserve the distinction between open/closed progress and idle faded/unfaded alpha.

## 9. Reconstruction constraints

1. Preserve the preference snapshot and measurement path.
2. Keep compact/non-compact modes and the first-four-app fallback when there are no pinned apps.
3. Retain the separate glass scene, icon slots and footer tiles.
4. Keep left/right edge placement and the current safe/host geometry.
5. Preserve explicit progress updates with CATransaction disabled actions.
6. Keep the Reduce Motion and unattached-window fallbacks.
7. Retain CADisplayLink common-mode installation, the 0.05-second delta cap, spring constants, and completion thresholds.
8. Keep idle fade/wake independent from open/closed animation state.

No patched dylib, source reconstruction, runtime test, or rebuilt IPA is included.
