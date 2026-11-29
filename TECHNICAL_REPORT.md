# Technical Report — 007 First Light Online Connection Crash and XGameRuntime Workaround

- **Date:** 29 November 2026
- **Platform tested:** Nobara Linux, KDE Wayland; Nexus Launcher **Standard** runtime; 007 First Light Deluxe Edition for Xbox/Microsoft Store PC
- **Status:** Online connectivity **confirmed with the instrumented patched build**; production (non-instrumented) DLL installed and hash-verified but **not independently retested online**.

## Objective and expected outcome

Resolve a reproducible crash in the Xbox/Microsoft Store PC build of **007 First Light** when launched through Nexus on Linux. The target is for the game to authenticate through the normal Nexus/Xbox flow, contact IO Interactive's online services after pressing **A**, and proceed into the game without forcing offline mode or weakening authentication and licensing checks.

Success must include: correct Nexus launcher initialization, valid Microsoft/Xbox identity and entitlements, no access violation during connection, and preservation of existing save data and DLC entitlements.

## Original symptom

On the title screen, pressing **A** displayed the connection message and then unexpectedly closed the game. Nexus reported **exit code 5**.

Blocking `kconf.ioi-cloud.com` caused the game to report that it could not connect and offer **offline mode**. That was a useful control test but not an online fix. Starting the game outside the proper Nexus authentication flow instead produced **"Not signed in"**, which is a separate launch-path error and should not be confused with the crash.

The crash was reproduced with both Nexus Standard and Nexus CachyOS runtime families before the workaround.

## Evidence collected before the fix

| Observation | Captured result | Meaning |
| --- | --- | --- |
| IOI configuration request | HTTP 200 OK | Initial server communication succeeded |
| IOI configuration body | 957 bytes, fully read by Wine WinHTTP | Not a simple missing-response failure |
| Xbox authentication | SISU/XSTS success; XSTS HTTP 200 | Credentials were accepted by the observed authentication flow |
| Entitlement and token metadata | 186 checked events; no terminal failure HRESULT | License rejection was not indicated by instrumented events |
| Exception | `0xC0000005`, reading address `0x0` | A null-pointer read in game code |
| Fault location | `007FirstLight.exe+0xA23443` | Stable reproduction point |
| Call stack | `xgameruntime.dll+0x4126D`, `+0x643F1`, `+0x23FF6` | Crash occurred in game callback code invoked by GDK async dispatch |

On a representative run, the 957-byte IOI response completed at **18:32:34.639 UTC**; a WinHTTP URL-parsing operation referenced `iokntprod01storage.blob.core.windows.net` at **18:32:34.646 UTC**; the access violation followed at **18:32:34.659 UTC**. The timeline alone does **not** show that the storage URL was the cause.

Disassembly of the community `xgameruntime.dll` showed an indirect call returning to offset `+0x4126D`, consistent with the `XAsync` completion dispatcher invoking a callback registered by the game.

## Root-cause investigation

The investigation focused on the community **XGameRuntime** implementation, particularly:

- `src/System/Threading/XAsync.cpp` — callback completion and `XAsyncBlock` lifetime.
- `src/System/Threading/XTaskQueue.cpp` — work/completion queue dispatch.
- `src/System/XUser.cpp` — token-and-signature result construction for Xbox endpoints.

An instrumented **Nexus Standard** build identified the last callback on the crashing thread as **`XUserGetTokenAndSignatureAsync`**, reporting **success** with a **33-byte** result: a 32-byte result structure, a null token pointer, and a one-byte empty signature.

The community runtime can reach a path where an endpoint needs no token and no signature; in the original tested behavior, the completion was nonetheless reported as successful while the token pointer was null. This is consistent with the game's null-pointer failure, although the protected game executable was not symbolized to independently prove the exact dereferencing instruction or internal call chain.

## Implemented compatibility change

**Patch:** [standard-sem-token.patch](standard-sem-token.patch), applied to `src/System/XUser.cpp`.

When a **matched endpoint** specifies neither a token type nor a signing policy, the patch completes the token-and-signature operation with:

```c
if ( !info.tokenType && !info.policy )
{
    hr = E_GAMEUSER_NO_TOKEN_REQUIRED;
    goto complete;
}
```

`E_GAMEUSER_NO_TOKEN_REQUIRED` is **`0x89245105`**.

This makes the **"no token required"** condition explicit rather than representing it as a successful token/signature request containing a null token. Other Xbox authentication, token requests for protected endpoints, license checks, and entitlement verification continue through the existing code paths.

This is a **targeted compatibility fix**, not token forgery or an online-service bypass.

## Validation results

