# Troubleshooting

- **No category** — verify the correct edition, executable bit on run-plugin, single directory level and system Python dependencies. Fully restart Taurilanzi.
- **Unavailable voice state** — keep one native Fluxer tray item active in the same graphical session. Verify that StatusNotifierWatcher and DBusMenu are available. The binary must match the same-user executable found on PATH or one of the paths in descoberta.py. Unknown menus fail closed.
- **No preview** — open Avançado → Diagnóstico, check control initialization and request a new preview. Test `python3 -B scripts/diagnose.py --core` from the source tree, then repeat without --core from a graphical session. A standalone HTML file has no host persistence.
- **Invalid theme** — keep a private copy of the library before recovery. Try an exported JSON under a new name. Never attach personal libraries to a public issue.
- **Gestures** — use a spare key outside calls, enable Testar gestos sem comandos, and confirm down/up events before configuring long or double actions.
