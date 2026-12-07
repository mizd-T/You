# LCFloatingMenu 1.0.48 — Static Reverse-Engineering Notes

> Status: static analysis only. No code injection, runtime loading, or binary patching has been performed. Findings below distinguish direct metadata/disassembly evidence from interpretation.

## 1. Target and integrity

- File: `LCFloatingMenu-1.0.48.dylib`
- Size: 1,115,672 bytes
- SHA-256: `0d7748e204c04cbc3368428f7816d23151f960777dd896583bdd44ae5e621c09`
- Format: 64-bit Mach-O, `MH_DYLIB`
- CPU: ARM64, subtype ALL
- Build-version load command: iOS platform, minimum OS 16.0, SDK 18.5
- Load-command count: 23

Linked frameworks/libraries observed: Foundation, UIKit, QuartzCore, CoreGraphics, Security, CoreFoundation, libobjc, and libSystem. The linked-framework list does not include SwiftUI; the recovered settings and menu view classes are UIKit-based.

## 2. Reverse-engineering method and confidence

The analysis inspected Mach-O load commands and sections, Objective-C class/method/property/ivar metadata, constant strings, and ARM64 disassembly. The file retains Objective-C metadata: 55 class-list entries were decoded. The following selector counts were recovered directly from method lists:

| Class | Methods |
|---|---:|
| FMManager | 296 |
| LCOrbitTaskOverviewController | 119 |
| FMDockSettingsController | 60 |
| FMSettingsRootController | 52 |
| LCOrbitTaskPlacement | 43 |
| LCOrbitSharedTweaksViewController | 41 |
| FMDockPreviewView | 33 |
| LCOrbitAutomaticPiP | 29 |
| FMSettingsSectionController | 22 |
| LCOrbitTaskCard | 22 |
| TCAppSelectionController | 21 |
| TCPluginDetailController | 21 |
| LCOrbitGitHubAssetDelegate | 20 |

A method name and type encoding establish the interface shape, not the complete original source. ARM64 disassembly was used to verify selected implementations and call paths.

## 3. Floating orb and menu — FMManager

### Orb construction

The implementation of `-[FMManager drawOrb]` creates a custom button and configures:

- frame and side placement;
- theme-derived colors and shadow;
- a custom backdrop layer;
- a glass view through `glass:radius:strong:`;
- a custom side-notch mask and capsule layer;
- opacity/fade state and update indicator;
- accessibility label, hint, traits, and hidden-element state;
- tap and long-press recognizers.

The helper functions `_FMAddOrbBackdrop`, `_FMApplySideNotch`, and `_FMAddOrbCapsule` are present in the disassembly. The backdrop helper creates gradient layers and masks; the side-notch helper builds a path, applies it as a layer mask, and also uses the path as a shadow path.

### Drawer / morph animation

The following methods are present and their call paths were checked:

- `prepareDrawerMorph`
- `applyMorphProgress:`
- `beginDrawerDragFromBead`
- `settleDrawerMorphOpen:velocity:`
- `commitDrawerOpen`
- `commitDrawerClose`

The manager stores separate geometry parameter structures for bead, droplet, and drawer morph states. The preview class exposes corresponding bead/droplet/drawer parameter structures, each containing edge and curve values. The progress path updates layer masks/paths, transforms, alpha, and shadow paths. This is a custom shape-morph implementation rather than a simple translate-only presentation.

### Main menu panel

`buildPanel` obtains the window bounds and safe-area insets, calculates content scale/header/footer dimensions, constructs the panel and dismiss layer, installs the glass/background treatment, and builds a scrolling content hierarchy. It calls `buildAppHeader:` and `buildAppFooter:`, creates the app-row stack, and restores separate app/settings scroll offsets. Pinned apps and the visible app list are consulted when the panel is built.

## 4. Glass material compatibility

The implementation `glass:radius:strong:` was inspected at ARM64 instruction level.

Observed behavior:

1. Creates a clear-background view, applies the selected interface appearance, and sets corner radius/clipping.
2. On iOS 26 or later, dynamically looks up `UIGlassEffect` using `NSClassFromString` and checks the relevant selectors before using it.
3. If that path is unavailable, constructs a `UIBlurEffect` with an appearance-dependent style.
4. Checks `UIAccessibilityIsReduceTransparencyEnabled` and adds a themed overlay when the accessibility setting requires it.
5. Applies additional theme/tint overlays according to the appearance and preferences.

This means the current implementation already has a compatibility fallback. A visual redesign should preserve this branch structure rather than replacing the material with a single unconditional blur.

## 5. Dock / edge-drawer preview

### FMDockPreviewView

The recovered ivars include:

- views: `scene`, `drawer`, `glass`, `content`, `bead`, `edge`;
- collections: `popItems`, `popDividers`, `favorites`;
- state: `open`, `revealed`, `started`, `faded`, `compact`, `left`, `dirty`;
- geometry: `beadParams`, `dropletParams`, `drawerParams`;
- motion: `progress`, `velocity`, `omega`, `zeta`, `outlineProgress`, `tick`, `elapsed`;
- lifecycle: `CADisplayLink`, fade timer, height constraint, and toggle callback.

Important verified methods include `build`, `buildContents`, `placeScene`, `applyProgress:`, `setOpen:animated:`, `scheduleFade`, `wake`, and `stopLink`.

The build path reads ordered apps and renders icon/footer tiles into the preview. Open/close behavior can use a display link and a spring animation. It checks Reduce Motion and avoids the animated path when appropriate.

**Interpretation:** this “Dock” preview is specifically an edge bead + droplet + drawer interaction, not merely a conventional bottom app dock. The ivars and morph structures directly support this interpretation.

### FMDockSettingsController

Recovered ivars include preview, segmented state control, scroll view, stack view, preview-height constraint, body rows, group stacks, chevrons, headers, handle note, gradient backdrop, and open-group state.

The method `addGroup:` maps four group indices to:

| Group index | Builder |
|---:|---|
| 0 | `addPositionRows:` |
| 1 | `addHandleRows:` |
| 2 | `addOpacityRows:` |
| 3 | `addTrayRows:` |

The controller uses a vertical `UIStackView`; its rebuild path sets stack spacing to 20 points and constrains the content 16 points from the horizontal edges and 24 points from the top/bottom of the scroll content. The group header uses SF Symbols and semibold text. The reusable card helper uses continuous corner curves and clips its contents; the corner radius is selected according to OS version.

The opacity group directly references preference keys including `idleAlpha`, `fadeDelay`, and `fadedOpacity`. Other preference keys found in the constant-string section include:

