# LCFloatingMenu 1.0.48 — UI Reconstruction Plan and Functional Boundaries

> This plan is derived from the static reverse-engineering reports in this repository. It separates presentation changes from runtime contracts. It is not an implementation patch or a claim that the binary can be safely rewritten without source.

## 1. Recommended architecture boundary

Treat the current implementation as four layers:

1. Host/runtime layer — LCOrbitCore, LCOrbitContext, LCOrbitOverlayManager, LCOrbitEventBus, LCOrbitStorage, LCOrbitPreferences.
2. Feature/state layer — FMManager, LCOrbitTaskOverviewController, LCOrbitAutomaticPiP, LCOrbitTweakCenter, LCOrbitTweakSync, LCOrbitGuestUIKitDiagnostics.
3. Presentation layer — orb, panel, app rows, hidden-app section, Dock preview, settings cards, task cards, plugin tables, log viewer.
4. Resource/host integration layer — Guest inventory, app metadata/LCAppInfo.plist, App Group folders, host windows/scenes, update installer and signer.

The UI redesign should primarily replace or restyle layer 3. Layer 1 and layer 4 should remain functionally unchanged. Layer 2 may receive presentation adapters or view composition changes, but its existing state machine and callbacks must be preserved.

## 2. Visual component map

| Visual component | Existing owner | Safe presentation work | Contracts to preserve |
|---|---|---|---|
| Edge orb/bead | FMManager.drawOrb / orbFrame | Shape, material, icon treatment, shadow, touch feedback | Safe-area placement, side state, drag/pan transaction, accessibility |
| Drawer morph | FMManager + _FMDrawerMorphPath | Smooth contour tuning, visual interpolation | Three geometry sets, progress state, Reduce Motion, mask/outline/shadow synchronization |
| Main app panel | FMManager.buildPanel | Surface, spacing, typography, header/footer styling | Page state, scene, app inventory, separate scroll offsets |
| Pinned app header | FMManager.buildAppHeader: | Tile shape, icon size, selected treatment | Pinned identities, ordering, launch actions, accessibility |
| App row | FMManager.appRow: | Row spacing, typography, icon/status/close visual | Current/running status, app identity, close action, accessibility |
| Hidden app group | FMManager.appPage: + hidden renderers | Collapsed group, count pill, expansion animation | Hidden flag in LCAppInfo.plist, compact/standard branches, hiddenAppsExpanded |
| Dock preview | FMDockPreviewView | Material, tile styling, icon/footer spacing | Measurement, preference snapshot, display-link spring, idle fade |
| Dock settings | FMDockSettingsController | Group cards, controls, section headers | Four groups, conditional visibility, slider debounce, preview callback |
| Settings root | FMSettingsRootController | Navigation cards, labels, status presentation | Independent settings window, navigation routing, import/export/update actions |
| Task card/deck | LCOrbitTaskOverviewController / LCOrbitTaskCard | Card surface, icon/title arrangement, spacing, shadow | Fractional paging, gestures, live geometry, activation/close |
| Plugin management | TC* controllers / LCOrbitSharedTweaksViewController | Table/cell layout, selection affordances | Inventory, Guest assignment, auto-sync, confirmation, file-copy/manifest flow |
| Logs/diagnostics | LCOrbitLogViewer / Guest diagnostics | Text layout, filters, empty states, export controls | Log kind, data sources, file paths, access scope, clear/export operations |

## 3. Component-level implementation order

### Phase A — Shared visual tokens

Introduce one visual token layer driven by TCTheme:

- background
- surface
- primary text
- secondary text
- accent
- border/separator
- corner radius scale
- spacing scale
- icon-size scale
- motion curves/durations

Keep the existing theme mode preference values (system/day/night) and separate accentLight/accentDark values. All new views should consume the same theme object rather than inventing their own per-screen palettes.

### Phase B — Reusable native UIKit components

Create or restyle reusable views for:

- rounded settings group/card;
- app launch row;
- compact pinned-app tile;
- hidden-app disclosure row;
- icon/action tile;
- slider row with value label;
- switch row;
- segmented-control row;
- plugin inventory cell;
- task preview card surface.

Do not force all of them into one universal row class. The original binary intentionally separates app rows, generic action rows, settings groups, plugin cells and task cards because their behavior and accessibility differ.

### Phase C — Orb and main panel

Implement visual changes around the existing FMManager control flow:

