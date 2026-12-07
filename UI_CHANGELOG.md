# UI Redesign — Iteration 1

## Source baseline

- Source: upstream LCFloatingMenu Objective-C source, version 1.0.48
- Working branch: ui-redesign
- Source/build commit: eca52cda1365fd9b5b1cf455b8f14fbb99db75b9
- Build: GitHub Actions run 47766551060
- Result: success

The default branch main remains unchanged. The source baseline is licensed under AGPL-3.0; see the root LICENSE.

## Implemented UI changes

1. Compact drawer width: 76pt → 108pt before panel scaling.
2. Normal app drawer width: 240pt → 310pt before panel scaling.
3. Compact mode footer now presents three vertical optical tiles: Home, Settings, Collapse. A PiP stop tile is appended only while PiP is active.
4. Compact app rows use the scroll viewport width while retaining the 63pt row height and separate close-button action.
5. Normal app rows follow the wider scroll viewport instead of retaining the old 216pt initial frame.
6. The compact icon size default is 50pt (the existing user preference value/range remains supported).
7. Icon glass backings default to enabled for both host and Guest contexts; the setting remains user-controllable.
8. The favorites strip appears only when there are pinned apps and it would not repeat the entire app inventory.
9. FMDockPreviewView now mirrors the live drawer widths, optional favorites header, compact footer count and vertical icon-tile arrangement.
10. The compact panel height budget was raised to keep the expanded footer and up to five app rows visible at normal scale.

No Guest launch, task close, app inventory, stored preference key, pan recognizer, drawer morph state machine, task placement, PiP service, plugin loader, signing, or host-window lifecycle implementation was replaced.

## Regression and build validation

The original build script completed successfully, including the existing regression runners and the added compact/normal drawer layout contract.

The build output log confirms:

- the original core/storage/Guest/tweak/multitask/PiP/launch tests ran without reported failures;
- the native task registry test passed 28/28;
- native startup cancellation passed 11/11;
- side-notch/handle morph geometry passed 569,471 assertions;
- the new FloatingMenu compact/normal layout regression passed;
- Stage 1 static smoke checks passed;
- Clang produced an arm64 Mach-O dynamic library with iOS 16.0 minimum deployment target and iOS 18.5 SDK.

There were compiler warnings (six reported by Clang), but no compiler errors. The output was checked as a Mach-O arm64 dynamic library.

## Build artifact

- Name: LCFloatingMenu.dylib
- Size: 1,132,104 bytes
- SHA-256: 56792b3a11ba668cf9d0d3750969d9193f90421c1e9d1faadb13f090b9f3e6fc
- Install name: @rpath/LCFloatingMenu.dylib
- Code signature: none in the produced artifact; it is unsigned and must go through the intended signing/installation workflow before use.

This rebuild is source-based and is not expected to be byte-for-byte identical to the uploaded original dylib. It is a dylib build, not an IPA.


## Iteration 1 refinement — optional Restart tile

The compact tool column also respects the existing Guest-scoped Restart setting:
- Home is always present.
- Restart appears only outside LC host UI and only when showRestart is enabled (default ON).
- Settings and Collapse remain fixed.
- PiP stop remains conditional on active PiP.

The live footer and FMDockPreviewView use the same action count/order. This reuses the original restart action and preference; it does not add another preference or change host restart behavior.


## Iteration 1 refinement — verified build v2

- Source commit: f67e5eb410e5e35a80be456c0fe6b04d1d0d2ea0
- GitHub Actions: https://github.com/mizd-T/You/actions/runs/47767342973
- Result: success; test and build steps and artifact upload all succeeded.
- Artifact ID: 16036721683
- File: LCFloatingMenu.dylib
- Size: 1,132,056 bytes
- SHA-256: b909db588d761fdb519a43a1a4df341fc7ea858045ff7fdfb22e271be61ddd62
- Format: Mach-O arm64 dynamic library
- Minimum iOS: 16.0
- SDK: 18.5
- Install name: @rpath/LCFloatingMenu.dylib
- Code signature: unsigned

The build includes the optional Guest-only Restart footer action controlled by the existing showRestart preference, and the matching preview layout.

## Iteration 2 — cleaner Liquid Glass controls

- The compact drawer uses the iOS 26+ clear native glass style by default; an explicit saved user choice still takes precedence.
- Removed the extra material backing layer from compact mode so the native glass can sample the real Guest/host content instead of looking like a cloudy opaque pill.
- App icon glass plates are now opt-in (default off); genuine app icons retain their own icon shape and the original 63pt touch row.
- Compact footer actions use a 44pt tile with quieter theme-tinted fill, softer rim and reduced shadow. The fixed footer hit regions are unchanged.
- Normal app rows are more translucent and the compact drawer shadow is lighter.
- Added brief press/release feedback to app rows and footer controls. Reduce Motion avoids the scale animation.
- The Dock settings preview now uses the same 44pt footer tiles and matching material treatment as the live drawer.

No Guest inventory, launch/close callback, favorites identity, scroll range, preference key, task placement, PiP route, plugin assignment or host-window lifecycle was changed.

Status: source and regression expectations updated; a new CI run is required. CI and preview tests do not replace iPhone real-device visual verification.
