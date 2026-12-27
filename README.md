# kindle-calibre-lite

Ultra-lightweight, zero-JavaScript web UI for downloading books from a **Calibre** or **Calibre-Web-Automated** library on a Kindle e-ink browser.

**Live demo:** https://player798xy.github.io/kindle-calibre-lite/

## Why?

Modern library UIs (like Calibre-Web) are great on a PC or phone, but slow and cramped on the Kindle browser. This single Python file reads `metadata.db` directly (read-only) and serves a crisp black-and-white page that loads instantly over your local network.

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

## License

MIT — see [LICENSE](LICENSE).
