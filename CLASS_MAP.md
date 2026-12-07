# LCFloatingMenu 1.0.48 — Objective-C Interface Map

> Recovered from the original ARM64 Mach-O Objective-C metadata. Instance offsets are runtime ivar offsets. This is an interface/state map, not reconstructed source code. Selected method bodies were checked against ARM64 disassembly.

## 1. Class inventory

The Objective-C class list contains 55 entries. Key classes:

| Class | Instance size | Methods | Ivars | Properties |
|---|---:|---:|---:|---:|
| FMManager | 1,192 B | 296 | 127 | 58 |
| FMSettingsRootController | 80 B | 52 | 11 | 15 |
| FMDockPreviewView | 632 B | 33 | 50 | 4 |
| FMDockSettingsController | 112 B | 60 | 13 | 13 |
| LCOrbitTaskOverviewController | 336 B | 119 | 38 | 42 |
| LCOrbitTaskCard | 128 B | 22 | 10 | 10 |
| LCOrbitTaskPlacement | 208 B | 43 | 19 | 19 |
| LCOrbitOverlayManager | 24 B | 8 | 2 | 1 |
| LCOrbitContext | 24 B | 4 | 2 | 2 |
| LCOrbitEventBus | 16 B | 5 | 1 | 0 |
| LCOrbitAutomaticPiP | 72 B | 29 | 11 | 11 |
| TCTheme | 48 B | 11 | 5 | 5 |
| LCOrbitCore | 56 B | 10 | 6 | 1 |
| LCOrbitTaskWindow | 56 B | 13 | 6 | 6 |

## 2. FMManager — primary floating-menu state machine

FMManager has a declared instance size of 1,192 bytes, 127 ivars, and 58 properties.

Its ivars fall into these functional state groups:

| Group | Representative state |
|---|---|
| Pan/placement | _panStartPoint, _panOriginalCenter, _panOriginalOrbFrame, _panOriginalLeft, _panMaxInwardDist, _panMaxVerticalDist, _panIsRepositioning, _panIsInwardPull |
| Droplet pull | _dropletPullLink, _dropletPullTarget, _dropletOffsetTarget, _dropletPullShown, _dropletOffsetShown, _dropletReleasePending |
| Shape morph | _morphBead, _morphDroplet, _morphDrawer, _morphRestCenter, _morphShift, _morphProgress, _morphVelocity, _morphTarget, _morphTravel, _morphCommit, _morphShownT, _morphBeadAlpha, _morphShadow, _morphOmega, _morphZeta, _morphLink |
| Morph lifecycle | _morphCompact, _morphActive, _morphDragging, _morphOpening, _morphFromBead, _drawDeferred, _panUsesMorph, _panelDragLive |
| App scrubbing | _scrubLens, _scrubLabel, _scrubRows, _scrubControls, _scrubEdges, _scrubStack, _scrubLayoutGeneration, _scrubViewport, _scrubPoint, _scrubLink, _scrubIndex, _scrubActive |
| Page/app lifecycle | _hiddenAppsExpanded, _panelShowsHeader, _appsScrollRestorePending, _appsRefreshScheduled, _inventoryRefreshPending, _launchPending, _launchMultitaskMode, _launchSystemMenuMode |
| UI windows/views | _window, _overlayView, _orb, _panel, _dismissLayer, _settingsScreen, _settingsWindow, _settingsNavigation, _orbPreviewHost, _dimensionsPreview |
| App/settings collections | _manageRows, _settingsScroll, _appsScroll, _appsHeaderGlass, _appsHeaderTiles, _apps |
| Appearance/update | _lastSystemStyle, _lastMenuStyle, _appearanceScene, _appearanceRegistration, _appearancePollGeneration, _orbFaded, _orbUpdateAvailable, _orbUpdateChecking, _orbUpdateTimer |
| Scroll/position/fade | _settingsScrollOffset, _appsScrollOffset, _orbY, _orbFadeTimer, _orbNormalAlpha |

Notable offsets from the decoded ivar list:

- _morphBead: 200; _morphDroplet: 304; _morphDrawer: 408.
- _morphProgress: 544; _morphVelocity: 552; _morphOmega: 648; _morphZeta: 656; _morphLink: 672.
- _scrubStack: 736; _scrubLink: 832; _scrubIndex: 848.
- _orb: 904; _panel: 912; _manageRows: 960.
- _settingsWindow: 1024; _settingsNavigation: 1048.
- _settingsScrollOffset: 1112; _appsScrollOffset: 1120; _orbY: 1128.

High-value selectors include drawOrb, orbFrame, buildPanel, buildAppHeader:, appPage:, buildAppFooter:, beginDrawerDragFromBead, prepareDrawerMorph, applyMorphProgress:, settleDrawerMorphOpen:velocity:, commitDrawerOpen, commitDrawerClose, settingsPage:, populateSettingsCategory:stack:, managePage:, removeFavorite:, promoteApp:, sortDrag:, perAppPage:, compatibilityPage:, switchChanged:, sliderChanged:, appearanceModeControl:, appearanceModeSegmentChanged:, themeColorChanged:, and refreshOrbPreview.

## 3. FMDockPreviewView

The class stores separate views for scene, drawer, glass, content, bead, and edge, plus popItems, popDividers, and favorites collections.

Its key state includes three independent geometry structs: beadParams, dropletParams, and drawerParams. It also stores dirty/placed/left/compact/open/revealed/started/faded flags; measured panel and bead dimensions; closed/open heights; headroom and list-top values; idle/faded alpha; progress, velocity, omega, zeta, outline progress, tick, elapsed, and builtAt. CADisplayLink drives progress; NSTimer handles fading; a height constraint tracks preview height; onToggle reports state changes.