`menuExtension`, `menuCornerRadius`, `menuCurveSoftness`, `menuCompactIconSize`, `menuListIconSize`, `menuTopPadding`, `orbHandleStyle`, `orbHandleReach`, `orbHandleLength`, `orbCapsuleCorner`, `orbSoftness`, `orbGlowLength`, `orbGlowBrightness`, `orbSnapDuration`, `orbSnapDamping`, `fadeDelay`, `fadedOpacity`, `popAnimation`, `iconFrame`, `previewFollowsMode`, `orbScale`, `orbWidth`, `orbY`, `roundOrb`, `autoFade`, `haptic`, `hapticStrength`, `compactRestart`, `compactMode`, `panelScale`, `glassTint`, `clearGlass`, and `preferDarkIcons`.

These keys show that visual behavior is preference-driven; they should be preserved when rebuilding the UI.

## 6. Other functional subsystems

The same library also contains task/multitasking and plugin-management code. Recovered classes include:

- task presentation: `LCOrbitTaskOverviewController`, `LCOrbitTaskCard`, `LCOrbitTaskPlacement`, `LCOrbitTaskWindow`, `LCOrbitDockLaunchCover`;
- overlay and coordination: `LCOrbitOverlayManager`, `LCOrbitOverlayViewController`, `LCOrbitEventBus`, `LCOrbitContext`;
- PiP: `LCOrbitAutomaticPiP`, `LCOrbitAutomaticPiPDelegate`;
- storage/preferences: `LCOrbitStorage`, `LCOrbitPreferences`, `FMPreferenceSnapshot`;
- themes and app/plugin UI: `TCTheme`, `TCAppSelectionController`, `TCAppListController`, `TCPluginDetailController`, `LCOrbitSharedTweaksViewController`;
- update/GitHub support: `LCOrbitGitHub`, `LCOrbitGitHubAssetDelegate`, `LCOrbitUpdateRelease`, `LCOrbitPluginUpdater`, `LCOrbitTweakSync`.

This is important for scope control: the dylib contains more than presentation code. A UI redesign must not remove task switching, PiP, plugin/update, storage, or guest lifecycle behavior.

## 7. Safe next steps

1. Produce a more complete class/interface dump for the UI-facing classes, preserving raw type encodings alongside readable declarations.
2. Map every settings control to its preference key, default, range, visibility condition, and change callback.
3. Build a view-hierarchy and transition map for orb → drawer → app content → settings.
4. Only after source/build inputs are available, implement visual changes in source and run an install/test cycle.

No binary patch is included in this report. Directly editing machine instructions or Objective-C metadata without a reproducible build and runtime tests would risk breaking the menu, gestures, or multitasking integration.


## 8. Dock settings — recovered control mapping

