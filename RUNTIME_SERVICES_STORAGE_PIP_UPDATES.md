# LCFloatingMenu 1.0.48 — Runtime Services, PiP, Storage, Logs, and Updates

> Static analysis of the uploaded ARM64 Mach-O. The conclusions below are based on method metadata, string constants, and selected ARM64 call paths. Runtime behavior has not been exercised on a device.

## 1. Automatic Picture in Picture coordinator

The automatic PiP subsystem is implemented separately from the menu controller:

- LCOrbitAutomaticPiP is a singleton coordinator.
- LCOrbitAutomaticPiPDelegate is a forwarding delegate for Picture in Picture lifecycle callbacks.
- The coordinator stores its controller, manager, forwarder, scene, window, Guest record, observer tokens, and transition/cancel/stop flags.

### Lifecycle observation

During initialization, the coordinator registers notification observers on the main queue for six lifecycle notifications. The list includes:

- UIApplicationDidBecomeActiveNotification;
- UIApplicationDidEnterBackgroundNotification;
- UISceneDidActivateNotification;
- UIWindowDidBecomeVisibleNotification.

The observer callbacks reconcile the active Guest/window state rather than directly starting PiP from the notification.

### Eligibility

allowed checks the following conditions before PiP can be armed:

1. The host multitasking/PiP service is enabled.
2. The coordinator has an associated Guest.
3. Automatic PiP is enabled for that specific Guest through automaticPiPEnabledForGuest:.
4. The coordinator has a window and scene.
5. The scene responds to the dynamically resolved PiP-related selector checked through the helper PiPMethod.

This means global availability and per-Guest permission are both required. The feature is not a single global Boolean.

### Reconciliation

reconcile first checks whether an existing controller is still owned by the current coordinator. A stale/unowned controller is passed through the finished cleanup path. If the current state is not allowed, the coordinator disarms.

When the application is active, it obtains activeGuestForAutomaticPiP and activeWindow from the host multitasking service, then checks the Guest-specific setting. It verifies that the coordinator's window matches the host's active window and compares Guest identity before keeping or reconfiguring the PiP controller.

The implementation also uses runtime selector lookup and method-signature checks before forwarding calls to the host/scene object. This is a compatibility mechanism: the feature does not assume every host version exposes all PiP methods.

### Delegate forwarding and transition flags

The delegate implements the system PiP lifecycle callbacks: will-start, did-start, will-stop, did-stop, and failed-to-start.

The did-start path checks that the delegate still belongs to the coordinator, clears the transitioning/stop-requested flags as appropriate, and forwards the selector to the host PiP manager through the PiP forwarding helper. It then rechecks whether the feature remains allowed; if not, it disarms.

disarm uses transitioning, cancelRequested, and stopRequested to avoid tearing down a controller while the system is in the middle of a start/stop transition. finished: clears controller/forwarder/Guest/window/scene/manager references and resets the transition flags.

**UI boundary:** keep PiP as a separate service from task cards and app rows. The App-management PiP switch is Guest-scoped and its setter calls setAutomaticPiPEnabled:forGuest:error:. Do not start/stop system PiP directly from a redesigned row.

## 2. Host configuration storage

### Root location

LCOrbitStorage rootPath reads the LC_HOME_PATH environment variable and appends the LCOrbit data directory. The binary's string data identifies the user-facing storage location as Documents/LCOrbit.

The configuration/storage string table includes:

- preferences
- config.json
- config.last-good.json
- .config.lock
- .corrupt.json
- logs
- diagnostics.log
- tweaks.log

The implementation also reports that JSON configuration and logs are stored in Documents/LCOrbit.

### Module-scoped keys

LCOrbitStorage key:forModule: builds module-scoped preference keys. objectForKey:module: and setObject:forKey:module: route values through that key. The FloatingMenu module uses its own module namespace, while the host stores the values in the shared LCOrbit preferences service.

### Read snapshots

beginReadSnapshot: and endReadSnapshot maintain a per-thread snapshot stack using NSThread.currentThread.threadDictionary. A snapshot includes the root/configuration values used during a read sequence. This supports nested reads and avoids a single UI operation mixing values from different config revisions.

The FMManager preference helpers use this snapshot path so several geometry/preferences reads during a gesture or preview measurement can see one consistent set of values.

### Reload and failure handling

reloadWithError: is synchronized on the storage class. It calls the disk-read helper, refreshes the current root and active read snapshots, exposes the resulting lastError state, and returns whether the reload succeeded.

The string table also contains an explicit recovery message saying that invalid JSON is preserved as .corrupt.json. The presence of config.last-good.json and .corrupt.json indicates that storage has recovery/diagnostic paths rather than simply replacing malformed configuration with an empty dictionary.

