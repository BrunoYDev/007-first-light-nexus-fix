# 007 First Light — Nexus XGameRuntime Online Connection Fix

A **community workaround** for a reproducible crash when pressing **A** to connect to IO Interactive services in the **Xbox/Microsoft Store PC release of 007 First Light** running through [Nexus Launcher](https://github.com/domsvoboda/nexus-launcher) on Linux.

The patch changes how the community XGameRuntime compatibility layer reports an asynchronous request for an endpoint that requires **neither an authentication token nor a request signature**. It does **not** disable Xbox licensing, forge credentials, modify the game executable, or block IOI servers.

**Scope and limitations:** This package targets the **Nexus Standard** runtime and the **exact revisions listed below**. It was tested on Nobara Linux; other Linux distributions have not been verified. This is **not a patch for Steam/Steam Proton, Windows, Xbox consoles, or arbitrary Nexus runtime versions**. The online connection was confirmed using an instrumented build; the final uninstrumented DLL was built and hash-verified but **not separately tested online**. See the [technical report](TECHNICAL_REPORT.md) for evidence and qualifications.

> **Back up your game data and read the compatibility checks before installing.** This is an unofficial experimental compatibility workaround. Future runtime or game updates may change its behavior.

## Compatibility

| Component | Tested/pinned version |
| --- | --- |
| Game | 007 First Light Deluxe Edition, Xbox/Microsoft Store **PC** edition |
| Launcher | Nexus Launcher, with its normal Xbox sign-in flow |
| Runtime family | **Nexus Standard** (`nexus`), not Nexus CachyOS |
| Nexus Standard package | `d15a21a9192ef866c6b3aa6018a35f7d3c72ee4083eb1a8e06a4920d40e74b06` |
| Standard runtime source revision | `86b2e62209267900835916ab15536152be518029` |
| XGameRuntime source revision | `b25c05f3d74c4574df93b6fa6c33f06847202ee3` |
| Verified environment | Nobara Linux, KDE Wayland |
| Public issue | [Nexus Launcher #666](https://github.com/domsvoboda/nexus-launcher/issues/666) |

Both the game and Nexus must be **closed before replacing the DLL**. Use the Nexus launcher UI to start the game after installation so that Xbox authentication is initialized correctly.

## Installation

1. Clone or download this repository:

   ```bash
   git clone https://github.com/BrunoYDev/007-first-light-nexus-fix.git
   cd 007-first-light-nexus-fix
   ```

2. Confirm that **Nexus Standard** is installed and the matching build is selected for the game. The installer intentionally refuses mismatched runtime revisions, unexpected DLL hashes, or custom DLL overrides.

3. Save a copy of the **original DLL from your locally installed official runtime** next to this README. It is not redistributed here:

   ```bash
   RUNTIME="$HOME/.local/share/xodus-nexus/runtimes/variants/nexus/releases/d15a21a9192ef866c6b3aa6018a35f7d3c72ee4083eb1a8e06a4920d40e74b06"
   cp "$RUNTIME/files/lib/wine/x86_64-windows/xgameruntime.dll" ./xgameruntime-original.dll
   sha256sum -c SHA256SUMS
   ```

   All checks must pass. The SHA-256 manifest covers the bundled patched DLL, source patch, and the original DLL copied in this step.

4. With the game closed, apply the patched DLL **to the game's Wine prefix** (not to the globally installed runtime):

   ```bash
   python3 apply_fix.py
   ```

5. Open Nexus and launch the game using the regular **Play** button. Try online sign-in from the game's title screen.

**Game prefix ID:** The installer defaults to the game ID used during the original investigation (`595acf9e7266090e`). If your Nexus installation uses a different game ID, supply it explicitly:

```bash
NEXUS_GAME_ID="YOUR_16_CHARACTER_GAME_ID" python3 apply_fix.py
```

The game ID is the name of its directory under `~/.local/share/xodus-nexus/compatdata/`. Use the directory corresponding to **007 First Light**. The tool still requires the exact supported Standard runtime and validates the installed DLL before modifying anything.

The script also sets a **game-specific Wine DLL override** for `xgameruntime` to `native`. It does not replace the system's Wine library or other games' DLLs.

## Restore or test a newer official runtime

To restore the original DLL and its original default override in the **same validated Standard runtime**:

```bash
python3 apply_fix.py --restore
```

Use the same `NEXUS_GAME_ID` value if you set one for installation. The previous script name (`aplicar.py`) and the `--restaurar` argument remain available as backward-compatible aliases.

Before switching runtime families or updating Nexus/Proton, **restore the stock version first whenever the pinned build is still available**. After any update, check whether the official runtime fixed the issue before trying a newer workaround. **Do not force this DLL onto a different runtime build**: its binary interface or dependencies may have changed.

A DLC release on its own does not necessarily overwrite the Wine prefix. However, a runtime update, game reinstall, prefix migration, or prefix recreation can remove the DLL/override—or leave an outdated DLL in use. Keep your original backup until you no longer need this workaround.

## Diagnosis and what was fixed

In affected runs, Xbox sign-in and game entitlements succeeded. The game received HTTP **200 OK** and a **957-byte** IOI configuration response, then crashed with Windows access violation **`0xC0000005`** at `007FirstLight.exe+0xA23443`, reached through XGameRuntime's asynchronous callback dispatch.

With an instrumented **Standard** build, the final callback on the crashing thread was identified as `XUserGetTokenAndSignatureAsync`: success status, **33-byte** result consisting of a **32-byte** structure, a **null token**, and a **one-byte empty signature**. The source patch returns `E_GAMEUSER_NO_TOKEN_REQUIRED` (`0x89245105`) when a matched endpoint requires neither a token nor a signature. In the online test the patched call returned this status twice, and the connection proceeded.

This is evidence for the specific compatibility issue tested, **not a general-purpose repair for every sign-in error or crash**.

## Build from supplied source

The final DLL was built on Ubuntu 24.04 with MinGW-w64 (x86_64 POSIX), CMake, Ninja, WIDL, a 64-bit Wine toolchain, and C++ optimization `-O2`. The `source/` archives contain the pinned XGameRuntime source and Wine build inputs; upstream licenses remain included.

```bash
tar xf source/nexus-xgameruntime-b25c05f.tar.gz
mkdir wine-source
tar xf source/wine-build-inputs.tar.gz -C wine-source
cd nexus-xgameruntime
git apply ../standard-sem-token.patch
export PATH="/usr/lib/wine:$PATH"
cmake -S . -B build -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE=win64-target.cmake \
  -DCMAKE_CXX_FLAGS=-O2 \
  -DNEXUS_WINE_SOURCE="$PWD/../wine-source"
cmake --build build --target xgameruntime
```

`standard-sem-token.patch` is the **functional fix**. `standard-callback-trace.patch` adds **diagnostic instrumentation only** and is **not included** in the distributed final DLL. To reproduce callback tests, the original validation used GoogleTest pinned at `063de7e9578f82b369302001269680b4b1553359` with `ENABLE_TESTS=ON`: **2,805 checks, 400 callbacks, zero failures**.

## Included files

| Path | Purpose |
| --- | --- |
| `xgameruntime.dll` | Prebuilt compatibility DLL for the pinned Nexus Standard runtime |
| `standard-sem-token.patch` | Functional source-level workaround |
| `standard-callback-trace.patch` | Separate diagnostic-only patch |
| `apply_fix.py` | Guarded local apply/restore utility |
| `SHA256SUMS` | Integrity checks, including the original DLL copied from the installed runtime |
| `source/` | Reproducible source/build inputs and upstream licensing information |
| `TECHNICAL_REPORT.md` | Evidence, test results, caveats, and recovery notes |

## Security and support

Do **not** publish raw Wine/WinHTTP debug logs: they may contain Xbox authorization headers, session credentials, or signed request data. This repository intentionally includes **sanitized documentation, build inputs, patches, and the compatibility component**, not a personal Xbox session or game binaries.

For public discussion and maintenance, see [Nexus Launcher issue #666](https://github.com/domsvoboda/nexus-launcher/issues/666). This repository is a community reference and does not provide official support from Microsoft, IO Interactive, or the Nexus maintainers.

**License:** See [LICENSE](LICENSE) and the upstream notices in `source/`.