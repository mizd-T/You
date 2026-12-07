# LCFloatingMenu 1.0.48 — Gesture and Shape-Morph Analysis

> Evidence: ARM64 Mach-O disassembly of the uploaded LCFloatingMenu-1.0.48.dylib. This report describes static control flow only. The binary has not been loaded into iOS and no runtime interaction test or binary patch has been performed.

## Target integrity

- File: LCFloatingMenu-1.0.48.dylib
- Size: 1,115,672 bytes
- SHA-256: 0d7748e204c04cbc3368428f7816d23151f960777dd896583bdd44ae5e621c09
- Architecture: ARM64, MH_DYLIB
- Relevant code ranges are VM addresses in the image (the Mach-O __TEXT segment has vmaddr 0 and fileoff 0).

## 1. Gesture handler — -[FMManager pan:]

Entry point: 0x4d434; ends before _FMNotchFamilyPath at 0x4e7cc.

### Recognizer states

The handler branches on UIGestureRecognizer.state:

| State | UIKit value | Observed branch responsibility |
|---|---:|---|
| Began | 1 | Start pan transaction, capture touch origin and orb geometry, cancel fading/active animations |
| Changed | 2 | Update inward/vertical travel, pull deformation, drawer morph progress, or edge repositioning |
| Ended | 3 | Resolve edge side/position and settle/commit the active interaction |
| Cancelled | 4 | Enter cancellation cleanup |
| Failed | 5 | Shares the cancellation/failure cleanup branch |

At entry, the handler starts/updates a preference snapshot through _FMBeginPreferenceSnapshotUsingValues, obtains the gesture location in the shared overlay view, and checks that the gesture is still associated with the manager's active orb. It does not treat every pan callback as a new drag.

### Began path

The state-1 path performs a substantial reset/initialization sequence:

1. Stops any active droplet-pull link and restores a partially displaced droplet when needed.
2. Completes or normalizes an already-active drawer morph before beginning a new interaction.
3. Marks the manager as panning and stores the active orb as the weak pan target.
4. Captures a preference snapshot used during the gesture, so geometry is computed against a consistent set of values.
5. Reads the handle style and adaptive-drawer mode, and checks Reduce Motion before choosing animation/morph behavior.
6. Removes stale Core Animation animations from the orb and tagged shape subviews.
7. Captures the pan translation/location, the orb's center and frame, and which screen edge the orb currently occupies.
8. Resets maximum-inward and maximum-vertical travel accumulators, cancels the fade timer, clears the faded state, and restores the orb's visible alpha.

This makes a pan a transaction with a frozen starting geometry/configuration, rather than a sequence of independent frame assignments.

### Changed path

The state-2 path reads both translationInView: and velocityInView: in the overlay coordinate space. It uses the starting edge to interpret horizontal movement as inward/outward, and maintains maximum inward and vertical travel separately.

The handler then chooses among multiple interaction paths:

- droplet deformation: updateDropletPull:offsetY: and applyDropletPull:offsetY:;
- adaptive bead-to-drawer morph: beginDrawerDragFromBead followed by applyMorphProgress:;
- drawer open/close settlement: settleDrawerMorphOpen:velocity:;
- ordinary orb repositioning and fade/preview cleanup.

The presence of separate branches for these paths is direct evidence that the same pan gesture supports more than simple orb movement. The exact path is selected from current handle style, adaptive drawer state, morph state, and gesture travel.

### Ended / repositioning path

When the gesture resolves as a placement drag, the code:

- determines the left/right edge from the orb's horizontal center relative to half of the host window width;
- updates the orb's side and corresponding Dock side;
- computes a vertical placement from the orb center and window height;
- calls FMOrbHandleMetrics to account for the active handle geometry;
- applies safe-area-aware top/bottom bounds before assigning the final center;
- persists the side using docksLeft and the vertical position using orbY;
- redraws immediately when Reduce Motion is enabled, otherwise uses the configured spring animation to settle.

The safe-area calculation includes the current window's safeAreaInsets; this is not just a raw clamp against the full screen bounds.

### Cancellation / failure path

