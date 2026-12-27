# kindle-calibre-lite

Ultra-lightweight, zero-JavaScript web UI for downloading books from a **[Calibre](https://calibre-ebook.com/)** or **[Calibre-Web-Automated](https://github.com/crocodilestick/Calibre-Web-Automated)** library on a Kindle e-ink browser.

**Live demo:** https://player798xy.github.io/kindle-calibre-lite/

## Why?

Modern library UIs (like [Calibre-Web](https://github.com/janeczku/calibre-web) and [Calibre-Web-Automated](https://github.com/crocodilestick/Calibre-Web-Automated)) are great on a PC or phone, but slow and cramped on the Kindle browser. This single Python file reads `metadata.db` directly (read-only) and serves a crisp black-and-white page that loads instantly over your local network.

## Recommended pairing

This tool is meant to run *alongside* a full library manager (not replace it):

- **[Calibre-Web-Automated](https://github.com/crocodilestick/Calibre-Web-Automated)** *(what I use, on [CasaOS](https://casaos.io/))* — upload books, manage metadata, and auto-convert to `AZW3`
- **[Calibre-Web](https://github.com/janeczku/calibre-web)** or desktop **[Calibre](https://calibre-ebook.com/)** — also fully compatible, since all of them share the same `metadata.db` format
- **kindle-calibre-lite** — fast, login-free download page for the Kindle e-ink browser

## Features

- **Single file, zero dependencies** — pure Python 3 stdlib (no Docker, no Flask, no PHP)
- **Zero JavaScript** — pure HTML + minimal B&W e-ink CSS
- **Read-only SQLite** — reads `metadata.db` live; newly added or converted books show up immediately
- **Kindle-first buttons** — `AZW3` and `MOBI` highlighted as primary dark buttons
- **Simple search** — plain HTML `GET` search by title or author
- **Path-traversal safe** — validates resolved file paths stay inside your library folder

## Quick Start

```bash
python3 kindle_server.py --library /path/to/calibre-library --port 8084
```

Then open `http://<your-server-ip>:8084` in your Kindle browser and bookmark it.

### Options

| Flag | Env var | Default | Description |
| --- | --- | --- | --- |
| `--library` | `CALIBRE_LIBRARY` | `./library` | Folder containing `metadata.db` |
| `--host` | `HOST` | `0.0.0.0` | Interface to bind |
| `--port` | `PORT` | `8084` | Port to listen on |
| `--title` | `SITE_TITLE` | `Books` | Page heading and browser title |

## Run as a systemd service (Linux / CasaOS)

1. Edit `User`, `ExecStart`, and paths in [`kindle-calibre-lite.service`](kindle-calibre-lite.service).
2. Copy and enable it:

```bash
sudo cp kindle-calibre-lite.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now kindle-calibre-lite
```

## Set up with an AI Agent

Copy and paste this prompt into your AI coding agent (e.g. Antigravity, Claude Code, Codex) and fill in your server details if needed:

```text
Set up https://github.com/Player798xy/kindle-calibre-lite on my server so I can download books from my Calibre / Calibre-Web-Automated library on my Kindle browser.

1. Find my existing Calibre library directory (containing metadata.db).
2. Download kindle_server.py and check that port 8084 is free (pick another free port if it's in use).
3. Install and enable it as a systemd service using kindle-calibre-lite.service so it starts automatically on boot (no Docker or extra Python packages needed).
4. Verify the page returns HTTP 200 and a book download works.
5. Reply with the exact http://<server-ip>:<port> URL I should bookmark on my Kindle.
```

## License

MIT — see [LICENSE](LICENSE).