Do not bypass LCOrbitStorage with a second independent preferences file during a visual redesign.

## 3. Event and diagnostic logs

### Log paths and kinds

LCOrbitLog pathForKind: resolves a log path under the LCOrbit root, using a kind-specific base path and file suffix. The binary includes separate diagnostics.log and tweaks.log names, and the log viewer can also open menu/event logs.

### Append path

appendEvent:details:kind: reads the existing log data, constructs JSON records containing event details and time information, serializes the resulting record collection, and writes the data atomically. The implementation has file-rotation handling: it derives sibling paths, removes an older target when needed, and moves the prior log before writing the new version. It also bounds the in-memory record collection before serialization.

### Read/export/clear

- dataForKind: reads the selected kind and combines available log data before returning it to the viewer.
- clearKind: writes/clears the selected log kind and removes its related rotated files.
- LCOrbitLogViewer exposes refreshCurrent, exportCurrent, confirmClear, and showInfo:.
- FMManager exposes openMenuLogs, openTweakLogs, exportLogs, and clearLogs.

The diagnostics UI and tweak-audit UI are distinct. LCOrbitTweakAudit.captureSnapshot records the loaded-tweak/runtime inventory; the binary's own diagnostic message explicitly calls this a post-load dyld snapshot and says it is not the original TweakLoader NSLog output.

## 4. Release discovery and plugin update

### Release metadata and network client

LCOrbitGitHub provides the network/authentication layer, including requestForURL:timeout:error:, performRequest:completion:, and downloadReleaseAsset:progress:completion:. LCOrbitUpdateRelease parses release JSON, validates release metadata, compares version numbers, and decides whether a release should be offered.

The binary contains a fixed GitHub repository/API endpoint for the FloatingMenu release project, an asset URL pattern requiring a GitHub release-download URL ending in LCFloatingMenu.dylib, and an application/vnd.github+json Accept value. The asset URL pattern is constrained by an explicit regular expression rather than accepting an arbitrary URL.

The update metadata path tracks latestVersion, lastAttempt, lastSuccess, and the selected release record. Skipped-version state is separate.

### Integrity-checked replacement

LCOrbitPluginUpdater replacePluginData:expectedSHA256:destination:error: performs these checks/actions:

1. The supplied bytes must pass the internal UBinaryIsPlugin validation helper.
2. The supplied expected digest must match through UHasMatchingDigest.
3. The existing destination is inspected with lstat. When it exists, the method checks its file type and obtains its permission bits.
4. A unique temporary sibling path is created using a UUID.
5. The downloaded bytes are written to the temporary file.
6. File permissions are restored using chmod.
7. The temporary file is checked as a regular file.
8. The temporary file is read back and its digest is checked again.
9. The final replacement uses rename to atomically move the verified temporary file into the destination.
10. Failure paths remove the temporary file and return a structured error.

The method therefore does not blindly overwrite the installed plugin. It performs plugin validation, digest validation before/after the temporary write, file-type checks, permission preservation, and atomic replacement.

### Host-only install and restart

installDownloadedPlugin:expectedSHA256:error: first requires host UI context, reads LC_HOME_PATH, resolves the managed tweak destination, verifies the target is a regular file, then delegates to replacePluginData.

installDownloadedPluginAndSign:expectedSHA256:completion: dispatches its continuation asynchronously to the main queue. The update flow has a separate restartHostAfterSignedUpdate: method that updates host defaults/state and prepares the host-restart path. The signed-update and restart flow is distinct from the byte-replacement helper.

### Settings UI update stages

FMSettingsRootController exposes checkForUpdates, tryAutomaticUpdatePrompt, offerUpdateRelease:automatic:, downloadUpdateRelease:prompt:, and offerRestartAfterVerifiedUpdate. The root UI tracks checking state, automatic prompt state, downloaded release and status label. The UI can therefore show release discovery, offer/skip, download, verification, signed installation, and restart as separate stages.

**Update boundary:** retain the fixed release validation, host-only destination check, binary/digest verification, atomic file replacement, signing continuation, and host restart state. Do not replace this with a direct download-to-installed-path operation.

## 5. Safe reconstruction constraints

- Keep Guest-scoped automatic PiP eligibility and system delegate forwarding separate from menu animation.
- Keep LC_HOME_PATH-based storage and module-scoped preference keys.
- Preserve read snapshots and reload serialization.
- Preserve log kinds, atomic serialization, rotation, export, and clear behavior.
- Keep the post-load tweak audit separate from general event logs.
- Keep release URL validation, expected SHA-256 checks, temporary file validation, permission restoration, and atomic rename.
- Keep host-only installation and the signed-update/restart path.

No runtime testing, binary patch, source reconstruction, or rebuilt IPA is included.