1. Preserve drawOrb and the existing gesture recognizers.
2. Preserve pan snapshots and the three separate drag/morph routes.
3. Restyle the orb backdrop/capsule/notch without changing the persisted docksLeft/orbY semantics.
4. Restyle the panel surface while keeping app and settings pages separate.
5. Keep independent app/settings scroll offsets and pinned/hidden app logic.
6. Verify tap, long-press, drag-to-edge, pull-to-drawer, cancellation, open, close and VoiceOver behavior.

### Phase D — Dock preview and settings

1. Keep measure/reload/buildContents/build/placeScene responsibilities.
2. Restyle glass, icon slots and footer tiles independently.
3. Keep panelScale clamping and adaptive dimensions.
4. Keep Reduce Motion and unattached-window fallback paths.
5. Preserve CADisplayLink spring completion and idle fade/wake.
6. Rebuild the four settings groups without changing their preference keys, default/range/step values, conditional visibility or staged commit behavior.

### Phase E — Multitasking

1. Preserve separate live preview, static poster and touch shield.
2. Change card material, typography, radius, spacing and shadow.
3. Keep custom fractional page calculation and snap behavior.
4. Keep axis-lock, swipe-to-close and spring rebound routes.
5. Keep LCOrbitTaskPlacement view/layer/constraint restore and original app input restoration.
6. Test rotation, scene changes, Guest activation, card close, Escape accessibility action and Reduce Motion.

### Phase F — Secondary tools

Restyle plugin management, diagnostics and logs only after the core menu/task-switcher is stable. Preserve host-only gates, App Group path validation, plugin manifests, update digest checks, log rotation, export and clear behavior.

## 4. Required regression matrix

| Area | Regression cases |
|---|---|
| Orb | Left/right edge, all handle styles, drag vertically, drag inward, cancel/fail gesture, safe-area clamp, auto-fade/wake |
| Drawer | Open/close, fast swipe, slow drag, pull droplet, Reduce Motion, content clipping, shadow alignment |
| App list | Current Guest, running Guest, hidden Guest, compact mode, standard mode, empty list, pinned list |
| Favorites | Add up to four, fifth-item rejection, remove, promote, drag reorder, missing/unavailable favorite |
| Launch/close | Foreground/background scene, stale async completion, host vs Guest UI, failed launch, close non-running app |
| Settings | Open/close independent window, previous Key Window restoration, scroll restoration, theme changes |
| Dock | Left/right layout, compact mode, no-pinned fallback, preview reload, idle fade, Reduce Motion |
| Task switcher | Empty state, one/many cards, horizontal paging, vertical drag, swipe close, rebound, scene rotation, placement restore |
| PiP | Guest setting off/on, active-window change, app background/foreground, PiP start/stop/failure |
| Plugin sharing | Missing App Group, unavailable source file, per-Guest selection, global/per-plugin auto-sync, manifest mismatch |
| Diagnostics | Toggle enablement, Guest mode synchronization, event capture, JSON read/write failure |
| Updates | Invalid asset URL, non-plugin bytes, mismatched digest, temp-file write failure, digest recheck failure, rename failure, signed restart |

## 5. Source and build requirements

A rebuilt and installable dylib/IPA requires a reproducible source/build path. The current repository contains the original compiled dylib plus reverse-engineering documentation; it does not contain the Objective-C/Swift source project or the original build configuration.

Without source, an attempted binary patch would require locating and modifying machine-code/Objective-C metadata and then validating code signing, load paths, entitlements, host compatibility, runtime hooks, and all interactions. A visually plausible binary patch would not be sufficient evidence that the plugin still works.

Recommended input for actual implementation:

- original source repository or project archive;
- exact host/LiveContainer build version and target iOS version;
- screenshots/screen recording of the current orb, expanded panel, Dock settings and multitasking view;
- existing build/signing workflow and the intended destination for the dylib.

## 6. Current completion status

Completed as static-analysis artifacts:

- Mach-O architecture, load commands, linked frameworks and minimum OS;
- Objective-C class/method/interface map;
- orb, pan, Bezier morph and spring state machine;
- Dock preview measurement/layout/spring/fade;
- main panel, app ordering, hiding, favorites, launch/close and settings-window flow;
- task cards, deck gestures and placement restoration;
- settings preferences, theme modes and config import/export;
- host module lifecycle and shared overlay;
- automatic PiP lifecycle;
- Guest UIKit diagnostics and safe-area modes;
- tweak inventory, per-Guest assignment and shared-tweak flow;
- host storage, read snapshots, logs and verified plugin update path.

Not completed:

- full source-level decompilation of every method and block;
- runtime verification inside LiveContainer/host;
- source-based visual implementation;
- rebuilt/re-signed dylib and IPA.

The static work is sufficient to define a safe redesign boundary, but it is not a substitute for source and runtime regression tests.