Confirmed selectors: measure, syncHeight, reload, layoutSubviews, rebuildSoon, iconForSlot:size:apps:, footerTile:compact:size:, buildContents, build, placeScene, restAlpha, applyProgress:, stopLink, setOpen:animated:, springFrame:, tapped, replay, scheduleFade, fade, wake.

This class is a custom edge bead/droplet/drawer state machine, not a conventional bottom Dock.

## 4. FMDockSettingsController

The controller holds preview, stateControl, scroll, stack, previewHeight, bodyRows, groupStacks, chevrons, headers, handleNote, backdrop, openGroup, and a dockSettingsChanged callback.

Confirmed selectors:
- Layout: viewDidLoad, viewDidLayoutSubviews, applyBackdrop, viewWillAppear:, viewWillDisappear:, rebuild.
- Group construction: headerForGroup:, add:to:group:when:, addNote:to:group:, addSlider:to:group:when:, addGroup:, addPositionRows:, handleCombinedRow, addHandleRows:, addOpacityRows:, addTrayRows:, addResetCard.
- Conditional visibility: whenHolds:, applyVisibilityAnimated:, headerTapped:.
- Control actions: previewStateChanged:, sliderChanged:, scheduleSliderCommit, commitStagedSlider, switchChanged:, segmentChanged:, confirmReset.

## 5. FMSettingsRootController

The root controller stores:
- _checkingUpdate, _requestedAutomaticUpdate, _isImportingConfig;
- _contentScroll, _updateStatusLabel, _updateDownloadAlert;
- _automaticallyOfferedVersions;
- _updateReleaseObserver, _updateActivationObserver;
- _easterEggTapCount, _lastEasterEggTapTime.

Confirmed selectors include viewDidLoad, rebuild, navigationRow:subtitle:symbol:badgeColor:action:, navigationRowSubtle:subtitle:symbol:badgeColor:action:, openCompatibility, openApps, openGitHub, openDiagnostics, openSharedTweaks, backupConfigToiCloud, restoreConfigFromiCloud, documentPicker:didPickDocumentsAtURLs:, documentPicker:didPickDocumentAtURL:, checkForUpdates, tryAutomaticUpdatePrompt, downloadUpdateRelease:prompt:, offerUpdateRelease:automatic:, presentUpdateResult:message:showRepository:, and dealloc.

## 6. LCOrbitTaskOverviewController

The controller stores hostScene, tasks, apps, launchHandler, iconProvider; gridPresentation, activePreviewOnly, initialDockVisible; dockIconSize and dockBottomGap; dock, dockGlass, backdrop, emptyLabel and dockScroll; placements, cards, pages; displayLink and entrance/transition/rebound animators; restoring, transitioning, scrollingDeck and closingTaskInPlace flags; selectedIndex, stride, dragStartPage, dragStartOffset; draggingCard and reboundingCard; sceneBounds, laidOutBounds, and laidOutSafeInsets.

Confirmed selectors include viewDidLoad, installBackdrop, viewDidLayoutSubviews, updateLiveGeometry, updateDeck, selectPage:, scrollViewDidScroll:, scrollViewWillBeginDragging:, scrollViewWillEndDragging:withVelocity:targetContentOffset:, scrollViewDidEndDragging:willDecelerate:, scrollViewDidEndDecelerating:, gestureRecognizerShouldBegin:, cardTapped:, backgroundTapped:, setDockVisible:, alignPreviewOfCard:toFrame:, expandedFrameForCard:, runTransitionWithDuration:damping:velocity:animations:completion:, closeCard:velocity:closeInPlace:, expandCard:completion:, dockAppTapped:, accessibilityPerformEscape, cardPanned:, activateCard:, performTaskAtIndex:close:, restorePlacementsForClose, removeClosedTaskWithToken:, viewWillTransitionToSize:withTransitionCoordinator:, applicationChanged:, animateEntrance, animateReflowFromFrames:, animateDismissWithCompletion:, validateTasks:, and stopAndRestore.

## 7. LCOrbitTaskCard

The card stores:
- _owner (weak LCOrbitTaskOverviewController)
- _index
- _preview and _touchShield
- _icon and _centerIcon
- _staticPoster
- _name label
- _placement (LCOrbitTaskPlacement)
- _restingTransform

It exposes accessibilityActivate, which routes activation through its owner.

## 8. LCOrbitTaskPlacement

This class is the original-view snapshot/restore record. It stores:
- hidden, clipsToBounds, interactive, accessibilityHidden;
- controller, view, parent, shadow, externalConstraints;
- alpha, cornerRadius, depth, shadowRadius, cornerCurve;
- firstResponder, layerInput;
- center, originalFrame, transform.

Important methods: initWithController:, suppressLayerInput, restore, restoreConstraints.

## 9. Overlay/event architecture

- LCOrbitContext exposes read-only overlays and events.
- LCOrbitOverlayManager owns a UIWindow and module-to-view dictionary; methods include mountModule:inScene:, updateFrame, unmountModule:, setModule:visible:, clearScene.
- LCOrbitEventBus wraps NSNotificationCenter and exposes subscribe:handler:, unsubscribe:, publish:payload:.
- LCOrbitCore stores module registry, observer list, module order, running module set, started flag, and LCOrbitContext.
- TCTheme contains five UIColor properties: background, surface, text, secondary, accent.

## 10. Reconstruction boundaries

Objective-C metadata provides class names, ivars, properties, selectors, and method type encodings. It does not restore original local variable names or source-level control flow. ARM64 disassembly confirms selected methods and state transitions; additional methods need focused analysis. Runtime behavior under the host, signing, and entitlements has not been tested by loading this dylib. No binary patch or rebuilt dylib is included.