States 4 and 5 route through a separate branch. It clears the panning state, restores the original droplet shape when applicable, cancels an in-progress drawer morph when necessary, restores orb visibility/alpha, and proceeds through common snapshot cleanup. Cancellation should not persist a half-finished drag as a new position.

## 2. Bead-to-drawer morph preparation — prepareDrawerMorph

Entry point: 0x4efbc.

The method first validates the panel and orb references, obtains the panel subview with tag 0x240e, reads its layer mask, and verifies the expected shape-layer type before proceeding. It also requires a valid host window and checks the panel transform before computing morph geometry.

It then calls the geometry helpers:

- _FMOrbHandleMetrics for the active/orb-side and alternate handle metrics;
- _FMPlaceHandles to construct the bead/droplet/drawer geometry parameter sets.

The resulting parameter/state storage corresponds to these FMManager ivars:

| Ivar | Offset | Role |
|---|---:|---|
| _morphBead | 0x0c8 | Closed bead geometry |
| _morphDroplet | 0x130 | Pulled/droplet geometry |
| _morphDrawer | 0x198 | Open drawer geometry |
| _morphRestCenter | 0x200 | Resting orb center |
| _morphShift | 0x210 | Direction/travel displacement |
| _morphProgress | 0x220 | Current normalized progress |
| _morphVelocity | 0x228 | Spring velocity |
| _morphTarget | 0x230 | Target progress (0 or 1) |
| _morphTravel | 0x238 | Available travel distance |
| _morphCommit | 0x240 | Commit threshold |
| _morphFrameAt | 0x248 | Last frame timestamp |
| _morphFrameTick | 0x250 | Last frame interval |
| _morphShownT | 0x258 | Last geometry progress rendered |
| _morphBeadAlpha | 0x260 | Bead/shape opacity state |
| _morphElapsed | 0x270 | Elapsed morph time |
| _morphScale | 0x280 | Scale factor |
| _morphOmega | 0x288 | Spring angular-frequency parameter |
| _morphZeta | 0x290 | Spring damping-ratio parameter |
| _morphTick | 0x298 | Display-link timestamp |
| _morphLink | 0x2a0 | CADisplayLink |

The method can fail early if the required panel, orb, window, or shape mask is unavailable. The caller has explicit fallback paths for that failure.

## 3. Morph progress application — applyMorphProgress:

Entry point: 0x4f760.

The method:

1. Clamps the supplied progress into [0, 1] and stores it.
2. Verifies that the panel's tagged shape mask is a shape layer.
3. Uses CACurrentMediaTime and the last-rendered progress to avoid needlessly rebuilding the path on every callback.
4. Copies the three geometry parameter structures to temporary argument buffers and calls _FMDrawerMorphPath.
5. Opens a CATransaction, disables implicit layer actions, applies the path through _FMSetDrawerOutline, and commits the transaction.
6. Applies a progress-dependent scale and center displacement to the panel.
7. Updates the drawer's reveal/compact transition flags and alpha of relevant panel content, dismiss layer, and orb.

The disabled-actions CATransaction is important: the display-link loop itself controls shape interpolation, so implicit Core Animation interpolation would otherwise layer a second animation over the explicitly calculated geometry.

The panel is not represented by just a changing rounded rectangle. Its mask path and shadow path are both updated by the morph pipeline.

## 4. Geometry interpolation — _FMDrawerMorphPath

Entry point: 0x4fcc4.

This helper accepts three geometry structures (bead, droplet, drawer), panel bounds/orientation values, and normalized progress. Direct disassembly observations:

- Progress is clamped to [0, 1].
- The first transition stage uses a 0.2 progress scale, clamps the normalized stage, and evaluates a cubic smoothstep polynomial of the form t²(3 - 2t) (with its inverse used for the corresponding interpolation weight).
- Further geometry values use smoothstep-style weighting and power shaping; a pow call is present with exponent 1.3.
- The resulting interpolated geometry is passed to _FMNotchFamilyPath.
- The final side selection can instead route to _FMSideNotchPath when the morph is at the terminal path boundary.

This is a staged interpolation among three shape families, rather than direct linear interpolation between the initial and final CGRects.

## 5. Bezier outline — _FMNotchFamilyPath

Entry point: 0x4e7cc.

