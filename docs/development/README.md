# Architecture and releases

The manifest supplies the version. The run-plugin launcher starts system Python with isolated user packages and removes library overrides inherited from an AppImage. A libsoup client registers with the host on the loopback WebSocket. It discards its runtime on disconnect, retries after 250, 500, 1000 and 2000 ms, then exits. Restart the host after a longer outage.

- plugin/fluxer_local discovers the tray through StatusNotifierWatcher. It matches the D-Bus process owner against the local executable and user. It subscribes to menu and ownership signals, re-reads layout IDs, checks enabled and visible flags and serializes requests. A click delivery is distinct from a confirmed state change. Ambiguity blocks retries.
- plugin/fluxer/runtime.py shares a monitor across keys. panel.py routes SDK events, interaction.py schedules deadlines and dashboard.py composes observed durations using monotonic time. Context removal releases pending gestures. Rendered images and imported assets have bounded caches of 24 and 12 entries.
- inspector.html loads schema.js, fallback.js and inspector.js. Local controls start without a backend. Native-size previews use the Python renderer. Settings use fluxer020 with legacy fluxer reads. The theme library is written through a temporary file and atomic replacement.
- tests/electron.py supplies synthetic menu transitions. The WebSocket test uses anonymous pipes. The JavaScriptCore harness uses a mock DOM. Run `python3 -B scripts/diagnose.py` on a graphical session for WebKitGTK with an in-memory host. Run `python3 -B scripts/demos.py` to create demos/inspector.html for offline use and `python3 -B scripts/branding.py` for branding.

## Releasing

1. Change Version in plugin/manifest.json to a stable semantic version. Regenerate schema and examples with scripts/demos.py. Copy demos/acoes.png and demos/teclas.png to assets/previews/. Update CHANGELOG.md, both guides and docs/development/vX.Y.Z.md with installation and compatibility notes.
2. Review files and refresh scripts/files.txt including the new notes. Use `git ls-files | LC_ALL=C sort` after staging reviewed files. Run `bash scripts/check.sh`. To test a migration set BASELINE_ZIP to a trusted prior installer. Use `python3 -B scripts/source.py` for deterministic archives from the reviewed checkout. Verify with `(cd dist && sha256sum -c SHA256SUMS.txt)`.
3. Merge to main and wait for CI. From that commit run `git tag vX.Y.Z` and `git push origin vX.Y.Z` using the actual version. The stable release workflow checks the tag and runs the tests again before uploading the three files. The initial v1.0.0 is reserved for the maintainer via GitHub CLI.
4. Review the published notes, download both ZIPs and checksums anonymously, verify the hashes and rerun scripts/upgrade_test.py with PLUGIN_ZIP pointing to the downloaded file. Never move a published tag. Resolve failures with a new patch version.

## CI and reproducibility

The launcher always runs /usr/bin/python3. Argument parsing and help use the standard library. The installer and integration tests separately load the native libraries and exercise the Unix signal binding. Child processes use a disposable home with no desktop session variables. Failures include bounded, sanitized output.

Both archives use ZIP_STORED, sorted paths, fixed UTC-independent timestamp fields and explicit Unix modes. This avoids differences between zlib and zlib-ng. Build from checked-in images and schema. Regenerate font-dependent fixtures only in the temporary test directory. The initial release uses test-packages from the successful main push run for the exact release commit, after byte comparison against the local build.