1. **Reproduction:** Original game with unmodified community XGameRuntime reliably crashed during online connection.
2. **Instrumented investigation:** The crashing callback and its 33-byte null-token result were observed.
3. **Functional change:** With the proposed patch, the affected call returned `0x89245105` twice; **the user confirmed successful connection to IO Interactive's servers**. The game was then exited normally with **code 0**.
4. **Automated validation:** The source-level callback regression checks completed **2,805 assertions/checks**, including **400 callback cases**, with **zero failures**. The final build also passed these checks.
5. **Release DLL:** The workaround was rebuilt without diagnostic callback tracing. The released DLL was installed only in the game's Wine prefix, with a game-specific `native` override, and the file hash/runtime selection was checked.

**Important qualification:** The observed successful online session used the **instrumented patched DLL**. The final, non-instrumented DLL was hash-validated after installation but was **not separately launched online** at the end of the original test. As a result, identical behavior of the final binary has not been independently demonstrated by that last step.

No claim is made that this patch fixes unrelated crashes, game updates, other GDK titles, or other runtime versions. Save **upload/sync** behavior was not independently validated as part of this repair.

## Versions and integrity

| Item | Value |
| --- | --- |
| Game package | Xbox/Microsoft Store PC, Deluxe Edition |
| Runtime family | Nexus Standard (`nexus`) |
| Standard build ID | `d15a21a9192ef866c6b3aa6018a35f7d3c72ee4083eb1a8e06a4920d40e74b06` |
| Standard runtime source revision | `86b2e62209267900835916ab15536152be518029` |
| XGameRuntime base source revision | `b25c05f3d74c4574df93b6fa6c33f06847202ee3` |
| Patched DLL SHA-256 | `9485e76534614cd6a932e4c0772937f53f961d34bf3d92dc1888dac429c6dbb0` |
| Unmodified Standard DLL SHA-256 | `0736131f2c2aeb33866f3f6d1193fc33acd30dd6b3d544dea9830e00e282b3c9` |

The original test used a game-specific Wine prefix under `~/.local/share/xodus-nexus/compatdata/<game-id>/pfx/`; the profile-local DLL path was `drive_c/windows/system32/xgameruntime.dll`. Users should **identify their own game prefix** instead of assuming the original investigation's ID is universal.

The local backup in the original testing environment contained both DLLs, the source patch, a checksums file, and a guarded apply/restore script. The public repository does **not** distribute the original DLL; the user must copy it from the matching installed Nexus Standard runtime.

## Installation, reversibility, and update considerations

The repository's [README](README.md) documents a guarded installation and restoration workflow. The `apply_fix.py` utility verifies the selected Nexus Standard build and expected DLL hashes, and refuses to proceed if the game is running or an incompatible DLL override already exists. It installs into the **game's prefix**, not the shared runtime.

- **DLC:** A standalone content release generally does not modify this DLL, but a bundled update could.
- **Game update or reinstall:** May change the game's behavior and may recreate its prefix.
- **Nexus/Proton/runtime update:** Can replace the runtime, invalidate the DLL's compatibility, or leave an outdated game-local DLL override active.
- **Recovery:** While still using the validated Standard build, run `python3 apply_fix.py --restore` (with the same `NEXUS_GAME_ID` setting, if one was used). Restore before switching runtimes whenever possible. Do not copy this DLL into an unverified updated runtime.

## Reproduction and build materials

- `source/nexus-xgameruntime-b25c05f.tar.gz` — source snapshot.
- `source/wine-build-inputs.tar.gz` — build dependencies/sources used for this build.
- `source/Wine-libxml2.txt` and `LICENSE` — licensing notices.
- `standard-sem-token.patch` — functional modification included in final DLL.
- `standard-callback-trace.patch` — **diagnostic-only** instrumentation, not included in final DLL.
- `SHA256SUMS` — published checksums, including the locally copied original DLL.

The original build environment was Ubuntu 24.04, MinGW-w64 x64 POSIX, CMake, Ninja, WIDL, and Wine 64, with C++ `-O2`. Tests used GoogleTest revision `063de7e9578f82b369302001269680b4b1553359`. The README contains the build commands.

## Safety and public reporting

**Do not upload raw Wine or WinHTTP debug traces.** Those traces may contain Xbox authorization headers, signed requests, or other sensitive data. This report is a technical summary without personal authentication artifacts. It should be reproducible and readable by others without access to the original machine or account.

Further technical discussion: [Nexus Launcher issue #666](https://github.com/domsvoboda/nexus-launcher/issues/666). The fix is a community contribution and is not an official patch from Microsoft or IO Interactive.