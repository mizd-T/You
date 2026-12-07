# LCFloatingMenu 1.0.48 — Tweak Inventory, Per-Guest Assignment, and Sharing

> Evidence: Objective-C method metadata, strings, and selected ARM64 method bodies from the uploaded dylib. Static analysis only; no tweak was injected or copied by this analysis.

## 1. Separate plugin/tweak subsystem

The plugin manager is not implemented inside the FloatingMenu app-row view. It is a separate service/UI subsystem:

- LCOrbitTweakSync — inventory and automatic/shared-copy behavior;
- LCOrbitTweakCenter — Guest-specific plugin assignment and enable/disable state;
- TCAppSelectionController — choose plugin names for one Guest;
- TCAppListController — list Guest apps;
- TCPluginDetailController — inspect/configure one plugin;
- LCOrbitSharedTweaksViewController — select and share multiple plugins;
- LCOrbitTweakAudit — capture and clear loaded-tweak audit data.

The settings root has separate navigation entries for App management and shared tweak management.

## 2. Plugin inventory

pluginInventory first checks host UI context. It builds candidate source roots from LC_HOME_PATH and the shared App Group path, enumerates their contents, filters entries by plugin filename suffix, normalizes/resolves paths, and creates inventory records.

The implementation consults both the normal/global tweak folder and the shared/app-group side. It uses file-system metadata and contents/path checks rather than treating every filename as a valid loadable plugin.

The inventory diagnostic strings distinguish several conditions:

- unavailable global tweak root;
- missing App Group/shared inventory;
- shared-disk root and scope;
- global-root scan;
- shared-app scan;
- truncated inventory counts.

The binary explicitly warns that a shared-disk file listing is not proof that a Guest actually loaded that plugin. The audit distinguishes disk presence from the post-load runtime snapshot.

## 3. Eligible plugins and automatic sharing

eligibleNames: derives the candidate list from pluginInventory and applies its eligibility flags before returning the names. copyLoadedTweaksToShared calls eligibleNames and then routes the result through applyShare:names:.

The automatic-sync layer exposes:

- automaticSyncEnabled;
- automaticSyncEnabledForPlugin:;
- setAutomaticSyncEnabled:forPlugin:error:;
- setAutomaticSyncEnabled:;
- syncAutomaticallyIfNeeded.

The global automatic sharing state uses the autoSyncSharedPluginNames preference. The code also logs when all explicit per-plugin selections are disabled. The effective sync decision therefore includes both global and per-plugin state; it is not simply “copy every dylib found”.

## 4. applyShare:names:

The sharing implementation accepts a selected plugin-name collection and carries out the file-copy/manifest work for the shared Guest environment.

The binary contains distinct manifest names:

- LCOrbit-Tweaks.json
- LCOrbit-Runtime.json

The inventory/share diagnostics distinguish shared/global files, shared App files, and runtime-loaded state. The sync path creates required directories, enumerates selected names, copies file data to target locations, compares source/destination contents, updates its manifest/selection records, and appends sync events. Error messages explicitly distinguish unavailable shared App Group roots from a normal no-plugin-found result.

The method named copyLoadedTweaksToShared is a convenience wrapper that obtains eligibleNames and calls applyShare:names:. It should not be replaced with a blind copy of every file from a folder.

## 5. Per-Guest source selection and assignment

### sourcePluginsForGuest:

sourcePluginsForGuest: resolves the selected Guest's current assignment and available plugin sources. It uses the Guest identity and shared/global plugin inventory; the caller receives a plugin-name collection for the selected Guest.

### assignPluginNames:toGuest:

The assignment method requires host UI context and resolves the target Guest against the installed-app inventory. It constructs or validates the Guest's target folder, reads the existing assignment/runtime metadata, compares available source plugin files, and performs file operations to build the target assignment. The implementation creates directories, copies files through temporary/backup paths, compares file contents, and updates the Guest-side metadata. Its path checks and error branches are important: a failed shared root or unavailable source plugin must not be treated as a successful assignment.

The UI selection controller calls saveSelection, obtains the selected plugin-name set, sorts it into a stable list, and presents a confirmation step before committing the assignment for the Guest. It tracks a busy state while the save operation runs.

## 6. Plugin detail and enable/disable state

pluginInfo:shared: exposes a plugin's information for either the shared or non-shared context.

setPlugin:enabled:shared: updates the plugin state through the Tweak Center rather than changing a menu-level preference. The UI's detail controller also provides automaticSyncChanged:, which reads the existing per-plugin sync state, calls setAutomaticSyncEnabled:forPlugin:error:, refreshes the detail view, and restores the control to the authoritative state if the write fails.

The detail page's row-selection path presents contextual actions and metadata for the selected plugin. This is a management workflow, not a simple on/off button embedded in the FloatingMenu panel.

## 7. Bulk sharing UI

LCOrbitSharedTweaksViewController maintains:

- inventory — the discovered plugin inventory;
- selectedNames — the selected share set;
- table and summary label;
- busy state;
- the five theme colors passed in from the settings root.

Its UI actions include reloadInventory, selectAllForShare:, clearSelection, selectedForShare:, updateActions, and confirmShare:. The confirmation handler validates that the controller is not already busy and that the app is in host UI context, computes the selected count, and asks the user to confirm before carrying out the share.

The row UI supports selection and a separate accessory action for plugin details. Its navigation/table styling is passed in through the current TCTheme colors.

## 8. Tweak audit and log viewer

LCOrbitTweakAudit exposes appendEvent:, logPath, captureSnapshot, and clearLogs. Its snapshot note says the data is a post-load dyld snapshot, not the original TweakLoader NSLog output. It also records whether the inventory came from a shared/global source or an App Group/app-specific source, with explicit missing-root/truncation diagnostics.

LCOrbitLogViewer can be constructed for normal logs or the tweak-audit view. It exposes refreshCurrent, exportCurrent, confirmClear, showInfo:, allLogData, logFile, logKind, and logText.

Do not merge audit snapshots with general event logs or represent the disk inventory as proof of runtime-loaded state.

## 9. Reconstruction boundaries

1. Keep LCOrbitTweakSync, LCOrbitTweakCenter, audit, and their UI controllers separate from the floating menu.
2. Preserve the distinction between global/shared roots and Guest-specific assignments.
3. Keep plugin inventory validation and path normalization.
4. Keep global autoSyncSharedPluginNames and per-plugin automatic-sync settings.
5. Preserve LCOrbit-Tweaks.json and LCOrbit-Runtime.json metadata paths.
6. Keep Guest assignment confirmation/busy/error handling.
7. Keep shared bulk-select and per-plugin detail actions.
8. Keep audit snapshots separate from file inventory and standard event logs.

No plugin source files were modified, copied, loaded, or signed by this analysis. No patched dylib or IPA is included.