This section was added after decoding the constant Objective-C dictionary and array objects referenced by \`FMDockOption\`, then cross-checking the values against \`addPositionRows:\`, \`addHandleRows:\`, \`addOpacityRows:\`, \`addTrayRows:\`, \`whenHolds:\`, and the change handlers.

### Group headings

The group title array is directly recoverable:

| Group index | Chinese heading | SF Symbol |
|---:|---|---|
| 0 | 回弹 | \`arrow.left.and.right\` |
| 1 | 微珠 | \`capsule.portrait\` |
| 2 | 透明度 | \`circle.lefthalf.filled\` |
| 3 | 展开栏 | \`square.grid.2x2\` |

### Group 0 — 回弹

| Control | Preference key | Default | Minimum | Maximum | Step | Unit |
|---|---|---:|---:|---:|---:|---|
| 吸边动画时长 | \`orbSnapDuration\` | 0.34 | 0.20 | 0.65 | 0.01 | 秒 |
| 吸边回弹阻尼 | \`orbSnapDamping\` | 0.78 | 0.65 | 1.00 | 0.01 | % |

Both are added unconditionally to group 0 by \`addPositionRows:\`.

### Group 1 — 微珠

The mode selector has three exact item titles: \`胶囊\`, \`水滴\`, \`拉动水滴\`. The selector is a composite control, not a simple one-key enum:

- \`orbHandleStyle\` is read as a floating-point preference.
- \`orbDropletPull\` is read as a Boolean preference.
- The selected segment is 2 when \`orbDropletPull\` is true; otherwise it is 1 when \`orbHandleStyle >= 0.5\`, or 0 when it is below 0.5.
- The selector uses the UI routing key \`orbHandleCombined\`; the segment-change handler writes the underlying preferences.

| Control | Preference key | Default | Minimum | Maximum | Step | Unit | Visibility |
|---|---|---:|---:|---:|---:|---|---|
| 凸出宽度 | \`orbHandleReach\` | 22 | 14 | 34 | 1 | 点 | Always |
| 凹角弧度 | \`orbDropletCurve\` | 1.00 | 0.40 | 2.00 | 0.05 | % | Droplet mode |
| 上下延长度 | \`orbDropletExtend\` | 1.00 | 0.40 | 2.50 | 0.05 | % | Droplet mode |
| 底座厚度 | \`orbDropletBase\` | 0 | 0 | 16 | 1 | 点 | Droplet mode |
| 长度 | \`orbHandleLength\` | 80 | 56 | 140 | 2 | 点 | Always |
| 圆角 | \`orbCapsuleCorner\` | 0.83 | 0.55 | 1.00 | 0.01 | % | Capsule mode |
| 柔和度 | \`orbSoftness\` | 1.00 | 0.40 | 1.60 | 0.05 | % | Always |
| 背景散光长度 | \`orbGlowLength\` | 56 | 0 | 100 | 1 | 点 | Always |
| 背景散光亮度 | \`orbGlowBrightness\` | 0.16 | 0 | 0.35 | 0.01 | % | Always |

Additional controls directly seen in \`addHandleRows:\`:

- \`glowLine\` switch, title \`发光呼吸灯\`, default ON.
- \`redBreathingLight\` switch, title \`红色呼吸灯\`, default ON, conditional visibility code 4.
- \`blueBreathingLight\` switch, title \`装饰呼吸灯\`, default OFF.
- \`orbGlowColor\` color row, title \`呼吸灯颜色\`, default hex \`#3899FF\`.

The method also creates a contextual explanatory note below these controls. The \`whenHolds:\` implementation establishes the following conditions: condition 1 means \`orbHandleStyle < 0.5\`; condition 2 means \`orbHandleStyle >= 0.5\`; condition 3 means \`idleFade\` is enabled; condition 4 means the system is not using the adaptive switcher and \`compactMode\` is enabled; condition 5 means the system is not using the adaptive switcher and \`compactMode\` is disabled; condition 6 means the adaptive switcher is active.

### Group 2 — 透明度

| Control | Preference key | Default | Minimum | Maximum | Step | Unit | Visibility |
|---|---|---:|---:|---:|---:|---|---|
| 平时的透明度 | \`idleAlpha\` | 0.72 | 0.25 | 1.00 | 0.05 | % | Always |
| 停手多久后淡化 | \`fadeDelay\` | 5 | 2 | 15 | 1 | 秒 | When \`idleFade\` is ON |
| 淡化后的透明度 | \`fadedOpacity\` | 0.20 | 0.05 | 0.60 | 0.05 | % | When \`idleFade\` is ON |

The switch \`idleFade\`, title \`停手后自动淡化\`, defaults to ON. Its explanatory text says that the collapsed bead gradually fades after inactivity and returns to full visibility on touch. The two fade controls are attached with visibility condition 3, which is verified to evaluate \`idleFade\`.

### Group 3 — 展开栏

The following slider dictionaries were decoded from the static option tables:

| Control | Preference key | Default | Minimum | Maximum | Step | Unit | Visibility |
|---|---|---:|---:|---:|---:|---|---|
| 弹出菜单缩放 | \`panelScale\` | 1.00 | 0.50 | 1.20 | 0.05 | % | Always |
| 上方留白 | \`menuTopPadding\` | 0 | -16 | 40 | 1 | 点 | Always |
| 上下延展长度 | \`menuExtension\` | 28 | 12 | 44 | 1 | 点 | Always |
| 外框圆角半径 | \`menuCornerRadius\` | 26 | 8 | 36 | 1 | 点 | Always |
| 凹角弧度 | \`menuCurveSoftness\` | 0.64 | 0.20 | 0.90 | 0.01 | % | Always |
| 图标模式图标大小 | \`menuCompactIconSize\` | 46 | 28 | 50 | 1 | 点 | \`when=4\` |
| 列表模式图标大小 | \`menuListIconSize\` | 36 | 24 | 44 | 1 | 点 | \`when=5\` |
| 自适应 Dock 图标大小 | \`adaptiveDockIconSize\` | 36 | 24 | 50 | 1 | 点 | \`when=6\` |

Other controls identified in \`addTrayRows:\` include:

- \`compactMode\` switch, title \`精简模式（单列图标）\`, default OFF.
- Three-segment \`popAnimation\` control with exact options \`逐个\`, \`一起\`, \`关\`.
- On iOS 26 and later, a two-segment \`clearGlass\` material control with exact options \`标准玻璃\`, \`透明玻璃\`.
- \`glassTint\` slider: default 0, range 0–0.15, step 0.01, title \`玻璃主题着色增强\`.

The binary also contains switch rows titled \`图标玻璃底座\`, \`上方常规圆角\`, and \`预览底色跟随深浅\`. Their literal key arguments are not all conventional preference identifiers in the recovered string data, so they are deliberately not normalized to similarly named strings without further call-site tracing.

### Persistence, clamping, and refresh behavior

The slider callback reads the selected option dictionary's \`step\`, \`min\`, \`max\`, and \`key\` fields. It rounds the incoming slider value to the nearest step, clamps it to the min/max interval, updates the displayed and accessibility value, stages the value with \`FMStagePreference\`, reloads the preview, and schedules a commit.

The delayed commit uses \`performSelector:withObject:afterDelay:\` with a 0.18-second delay. \`commitStagedSlider\` calls \`FMCommitStagedPreferences\` and then invokes the \`dockSettingsChanged\` callback when present.

Switch changes write immediately through \`_SetPref\`, then update conditional row visibility, reload the preview, and invoke the callback. The segment-change path updates the relevant underlying preferences and similarly refreshes the preview and callback. This distinction matters for a UI rewrite: keep slider staging/debouncing and immediate switch commits intact.


## 9. Multitasking overview — recovered interaction and lifecycle

### View setup and deck paging

\`LCOrbitTaskOverviewController viewDidLoad\` builds the overview as a UIKit controller:

- The root view has a clear background and is marked as a modal accessibility view.
- \`pages\` is a \`UIScrollView\` with the controller as delegate, clipping enabled, horizontal indicator hidden, fast deceleration, directional lock enabled, bounce disabled, content-inset adjustment set to \`never\`, and zero content/indicator insets.
- Page snapping is custom; the scroll view is not configured with \`isPagingEnabled\`. The controller tracks \`stride\`, \`cardsPerPage\`, \`selectedIndex\`, and \`dragStartPage\`, and chooses the snap target itself in the scroll delegate callbacks.
- When the task list is empty, an accessibility-identified centered empty label is created.
- When app entries exist, a Dock view is built with a continuous 19-point corner radius, clipping, and a 0.5-point border. A separate Dock scroll view and Dock glass view are maintained.
- Task cards are assembled with preview, icon, name, touch-shield, placement, static-poster, center-icon, and owner/index references. Tap, pan, and accessibility actions route back through the overview controller.
- A display link is installed for live-geometry updates and configured with a preferred frame rate.

### Card/deck layout

\`updateDeck\` is the central layout pass. It exits while restoring or transitioning and also requires a non-zero \`stride\` and a non-empty card collection. It derives fractional page position from \`pages.contentOffset / stride\`, updates each card's resting transform from its index relative to the current page, and adjusts card z-order, poster alpha, icon/name presentation, and geometry while the deck moves. The layout has a separate \`gridPresentation\` branch; this is not one fixed static card arrangement.

The controller also has explicit methods for \`selectPage:\`, \`alignPreviewOfCard:toFrame:\`, \`expandedFrameForCard:\`, and \`updateLiveGeometry\`. These are separate from the settings Dock preview and must be preserved as a distinct multitasking surface.

### Tap, dismiss, and accessibility behavior

- \`cardTapped:\` routes to \`activateCard:\`.
- \`activateCard:\` validates the card index against the task collection, then calls \`expandCard:completion:\`. Its completion routes to \`performTaskAtIndex:close:\` with \`close = false\`, so activating a card selects/restores that task rather than closing it.
- \`LCOrbitTaskCard accessibilityActivate\` routes through its weak \`owner\` to \`activateCard:\`.
- \`backgroundTapped:\` routes to \`dismissAnimatedWithHome\`.
- The overview exposes \`accessibilityPerformEscape\` and custom accessibility actions; these should not be lost in a visual rewrite.

### Dragging and snapping

The page scroll view uses a fast deceleration rate but has no built-in paging. \`scrollViewWillEndDragging:withVelocity:targetContentOffset:\` calculates the target page from the controller's stride, current offset, selected index, and cards-per-page. The end-drag/deceleration callbacks clear the \`scrollingDeck\` state and settle/update the deck. Reduce Motion is checked before animated correction.

The card pan handler rejects interaction while restoring or transitioning. It distinguishes deck scrolling from card dragging using gesture direction/velocity, applies a damped transform while the card is dragged, updates live geometry, and either closes the card or returns it with a spring rebound. The swipe-to-close path uses a projected vertical offset; the disassembly references a threshold of approximately 23% of the card preview height, with velocity projected into the offset. The rebound path uses a spring damping ratio of 0.84 and a 0.32-second property animator. Treat these as current binary behavior, not recommended new design values.

### Transition timing and Reduce Motion

\`runTransitionWithDuration:damping:velocity:animations:completion:\` marks the controller as transitioning and disables scrolling while a transition is active. When Reduce Motion is off, it builds \`UISpringTimingParameters\` from the supplied damping ratio and initial velocity, creates a \`UIViewPropertyAnimator\` with the supplied duration, installs animation and completion blocks, and starts the animator. When Reduce Motion is enabled, it bypasses the spring animator path and directly invokes the completion block.

The swipe-close transition call site supplies a 0.30-second duration and damping ratio 1.0. Its initial velocity is normalized by the preview's converted screen-space position and clamped to the 0–5 range before being passed to the transition helper.

### Original app view restoration — LCOrbitTaskPlacement

\`LCOrbitTaskPlacement\` is not a cosmetic helper; it records and restores the original app view state. The restore path writes back:

- hidden state, user-interaction enabled state, and accessibility-elements-hidden state;
- transform, center, alpha, and clips-to-bounds;
- layer corner curve, corner radius, and z-position;
- saved layer-input state, including dynamically resolved selectors.

The placement also keeps external Auto Layout constraints. \`restoreConstraints\` walks those constraints, verifies the owning/related views and window relationships, and reactivates eligible constraints. \`suppressLayerInput\` calls the layer-input suppression helpers (including a remote-layer path) while the overview is presented.

### Task-list validation and teardown

\`validateTasks:\` consults the current host scene, coordinate space, app list, adaptive/native task-window modes, and the running-task provider. It reconciles cards and task entries, checks placement/controller/view relationships, and suppresses layer input for active placements as needed.

\`stopAndRestore\` is the teardown counterpart: it invalidates the display link, removes observers, stops entrance/transition/rebound animators, removes the backdrop, resets card static posters, restores saved placements and constraints, restores the first responder where possible, and clears placement tracking.

**UI-redesign constraint:** do not replace the overview with a visually similar static card grid or bypass the placement manager. The existing implementation coordinates the original app windows, remote layer input, Auto Layout constraints, accessibility, the host scene, live geometry, and task lifecycle. A safe redesign must preserve these contracts and only change the visual presentation layer.


## 10. Main floating menu and app list — recovered UI structure

### Orb geometry and interaction

\`orbWidth\` and \`orbHeight\` do not return a fixed AssistiveTouch-like circle size. Both call \`_FMOrbHandleMetrics\`; that helper reads the handle style and multiple style preferences, including the reach/handle/capsule/droplet values, and writes a mode-specific geometry structure. The orb is positioned by \`orbFrame\` relative to the host window bounds and safe-area insets:

- top clearance is at least 25 points and otherwise follows the top safe-area inset plus 6 points;
- bottom clearance is at least 24 points and otherwise follows the bottom safe-area inset plus 8 points;
- the saved vertical position is clamped between the resulting safe-area limits;
- horizontal placement follows the left/right edge preference.

\`drawOrb\` creates a custom \`UIButton\`, removes any previous tagged orb views, applies the current frame, shadow, glass subview and shape layers, then adds the update indicator. It sets accessibility label/hint/traits and installs tap, double-tap/hold-related gesture handling. The button's normal opacity and faded state are tracked independently; when the panel is open the orb is made non-interactive/hidden from accessibility as appropriate.

### Main panel layout

\`buildPanel\` is a responsive UIKit composition, not a single fixed-size view. The method reads window bounds and safe-area insets, current menu page, visible-app count, pinned-app count, PiP state, host-UI state, and style preferences before it creates the panel.

Directly recovered layout behavior:

- \`panelContentScale\` is clamped to the 0.50–1.20 interval; when available height is constrained, the sizing path iteratively reduces the scale rather than allowing the panel to run off-screen.
- Top clearance uses \`max(topSafeArea + 6, 25)\`; bottom clearance uses \`max(bottomSafeArea + 10, 26)\`.
- \`menuHeaderDepth\` returns 58 points.
- \`taskCloseSize\` derives a 48-point target adjusted by the inverse of content scale (with a 0.5 lower bound on the scale); \`appRowHeight\` is at least 56 points.
- The panel glass/background is created through the shared \`glass:radius:strong:\` material helper. The panel shadow and corner treatment are separate from the content stack.
- A vertical \`UIStackView\` is used inside the scrollable content. Its spacing is 10 points. The scroll content is constrained to its \`contentLayoutGuide\` on all four edges and its width is tied to the \`frameLayoutGuide\`.
- The apps page and settings page are built separately. Their scroll offsets are captured/restored independently when navigating between them.
- Header visibility and footer height are calculated from the current page and available layout space, rather than being hard-coded as always visible.

### App list and pinned-app header

\`buildAppHeader:\` lays out pinned apps as individual icon tiles, using \`pinnedApps\`, the current panel bounds, and \`menuHeadroom:\` to calculate the tile frames. The header tiles are tracked and removed/rebuilt when the panel is rebuilt. Each tile has its own launch action and accessibility label/traits.

\`appPage:\` builds the visible app list and handles hidden-app expansion/collapse. It calls the compact or standard hidden-app stack/collapse-bar builders based on the selected presentation, then creates app rows through \`appRow:\`. App ordering and filtering are separated into \`orderedAppsForMenu\`, \`visibleApps\`, \`pinnedApps\`, and \`unavailableFavorites\`.

The footer is generated by \`buildAppFooter:\` from a dynamic action list. Its available actions depend on state such as PiP activity, host-UI status, enablement, and the selected side. The footer uses individually accessible buttons, custom corner/border treatments, and a separate footer-height calculation.

### Reusable row styles and typography

| UI element | Recovered styling |
|---|---|
| Main section title | 22-point bold |
| Main section subtitle | 12-point regular, theme secondary color |
| Title/subtitle spacing | 8 points |
| App row | 13-point medium title; 17-point corner radius; minimum row height 56 points |
| App close control | 18-point SF Symbol, system red tint |
| Generic action row | 18-point SF Symbol; 14-point medium title; theme-derived background/border |
| Main vertical stack | 10-point spacing |

The shared row helper uses theme colors and a rounded card surface, while app rows use a separate layout with app icon, guest/running state, title, and close button. This means a redesign should not flatten all rows into one generic card: app launch rows and action/settings rows are intentionally different components.

### Main-menu state that a redesign must preserve

The UI is driven by app inventory and runtime state, not just view properties. Important separate paths include app ordering/visibility/favorites, pinned tiles, hidden-app disclosure, app launch/close, task switching, PiP state, host UI compatibility, settings navigation, update state, and independent scroll restoration.

**Design implication:** visual work can be concentrated in the orb shape/material, panel surface, header tiles, app rows, footer controls, and spacing/typography. Keep the existing app inventory, launch/close actions, pinned/hidden logic, settings routing, gesture recognizers, accessibility metadata, and per-page scroll restoration intact.


## 11. FMManager preference dispatch — verified from ARM64 call sites

This section records control tags and preference routing decoded from the implementations of \`settingsPage:\`, \`perAppPage:\`, \`switchChanged:\`, \`sliderChanged:\`, \`hapticSliderReleased:\`, and the shared preference helpers. The tags are UIKit control tags, not persistent preference names.

### Preference backend

The common helpers \`_BoolPref\`, \`_FloatPref\`, and \`_SetPref\` all route the requested key through \`LCOrbitCore key:forModule:\` with the module name \`LCFloatingMenu\`.

- \`_BoolPref\` obtains the module-scoped key, checks the current staged/shared preference dictionary, then reads the host preferences dictionary when no staged value is available. It converts the stored value with \`boolValue\`; the caller-supplied default is used when the key is absent.
- \`_FloatPref\` follows the same module-scoped lookup path and converts a found value with \`doubleValue\`; the supplied default is retained when no value is found.
- \`_SetPref\` obtains the module-scoped key and writes the value into the host preference dictionary. If the host reports \`lastError\`, it posts \`LCOrbitConfigurationWriteFailed\` with the error under user-info key \`error\`.

This is a host-managed configuration interface. Replacing it with direct \`NSUserDefaults\` writes would change the storage contract and is not a safe UI-only refactor.

### Main settings page controls

The top of \`settingsPage:\` builds a settings section, navigation row, then the \`基础交互\` section. The following direct call-site mappings were recovered:

| Control title | Preference key | Default | Control tag | Verified behavior |
|---|---|---:|---:|---|
| 最近打开的 App 置顶 | \`recentAppsFirst\` | OFF | 20 | When enabled, resets the app scroll offset and remembers the current app |
| 切换前二次确认 | \`confirm\` | ON | 2 | Stored as a module preference |
| 显示重启按钮 | \`showRestart\` | caller-dependent | 3 | Stored as a module preference; redraw is requested |

The haptic strength control is built separately by \`settingHapticSlider:\`, rather than by the generic switch-row helper.

### Switch handler tag map

\`switchChanged:\` dispatches by the control's integer tag. The following mappings are directly supported by the branch table, literal keys, and per-app UI call sites:

| Tag | Persistent key | Scope / meaning |
|---:|---|---|
| 1 | \`haptic\` | Global haptic feedback enabled state |
| 2 | \`confirm\` | Confirm before switching |
| 3 | \`showRestart\` | Show restart action |
| 4 | \`appEnabled.%@\` | Per-Guest switch confirmation; Guest identifier is substituted into the key |
| 7 | \`override.%@\` | Per-Guest “启用独立设置” switch |
| 8 | \`doubleTap.%@\` | Per-Guest “双击展开（游戏防误触）” |
| 20 | \`recentAppsFirst\` | Put recently opened apps first |
| 22 | \`unlockOrientation\` | Enable orientation-unlock hook |
| 23 | \`keepScreenAwake\` | Keep screen awake |
| 24 | \`lockBanRightLandscape\` | Block right-landscape orientation |
| 25 | \`autoCheckUpdate\` | Automatic update checking |
| 26 | \`autoLaunchLastApp\` | Launch the previously selected app |
| 27 | \`adaptiveActivePreviewOnly\` | Adaptive task-preview preference |

Additional non-standard path:

- Tag 19 does not call \`_SetPref\`. It calls the host module's \`setEnabled:error:\` method. On failure, the UI switch is restored from the host's actual enabled state and an error message is shown; the settings UI is then refreshed.
- Tags not mapped by the switch dispatch table fall through without writing a preference in this method. This does not prove those tags are unused elsewhere.

### Switch side effects

The switch handler performs extra work for selected tags, so preserving only the preference write is insufficient:

- Tag 20: when turned on, resets the app list scroll position and calls \`rememberCurrentApp\`.
- Tag 23: invokes \`syncScreenAwakeState\`.
- Tag 25: calls \`syncAutomaticUpdateTimer\`; when enabled it checks for an orb update, and when disabled it clears the update-available state and redraws the indicator. It also refreshes the orb preview.
- Tags 3, 7, and 8 request a menu redraw after the switch changes.
- Tags 23, 24, 26, and 27 append state-change events to the event log.
- Tag 19 refreshes the settings UI after applying the host enable/disable operation.

### Per-Guest settings page

\`perAppPage:\` constructs keys by concatenating the active Guest identifier:

| Row title | Key pattern | Default / behavior | Tag |
|---|---|---|---:|
| 启用独立设置 | \`override.<guestIdentifier>\` | OFF by default | 7 |
| 当前 App 微珠透明度 | \`appAlpha.<guestIdentifier>\` | Defaults from the global \`idleAlpha\` path | 12 |
| 双击展开（游戏防误触） | \`doubleTap.<guestIdentifier>\` | OFF by default | 8 |
| 当前 App 切换前确认 | \`appEnabled.<guestIdentifier>\` | Uses the global \`confirm\` setting as its initial default | 4 |

The alpha slider handler writes the per-Guest float preference, refreshes the orb preview, then selects the Guest-specific alpha when \`override.<guestIdentifier>\` is enabled; otherwise it uses the global \`idleAlpha\` value. It applies the resulting alpha to the orb view. This is evidence that the “独立设置” switch gates the per-App alpha override, not a separate copy of every global preference.

### Slider event lifecycle

Three slider tags are handled in \`sliderChanged:\`:

- Tag 12: per-Guest alpha. Writes \`appAlpha.<guestIdentifier>\` as a float, refreshes the preview, then applies the effective alpha using the override/global fallback described above.
- Tag 0x70 (112): adaptive Dock bottom gap. Clamps the value to 0–80, rounds to an integer, writes \`adaptiveDockBottomGap\`, and appends an event.
- Tag 0x71 (113): updates the haptic slider percentage label while dragging. The displayed percentage is clamped to 0–100 and rounded in 5% increments; this path is presentation-only.

The haptic release handler is separate:

1. Clamps the slider to 0–1 and rounds it to 0.05 increments.
2. Stages \`hapticStrength\` using \`_FMStagePreference\`.
3. Writes \`haptic\` as \`strength > 0\`.
4. Calls \`_FMCommitStagedPreferences\`.
5. If the effective haptic strength is above zero, creates a \`UIImpactFeedbackGenerator\` and triggers a preview impact with the selected intensity.

### Staged preference commit

\`_FMStagePreference\` stores values in a staging dictionary under a module-scoped key from \`LCOrbitCore key:forModule:\`. \`_FMCommitStagedPreferences\` copies and clears that staging dictionary, transfers each staged entry into the host preferences dictionary, and checks the host's \`lastError\`. A failure is posted through \`NSNotificationCenter\` as \`LCOrbitConfigurationWriteFailed\` with \`error\` in userInfo.

**Implementation constraint:** keep the host module name, module-scoped key conversion, staging dictionary, commit path, error notification, and each control's special side effects. They are functional contracts, not presentation details.


## 12. Behavior category — exact multitasking controls and mode values

The \`populateSettingsCategory:stack:\` implementation branches on the category key \`behavior\`. This section records the actual row construction and segment arrays, rather than inferring choices from handler names.

### Multitasking section and master enable

The first behavior group is titled \`多任务\`, with the description:

\`开启后切换 App 会保留其他任务；子任务不需要单独启用微珠。\`

It contains the \`开启多任务\` switch. Its control tag is 19 and its change handler routes to the host module's \`setEnabled:error:\` path (see Section 11); it does not write a normal Boolean key via \`_SetPref\`.

### Task-switcher mode selector

The next group is \`多任务切换模式\`, with description:

\`iPhone 和 iPad 都可选用阶梯卡片或 iPad 布局。iPad 布局在支持多窗口时交给系统，单窗口宿主中以 LC 网格呈现。\`

The exact segment items decoded from the static array passed to \`initWithItems:\` are:

| Segment index | Display title | Stored mode |
|---:|---|---:|
| 0 | 系统（LC） | 0 |
| 1 | 微珠 | 1 |
| 2 | 自适应 | 2 |

The settings control initially selects index 2 when \`usesAdaptiveSwitcher\` is true. Otherwise it selects index 0 when \`usesSystemMenu\` is true, or index 1 when it is false.

The setter implementation persists the value under \`LCFloatingMenu.taskSwitcherMode\`. Internally, \`setUseSystemMenu:error:\` stores 0 for system mode and 1 for the non-system mode; \`setUseAdaptiveSwitcher:error:\` stores 2. The UI's three choices therefore correspond to one shared integer mode, not three unrelated toggles.

### Adaptive presentation selector

The \`自适应任务切换呈现方式\` selector is built only when adaptive mode is active. Its exact segment titles are:

| Segment index | Display title | Stored value |
|---:|---|---:|
| 0 | iPhone | 0 |
| 1 | iPad | 1 |

The value is persisted under \`LCFloatingMenu.taskSwitcherPresentation\`. The setter accepts only values 0 and 1, requires the main thread and host UI, writes the host preference dictionary, and checks the host's \`lastError\`.

### Adaptive-only controls

When the adaptive switcher is active and native task windows are not in use, the behavior page adds:

| Control | Key | Default | Range | Tag |
|---|---|---:|---:|---:|
| 仅当前任务显示实时画面 | \`adaptiveActivePreviewOnly\` | OFF | Boolean | 27 |
| 距底部距离 | \`adaptiveDockBottomGap\` | 4 | 0–80 | 112 / 0x70 |

The Dock-gap slider is integer-rounded by \`sliderChanged:\`. Its explanatory note says that increasing the slider moves the Dock upward, 0 places it closest to the bottom safe area, and the new position takes effect after reopening the task switcher.

When \`usesNativeTaskWindows\` is true, this custom adaptive Dock group is omitted because the native multiwindow host path is used instead.

### Screen and orientation section

The same behavior category includes a \`屏幕与旋转\` section and these controls:

| Display title | Preference key | Default | Tag |
|---|---|---:|---:|
| 左横屏自适应 | \`unlockOrientation\` | ON | 22 |
| 锁定禁右横屏 | \`lockBanRightLandscape\` | ON | 24 |
| 保持屏幕常亮 | \`keepScreenAwake\` | OFF | 23 |

The section note says these controls support free device-following landscape behavior and keeping the screen awake during video playback. A separate note says right-landscape is disabled by default because of a LiveContainer right-landscape issue.

### Host-context restriction

When the host is not in its own UI, the behavior page displays this note:

\`多任务需要运行在 LiveContainer 本体：在 LiveContainer 设置里连点版本号 5 次进入开发者模式，开启「Load Tweaks to LiveContainer Itself」。\`

The mode setter paths also verify main-thread and host-UI state. When those requirements are not met, the handler restores the segment selection from the currently active mode and presents the returned error/message. These checks are functional constraints, not cosmetic validation.

### Mode-change effects

After a successful mode change, the implementation updates the selector, records the chosen mode through the event logger, and requests a settings UI refresh. The host setters persist the mode in the shared preference dictionary, check \`lastError\`, call the relevant task-switcher/PiP refresh hooks where available, and post \`LCOrbitMultitaskConfigurationChanged\`.

**UI-redesign constraint:** keep the mode as the same three-state integer, keep the adaptive-only presentation selector conditional, preserve the native-task-window branch, and retain the host/main-thread checks and configuration-changed notification. Replacing the selectors with independent switches would not match the original behavior.


## 13. Appearance category — theme mode and custom accent colors

### Appearance mode

The \`appearanceModeControl:\` method builds a three-segment control. The exact item labels decoded from its static array are:

| Segment index | Display title | Stored preference |
|---:|---|---|
| 0 | 跟随系统 | \`appearanceMode = 0\` |
| 1 | 日间模式 | \`appearanceMode = 1\` |
| 2 | 夜间模式 | \`appearanceMode = 2\` |

The value is read and written through the host module-scoped key \`appearanceMode\`. The handler rejects out-of-range values, stores the selected integer using \`_SetPref\`, then dispatches an update to the main queue. The update path calls \`_FMMenuAppearance\`, applies the resulting \`UIUserInterfaceStyle\` override to the overlay and settings windows, redraws the menu, and updates settings content.

### Custom accent colors

The appearance category also provides the \`自定义主题配色\` page with separate rows:

- \`日间主题色\`
- \`夜间主题色\`

The color picker converts the chosen color through \`_FMHex\` and stores it using \`_SetPref\`. The persistent keys are:

- \`accentLight\` for the daytime accent;
- \`accentDark\` for the nighttime accent.

After changing a color, the implementation refreshes the settings-window palette, reapplies colors to already-loaded settings controllers, refreshes the orb preview, and redraws the menu. The day/night appearance selector and the day/night accent-color rows are separate settings and should remain independent.

## 14. Compatibility and per-App management UI

### Compatibility page

The \`应用兼容性\` page includes a paragraph explaining three top-inset modes and a separate Guest UIKit diagnostic section.

The diagnostic segmented control has exact options:

| Index | Display title | Effect |
|---:|---|---|
| 0 | 关闭 | Disable Guest UIKit diagnostics |
| 1 | 记录 | Enable diagnostic recording |

The note says the diagnostic mode is intended to inspect the real safe area of multitasking Apps, requires the target App to be restarted, and requires the target App to have loaded the shared bead dylib. It records window, control-type, and geometry information, but not page text. The change handler asks the host diagnostics module to enable/disable, then synchronizes the control back to the module's actual enabled state.

### Per-App top-inset mode

The per-App selector uses the exact options:

| Index | Display title |
|---:|---|
| 0 | 默认 |
| 1 | UIKit |
| 2 | 物理 |

Each selector is initialized with \`topInsetModeForBundle:\` for that App's bundle identifier. It is enabled only when the associated bundle identifier is non-empty. On change, \`guestTopInsetModeChanged:\` obtains the row's associated bundle identifier and calls \`setTopInsetMode:forBundle:\`.

The page's description distinguishes the modes as follows:

- Default: the full window is left to the App to avoid the safe area itself.
- UIKit: experimental synchronization of the host safe area without shrinking the App's view.
- Physical: move the window away from the top, which can compress some content.

The note warns that some Apps may need to be closed and restarted after changing this mode.

### App management and automatic PiP

The App-management page iterates the installed/visible App inventory, consults the favorites collection, and builds per-App rows with icon, name, favorite state, and accessibility descriptions. The favorites UI has a hard cap of four pinned Apps; when full, it shows the message \`常用应用已满\` and \`最多固定 4 个应用，请先取消一个固定项。\`

Per-App automatic PiP is a separate switch path, not part of \`switchChanged:\`. \`automaticPiPChanged:\` calls \`setAutomaticPiPEnabled:forGuest:error:\` with the associated Guest identifier. If the write fails, it restores the switch from \`automaticPiPEnabledForGuest:\` and displays the localized error. This behavior must be preserved when rebuilding the App-management rows.

## 15. Settings root navigation hub

The settings root controller sets its navigation title to \`设置\`, uses a vertically scrolling content view, and rebuilds a vertical stack of grouped cards. The scroll content is constrained to the scroll view's content layout guide on all four edges and its width is tied to the frame layout guide. The grouped-card builder is reused for multiple navigation sections.

Directly decoded root labels and navigation groups include:

### Main categories

- \`appearance\` — the display/appearance category.
- \`behavior\` — the interaction/task-switching category.

The root's category cards are populated separately, keeping appearance controls and behavior/task controls distinct.

### 管理与支持

- \`应用管理\` — subtitle: \`收藏、排序与独立设置\`.
- A plugin/tweak management entry — subtitle: \`按 App 分配、启停和批量共享\`.
- \`诊断日志\` — subtitle: \`查看、导出和清除运行日志\`.

### 配置与更新

The root also contains version information, automatic update checking, manual update checking, and configuration backup. The version row formats the version/build using \`v%@ · %@\`; the page also exposes a GitHub repository entry.

A separate access-configuration area says an account is optional and is used to verify which user a Token belongs to; credentials are stored in the LC host Keychain. The UI exposes edit, validate, and clear-credentials actions, plus distinct labels for configured/unconfigured account and Token states.

**UI-redesign constraint:** the root page is a navigation hub with category cards and operational entries, not a single preferences table. Retain the separate category routing, App management, plugin/tweak management, diagnostics export/clear, update checking, configuration backup, repository navigation, and Keychain credential actions.


## 16. App favorites — exact storage and drag-reorder behavior

The App-management UI maintains an in-memory favorites collection, but its persistent host preference key is \`favoritePaths\` (not a generic \`favorites\` key).

### Add, remove, and promote

- \`removeFavorite:\` gets the App identifier associated with the tapped control, copies the favorites array, removes the matching App key, writes the resulting array through \`_SetPref("favoritePaths", ...)\`, then calls \`refreshUI\`.
- \`promoteApp:\` builds the current list of App keys using \`FMAppKey\`, finds the selected App's position, swaps it one slot toward the front, and writes the reordered array to \`favoritePaths\`. It then redraws the menu.
- The favorites UI enforces a maximum of four pinned Apps; attempting to add another shows the full-state message documented in Section 14.

### Drag sorting

\`sortDrag:\` is a full drag interaction, not just an order-array update:

1. Resolves the managed row and its arranged-stack superview.
2. Lays out the stack and identifies the row's current arranged-subview index.
3. Creates a snapshot of the dragged row; if snapshot creation fails, it builds a rendered-image fallback.
4. Places the snapshot in an overlay with rounded corners and shadow, while fading the original row.
5. Tracks pan location and updates the dragged view's center.
6. Repositions the arranged subviews as the dragged row crosses other rows.
7. On completion, updates the ordered App-key array, writes it to \`favoritePaths\`, animates the snapshot/original row back into the final layout, and calls \`refreshUI\`.

The persistence path uses \`FMAppKey\` to normalize each App entry before saving. The row also uses an associated App identifier, so a visual rewrite must keep the identity mapping between visible rows, the favorites array, and the App inventory.

**UI-redesign constraint:** retain the four-item cap, stable App identifiers, pinned/unpinned state, drag snapshot behavior, arranged-subview reordering, and \`favoritePaths\` persistence. A static list that only looks reorderable would not preserve the original feature.


## 17. Host runtime — module lifecycle, scene overlays, and event bus

This section decodes the local host-side framework classes present in the same Mach-O. They define the loading and presentation contract that the floating-menu UI sits inside.

### LCOrbitCore registry and lifecycle

Decoded instance state:

| Ivar | Type | Purpose |
|---|---|---|
| _modules | NSMutableDictionary | Registered module objects keyed by identifier |
| _observers | NSMutableArray | Notification observer tokens |
| _moduleOrder | NSMutableArray | Deterministic registration order |
| _runningModules | NSMutableSet | Currently started module identifiers |
| _started | BOOL | Whether the core has entered its started state |
| _context | LCOrbitContext | Shared overlay/event context |

Confirmed behavior:

1. registerModule: requires the main thread, obtains moduleIdentifier, rejects an empty identifier and rejects duplicate identifiers. It stores the module in _modules, appends the identifier to _moduleOrder, and synchronizes immediately when the core has already started.
2. isModuleEnabled: builds the host preference key LCOrbit.module.<moduleIdentifier>.enabled and reads it from the LCOrbit preferences module. When no value exists, the default is enabled.
3. setModule:enabled: requires the main thread, writes the module-enabled state to the host preferences module, and calls synchronizeModuleStates when the core is already started.
4. synchronizeModuleStates walks _moduleOrder. Enabled modules not yet in _runningModules receive orbitDidStartWithContext: and are recorded as running. Modules that are no longer enabled are removed from _runningModules and receive orbitWillStop.
5. notifyModules:scene: synchronizes module state first, then forwards the lifecycle event to running modules. It prefers orbitDidReceiveLifecycleEvent:scene: and falls back to orbitDidReceiveLifecycleEvent: when the scene-aware selector is not implemented.

### Startup observers and scene forwarding

start requires the main thread, synchronizes module states, installs notification observers, then schedules an additional lifecycle notification pass on the main queue. The observer block recognizes UIWindowDidBecomeVisibleNotification, identifies the visible UIWindow or its UIWindowScene, and passes the associated scene to notifyModules. This is how the module system notices host/guest window and scene changes without making each UI module independently install duplicate observers.

notifyModules:scene: also publishes a lifecycle event through LCOrbitContext.events. The payload may contain guest metadata and a guest identifier when the source scene/window is associated with a Guest.

### LCOrbitContext

LCOrbitContext is a small immutable context object with two read-only properties:

- overlays — LCOrbitOverlayManager
- events — LCOrbitEventBus

The floating-menu module should use this shared context rather than creating a parallel overlay/event infrastructure.

### LCOrbitOverlayManager

Decoded state consists of:

- _window — one UIWindow for the active scene;
- _modules — dictionary of mounted module views keyed by module identifier.

mountModule:inScene: requires the main thread and a non-empty module identifier. It obtains the scene coordinate-space bounds, creates or reuses a UIWindow initialized with initWithWindowScene:, sets the window background to clear, sets its window level to UIWindowLevelNormal, installs a clear root UIViewController, updates the frame, then mounts the module's view into that root view. The module view receives the scene-sized frame and flexible width/height autoresizing. It is stored in _modules and starts hidden until explicitly made visible.

updateFrame re-reads the active UIWindowScene coordinate-space bounds, updates the overlay window frame, and updates mounted module view frames. setModule:visible: only changes the mounted view's hidden state. unmountModule: removes the corresponding view and dictionary entry; when the last module is removed, clearScene hides the window, clears the root view's subviews, clears the root controller, and releases the scene overlay state.

**Important:** this implementation shares one normal-level transparent UIWindow between modules in a scene. Creating a second independent floating window for a visual redesign could change hit-testing, z-order, scene attachment, and multitasking behavior.

### LCOrbitEventBus

LCOrbitEventBus wraps NSNotificationCenter:

- subscribe:handler: registers a notification observer for a named event and stores the observer token;
- unsubscribe: removes the token from the notification center and its internal token collection;
- publish:payload: posts the event name with the supplied payload in userInfo.

### Safe redesign boundary

The floating-menu UI is hosted as a module view mounted into LCOrbitOverlayManager's shared UIWindow. Keep module registration, main-thread requirements, shared context, lifecycle selectors, scene forwarding, event bus, and mount/unmount behavior intact. A UI-only change should replace or restyle the module's own views while preserving the host lifecycle and overlay contract.


## 18. FloatingMenu installation and scene attachment

### Foreground-scene selection

\`foregroundScene\` iterates UIApplication.shared.connectedScenes, filters for UIWindowScene instances, and selects the scene whose activationState is foreground-active (state 0). It does not blindly use the first connected scene.

### installIfPossible

The installation path:

1. Obtains the active foreground UIWindowScene and its coordinate-space bounds.
2. Checks Guest/host context. When there is no Guest context, the host must be in its own UI; otherwise installation is deferred.
3. Checks required host selectors dynamically with NSSelectorFromString/respondsToSelector before proceeding, preserving compatibility with host versions that may not expose every optional hook.
4. If the existing attached window belongs to a different scene, calls detachFromScene before attaching to the new scene.
5. Stores the active scene weakly and registers for trait changes on supported OS versions.
6. Calls the shared Overlay Manager's mountModule:inScene: using the exact module identifier FloatingMenu.
7. Stores the returned module view as overlayView, obtains the Overlay Manager's shared window, and stores it as FMManager.window.
8. Applies the current system/menu appearance, restores orb position and edge side, restores the active page/apps state, and remembers the current app.
9. Installs scene/window/touch observers and updates settings content when a settings window already exists.

### Two-window distinction

There are two separate window roles:

- FMManager.window is obtained from LCOrbitContext.overlays.window. It is the shared, normal-level transparent overlay window managed by LCOrbitOverlayManager.
- FMManager.settingsWindow is a separate window used for the settings UI. installIfPossible updates its frame independently from the shared module overlay window.

Do not merge these roles when rebuilding the UI. The module's orb/panel view is mounted in the shared overlay; the settings interface has its own presentation and key-window handling.

### detachFromScene

The detach path reverses installation:

- stops droplet-pull motion;
- invalidates the orb update timer and pending launch;
- cancels appearance polling and unregisters trait-change observation;
- removes the orb/dimensions preview hosts;
- clears settings-window/navigation/screen/scroll references;
- persists the App scroll position and marks it for restoration;
- hides and clears the settings window's root controller;
- restores the previous key window when it remains visible and belongs to the active scene;
- calls Overlay Manager unmountModule: with the FloatingMenu module identifier;
- clears overlayView, FMManager.window, orb, and panel references.

This lifecycle is triggered by scene changes and host-context transitions. A redesign must not keep stale views attached to an old UIWindowScene or bypass the previous-key-window restoration path.
