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
