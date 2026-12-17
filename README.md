<p align="center"><img src="assets/branding/logo.png" width="92" alt="Fluxer Enhanced"></p>

# Fluxer Enhanced

**[English](README.md) | [Português Brasileiro](README.pt-BR.md)**

![Fluxer Enhanced](assets/branding/banner.png)

[![Release](https://img.shields.io/github/v/release/OLucassBR/ulanzi-fluxer-enhanced)](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/OLucassBR/ulanzi-fluxer-enhanced/total)](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/releases)
[![MIT](https://img.shields.io/badge/license-MIT-67E8BA)](LICENSE)
[![Linux](https://img.shields.io/badge/platform-Linux-232628)](docs/installation/README.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)](plugin/dependencies.arch.txt)
[![CI](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/actions/workflows/ci.yml/badge.svg)](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/actions/workflows/ci.yml)

A customizable Fluxer Desktop integration for Ulanzi D200 and Taurilanzi on Linux, featuring real-time voice controls, call monitoring and dynamic key rendering.

**[Download the installable ZIP](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/releases/download/v1.0.0/Fluxer-Enhanced-1.0.0.zip)** · [All releases](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/releases) · [Checksums](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/releases/download/v1.0.0/SHA256SUMS.txt)

## Five actions

![Square and Wide Key](assets/previews/acoes.png)

| Key | What it does |
|---|---|
| Microphone | Toggle, mute only or unmute only. Changes in Fluxer update the key. |
| Deafen | Toggle or set either state. Unmuting can also restore hearing according to Fluxer’s native behavior. |
| Call timer | Centered MM:SS or HH:MM:SS with stable digits, independent color, adjustable font, optional icon and time-only mode. |
| Voice channel | See connection status and long names with fitting, ellipsis or optional scrolling. Add audio indicators or duration. |
| Call summary | Arrange the channel, duration, microphone and audio indicators. Wide layout also shows connection status. |

## Gallery and customization

<img src="assets/previews/mic.gif" width="128" alt="Microphone"> <img src="assets/previews/teclas.png" width="510" alt="Key states">

The examples use synthetic data from the plugin renderer. The animation alternates confirmed example states. The Inspector image is a WebKitGTK capture from the earlier design retained in this release. These examples are software previews.

![11 themes](assets/themes/gallery.png)

Clean · Clean White · Clean Label · Solid · Outline · Fluxer Original · AMOLED · Minimalista · Neon · Glass · Monocromático

<details>
<summary>Property Inspector · Português brasileiro</summary>
<img src="assets/screenshots/inspector.png" width="360" alt="Property Inspector">
</details>

The Inspector is in Brazilian Portuguese. Choose **Básico** for key shape and behavior. Preview a theme, then choose **Aplicar tema**. Set **Editar estado** to change one state or all. **Avançado** controls alignment, typography, gradients, transparency, borders, shadows and positioning. Choose Outline, Filled or Rounded icons, or import a static PNG or simple SVG. Edits save per key. Wait for confirmation before closing.

Save a named theme to link multiple keys. Export it as JSON and import under an unused name. Global defaults and per-state overrides are supported. Local preview starts offline. The backend renders imported images at device resolution. [Configuration guide](docs/configuration/README.md)

## Requirements and compatibility

- Hardware baseline verified by the user on 0.2.1 with Ulanzi D200, CachyOS, KDE Plasma Wayland, Taurilanzi SDK 2 and native Fluxer Desktop. Square Key 196 × 196 and Wide Key 452 × 196. Repeat physical checks for this release.
- Use a session bus, StatusNotifierWatcher and a compatible DBusMenu. Other Linux distributions, desktops, app sandboxes, firmware and translations require verification. Self-hosted Fluxer uses the same desktop integration.
- System Python 3.10+, PyGObject, GLib/Gio, Cairo, Pango, libsoup 3, librsvg, Pillow and defusedxml. Inter is optional. [Dependencies](docs/installation/README.md)

On CachyOS or Arch Linux, install missing system packages through pacman. Only this system package step needs administrative access.

```bash
sudo pacman -S --needed python python-gobject python-cairo glib2 cairo pango libsoup3 librsvg python-pillow python-defusedxml
```

## Installation

Download **Fluxer-Enhanced-1.0.0.zip** and **SHA256SUMS.txt** from the same release. The Source ZIP is for development. Launch Taurilanzi once, then fully quit it including the tray. From your download directory run as your regular user.

```bash
grep '  Fluxer-Enhanced-1.0.0.zip$' SHA256SUMS.txt | sha256sum -c - &&
unzip Fluxer-Enhanced-1.0.0.zip -d fluxer-release &&
cd fluxer-release/io.github.taurilanzi.fluxerenhanced.sdPlugin
python3 -EsB manage.py dependencias
python3 -EsB manage.py verificar
python3 -EsB manage.py instalar
```

If both trees exist, append **--host d200x** or **--host desktop** to every management command. Choose the edition you actually use. Reopen Taurilanzi and drag a Fluxer Enhanced action onto an unused key. Select the key size in the Inspector.

### Manual installation

For a fresh install, copy the extracted .sdPlugin directory into **one** existing location below, relative to XDG_DATA_HOME (default ~/.local/share). Ensure run-plugin and manage.py are executable with `chmod +x run-plugin manage.py` inside that folder. Avoid double nesting.

- `io.github.taurilanzi.d200x/plugins/` → `--host d200x`
- `com.taurilanzi.desktop/plugins/` → `--host desktop`

### Update, remove or roll back

Close Taurilanzi. Run only the desired command from the new extracted package. Updates and removals automatically back up the previous plugin in fluxer-enhanced-backups beside plugins/. Replace ID with the dated directory name. Profiles and theme data remain separate.

| Operation / Operação | Command / Comando |
|---|---|
| Backup | `python3 -EsB manage.py backup` |
| Update / Atualizar | `python3 -EsB manage.py atualizar` |
| Remove / Remover | `python3 -EsB manage.py remover` |
| Restore / Restaurar | `python3 -EsB manage.py rollback --backup ID` |
| Diagnostics / Diagnóstico | `python3 -EsB manage.py diagnostico` |

## Architecture and privacy

Taurilanzi sends SDK events over a loopback WebSocket. One shared event-driven D-Bus monitor discovers the Fluxer tray menu dynamically. Commands wait for actual menu changes. Real-time bidirectional synchronization follows external changes without automatically repeating toggles. A shared clock and bounded image caches avoid continuous redraws. [Architecture](docs/development/README.md)

No personal tokens, bots, OAuth login, server modifications or changes to the system microphone are required. Channel names may appear on keys. Redact screenshots and diagnostics before sharing.

## FAQ and limitations

**Why is the time shorter?** Starting during a call counts only the interval observed since startup. Channel changes can optionally restart the timer.

**Why is the state unavailable?** Check the native executable, session bus and tray menu. Menu labels and ownership must be recognizable. If the Inspector stalls, check **Avançado → Diagnóstico**, request a new preview and verify dependencies. [Troubleshooting](docs/troubleshooting/README.md)

**Do gestures work on every key?** They depend on the host delivering consistent press and release events. Try the command-free gesture test on a spare key outside a call.

## Contributing, credits and license

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Issues](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/issues) · [Changelog](CHANGELOG.md) · [MIT](LICENSE) · [Notices](THIRD_PARTY_NOTICES.md)

By OLucassBR. Thanks to the Fluxer and Taurilanzi communities, MPRIS Now Playing, PodsHub and Discord Enhanced for inspiration and interface references.

Fluxer Enhanced is an independent, community-developed project and is not officially affiliated with, endorsed by, or sponsored by Fluxer, Ulanzi or Taurilanzi.
