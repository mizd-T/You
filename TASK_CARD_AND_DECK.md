# LCFloatingMenu 1.0.48 — Task Card and Deck Analysis

> Evidence: ARM64 Mach-O disassembly of LCFloatingMenu-1.0.48.dylib. Static analysis only; no runtime task-switcher session was launched.

## 1. Relevant methods and code locations

| Method | VM address |
|---|---:|
| LCOrbitTaskOverviewController viewDidLoad | 0x1fec8 |
| LCOrbitTaskOverviewController updateLiveGeometry | 0x22d70 |
| LCOrbitTaskOverviewController updateDeck | 0x236bc |
| LCOrbitTaskOverviewController cardPanned: | 0x26390 |
| LCOrbitTaskOverviewController activateCard: | 0x26aa0 |
| LCOrbitTaskOverviewController validateTasks: | 0x29020 |
| LCOrbitTaskPlacement initWithController: | 0x1d5ec |
| LCOrbitTaskPlacement suppressLayerInput | 0x1dbc8 |
| LCOrbitTaskPlacement restore | 0x1ded4 |
| LCOrbitTaskPlacement restoreConstraints | 0x1e228 |

## 2. Task card composition

The controller creates an LCOrbitTaskCard for each task and assigns its owner, index, stable accessibility identifiers, application icon, preview, static poster, and placement.

Recovered card subviews/state:

- preview — clear preview container;
- touchShield — input shield used by the card's gesture setup;
- icon — app icon image view;
- centerIcon — centered icon treatment;
- staticPoster — separate poster/snapshot surface;
- name — app name label;
- placement — LCOrbitTaskPlacement for the original hosted view;
- restingTransform — the card's baseline affine transform.

Direct visual values in viewDidLoad:

| Element | Recovered value/behavior |
|---|---|
| Preview corner radius | 28 pt |
| Preview clipping | enabled |
| Preview background | clear |
| Preview corner curve | set from a continuous/system corner-curve value |
| App icon corner radius | 6 pt |
| Name label font size | 14 pt |
| Static poster border width | 0.5 pt |
| Static poster corner radius | 28 pt |
| Static poster interaction | disabled |

The static-poster view is configured separately from the live preview. If the associated placement has a parent view, the poster is inserted into that parent and stored as the card's staticPoster. When the parent is unavailable, the poster is removed and the card's preview is used as the fallback view. The poster has a rounded surface/border and its own accessibility identifier.

This is not one image view with an app icon overlaid on it. The live preview, poster, touch shield, icon and text are independent components.

## 3. Live geometry synchronization — updateLiveGeometry

The method returns while the controller is restoring. It determines whether the deck is being actively scrolled from scrollingDeck, UIScrollView.isDragging, and UIScrollView.isDecelerating.

For each card, it synchronizes the shadow/view state:

- copies the card view's affine transform to the shadow view;
- copies the card view's center to the shadow;
- adjusts shadow layer zPosition in relation to the card's stacking order;
- mirrors the card view alpha to the shadow.

When the deck is being dragged/decelerated, it uses CGRectIntersectsRect against the viewport to avoid doing the expensive preview geometry work for off-screen cards. Otherwise the method can update all cards.

For a card with a static poster, it converts the preview's bounds from the preview's coordinate space into the poster superview's coordinate space and assigns the resulting frame. It derives a scale-aware transform from preview geometry, updates the preview/poster corner treatment, synchronizes alpha and hidden state, and updates the poster's shadow geometry. The shadow path is built using bezierPathWithRoundedRect:cornerRadius: and assigned to the poster/shadow layer.

This method is therefore a geometry bridge between the original hosted view, the live task preview, its poster fallback, and the card's shadow. It is not merely a cosmetic shadow update.

### Periodic geometry display link

viewDidLoad creates a CADisplayLink targeting updateLiveGeometry, sets preferredFramesPerSecond to the literal value 1, and adds it to the main run loop in NSRunLoopCommonModes. The same update method is also called directly from deck scrolling and card-drag paths.

The one-fps setting is a direct binary fact. Its intent is not confirmed by runtime testing; it should not be silently changed to 60 fps during a visual rewrite. Event-driven calls already refresh geometry during active interactions.

## 4. Deck interpolation — updateDeck

The method exits while restoring or transitioning, when stride is zero, or when there are no cards.