The helper constructs a UIBezierPath and issues the following path operations in order:

1. moveToPoint:
2. addCurveToPoint:controlPoint1:controlPoint2:
3. addLineToPoint:
4. addCurveToPoint:controlPoint1:controlPoint2:
5. addLineToPoint:
6. addCurveToPoint:controlPoint1:controlPoint2:
7. addLineToPoint:
8. addCurveToPoint:controlPoint1:controlPoint2:
9. closePath

Thus the recovered notch-family contour consists of four cubic Bezier segments connected by straight segments. The control points are calculated from the geometry structure's stored dimensions/curve factors; they are not fixed constants in the path helper.

## 6. Applying mask and shadow — _FMSetDrawerOutline

Entry point: 0x4ffd0.

The method obtains the panel's layer mask and, when that mask is a CAShapeLayer, assigns the newly constructed path. It then iterates the panel's sublayers, identifies the named outline CAShapeLayer, and assigns the same path. Finally it sets the panel layer's shadowPath to the new path.

This keeps the visible clipping contour, explicit outline layer, and shadow silhouette synchronized as the drawer changes shape.

## 7. Spring settlement and display-link loop

### settleDrawerMorphOpen:velocity:

Entry point: 0x51c80.

The method:

- stores the target as 0 (closed) or 1 (open);
- clamps incoming velocity to [-24, +24];
- checks the Reduce Motion setting and system Reduce Motion accessibility preference;
- if animation is bypassed, applies the target progress and finishes immediately;
- otherwise selects spring constants by target, resets elapsed/timestamp state, disables interaction on the panel and dismiss layer while the shape is moving, creates a CADisplayLink, and adds it to the main run loop in NSRunLoopCommonModes.

Decoded double constants referenced by the selector:

| Target | Angular-frequency parameter (omega) | Damping ratio (zeta) |
|---|---:|---:|
| Open (1) | 13.659098493868665 | 0.68 |
| Closed (0) | 15.707963267948966 | 0.82 |

These are the binary's internal spring parameters, not UIKit animation durations.

### morphFrame:

Entry point: 0x51e10.

Each display-link callback reads the timestamp, calculates elapsed frame time (with a fallback step of approximately 1/60 second when there is no usable prior timestamp), and advances the spring state analytically. The under-damped branch uses exp, sin/cos, and the damped natural frequency; the alternate branch handles the other damping regime. It updates stored velocity and progress, calls applyMorphProgress:, then calls finishDrawerMorph when completion thresholds are met.

### endDrawerMorph and finishDrawerMorph

endDrawerMorph invalidates and clears the display link and resets morph lifecycle flags.

finishDrawerMorph then restores hit-testing/accessibility according to the resolved target:
- an open drawer re-enables panel and dismiss-layer interaction and keeps the orb from intercepting the drawer's accessibility interaction;
- a closed drawer follows the removal/restore path and restores normal orb visibility/alpha;
- deferred panel cleanup is completed after the morph state is reset.

## 8. Droplet path and classic slide fallback

The same pan handler also retains a separate droplet interaction path:

- updateDropletPull:offsetY:
- applyDropletPull:offsetY:
- restoreDropletToOriginalAnimated:
- openDrawerFromDroplet
- slideDropletDrawerOpen

The drawer-opening dispatcher morphDrawerOpen: can choose the slide-drawer path when configured style/compatibility/accessibility conditions require it; otherwise it prepares and settles the custom morph. This fallback should remain available in any rebuild.

## 9. UI reconstruction constraints

1. Keep the pan transaction and preference snapshot lifecycle.
2. Preserve separate ordinary reposition, droplet-pull, and bead-to-drawer morph routes.
3. Keep left/right-edge interpretation and safe-area-aware vertical clamping.
4. Preserve the exact persisted keys docksLeft and orbY.
5. Retain cancellation/failure rollback; do not save cancelled gesture positions.
6. Keep the three geometry parameter structures and mask/outline/shadow synchronization.
7. Retain the Reduce Motion branch and CADisplayLink common-mode lifecycle.
8. Preserve the classic slide fallback and its state/accessibility cleanup.

No patched dylib or rebuilt IPA is included in this analysis artifact.
