# md-router

Route `.md` file clicks to different apps based on path.

Open `.md` files inside an Obsidian vault in Obsidian, files everywhere else in VS Code (or any other app you choose). Configurable via a small browser-based settings UI.

## Why

macOS associates each file extension with a single default app. There's no built-in way to say "open `.md` files in folder A with Obsidian, but `.md` files in folder B with VS Code."

This is a tiny macOS app that fills that gap. It registers itself as the default `.md` handler and routes clicks based on the file's path.

It also works around a class of terminal issues: terminals like Ghostty/cmux block custom URL schemes (`obsidian://`, `slack://`, etc.) at the click handler level. By using `file://` links and routing at the OS level, you sidestep the terminal's scheme allowlist entirely.

## Install

```sh
git clone https://github.com/sanghunka/md-router
cd md-router
brew install duti           # required for default app registration
./install.sh
```

After install, double-click `md-router.app` in `/Applications` to open the settings UI.

### Requirements

- macOS
- Python 3 (any version with `http.server` — i.e. all of them). On a fresh macOS install, run `xcode-select --install` first.
- [duti](https://github.com/moretension/duti) for default app registration: `brew install duti`

## How it works

```
.md click → macOS opens the default .md handler (md-router.app)
          → AppleScript wrapper invokes router.py with the file path
          → router.py checks routes:
              - path inside a configured route → opens with that app
                (Obsidian routes get converted to obsidian:// URLs)
              - no match → opens with the default app
```

The whole thing is:
- A 10-line AppleScript wrapper that hands files off to Python
- A 250-line Python script (stdlib only) that does the routing and serves a settings UI
- A 60-line install script that compiles the AppleScript and registers the bundle

## Configure

Double-click `md-router.app` to open the settings UI in your browser.

- **Path Routes**: each route is a path prefix and an app. If a clicked file's path starts with the route's path, that app is used. Obsidian routes auto-convert to `obsidian://` URLs.
- **Default App**: used for files that don't match any path route.

The native macOS folder picker and app picker are wired in via `osascript`.

Settings live at `~/Library/Application Support/md-router/config.json`.

## License

MIT