It calculates fractional page position as:

    pageProgress = pages.contentOffset.x / stride

For each card, it calculates its relative page offset from the card index and pageProgress, then stores a resting affine transform. The non-grid and gridPresentation branches use different transform construction paths. During active scrolling/deceleration, the method also gates some work against the visible viewport.

Other observed effects:

- per-card transforms are recomputed from fractional page position rather than only from an integer selected page;
- the current card, neighboring cards, and more distant cards receive different spatial treatment;
- the current card index and frame are used to keep adjacent-card spacing/edge positions consistent;
- icon/name alpha is adjusted as the card moves toward the edge of the viewport;
- the dock/overlay card stack uses z-order and alpha as part of the presentation.

The controller does not rely on UIScrollView.isPagingEnabled. It uses its own stride/page state and snapping logic.

## 5. Card pan — cardPanned:

The handler first verifies that the recognizer's view is an LCOrbitTaskCard. It exits when the controller is restoring or transitioning. It reads translationInView: and velocityInView: in the overview's coordinate space.

### Direction lock

At the beginning of the gesture, it compares absolute vertical velocity with absolute horizontal velocity multiplied by 1.2. The gesture is treated as a vertical card drag only when the vertical component wins that comparison. This is an intentional axis filter to avoid fighting the horizontal page-scroll gesture.

### Drag response

During the active drag, it combines the current vertical translation with dragStartOffset. Positive/downward movement is damped using a rubber-band-style expression based on 0.25 and the preview height:

    dampedOffset = 0.25 * offset / (1 + offset / max(previewHeight, 1))

It concatenates this translation with the card's restingTransform, applies the transform, and calls updateLiveGeometry. This allows the shadow/poster geometry to follow the dragged card.

If a card is already rebounding when a new drag starts, the handler reads the layer's presentationLayer affineTransform and uses it to preserve continuity rather than snapping immediately to the model-layer transform.

### Swipe-to-close

On gesture end, the close path requires all of these conditions:

1. vertical translation is more upward than -8 pt;
2. the absolute vertical travel exceeds the absolute horizontal travel multiplied by 1.12;
3. projected vertical offset crosses approximately -0.93 times the preview height.

The projected offset includes the drag start offset and a velocity projection. The vertical velocity is clamped to [-2200, +1400] pt/s and multiplied by 0.12 seconds before it is added to the dragged offset.

If the projection crosses the threshold, the controller calls closeCard:velocity:. Otherwise it returns the card to its resting transform.

These are the existing binary's thresholds. They are not a recommendation to reuse these exact values in a redesigned interaction without device testing.

### Rebound

When a card should return rather than close, the controller:

- immediately restores the resting transform when Reduce Motion is enabled or the displacement is negligible;
- otherwise creates UISpringTimingParameters with damping ratio 0.84 and a calculated initial velocity;
- creates a UIViewPropertyAnimator with duration 0.32 seconds;
- animates the card back to restingTransform;
- clears rebound state and calls updateDeck and updateLiveGeometry in completion.

## 6. Activation and task lifecycle boundary

activateCard: checks restoring/transitioning state and validates the card index against the current task collection. It then calls expandCard:completion:. The completion uses performTaskAtIndex:close: with close set to false, so selecting a card activates/restores the task rather than closing it.

Card-pan close is a separate path and calls closeCard:velocity:. The visual card cannot decide task destruction by itself; the overview controller owns activation, close-in-place handling, task token removal, and restoration.

LCOrbitTaskPlacement is responsible for preserving and restoring the original app view/controller state, its layer-input state, and eligible external Auto Layout constraints. The visual card surface should not bypass this placement manager.

## 7. Redesign boundary

Safe visual changes can target:

- preview/poster surface material and border;
- card radius, spacing, typography and icon arrangement;
- selected/neighbor card elevation and shadow styling;
- the visual treatment of the center icon and app title;
- transition timing/curve, provided gesture contracts remain intact.

Do not replace:

- separate preview/poster/touch-shield components;
- fractional page-progress calculation and custom snap logic;
- the axis-lock and swipe-close gesture routes;
- periodic and event-driven geometry synchronization;
- task activation/close routing;
- LCOrbitTaskPlacement capture/restore/constraint logic.

No runtime test, source reconstruction, patched dylib, or rebuilt IPA is included.
