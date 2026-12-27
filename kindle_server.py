#!/usr/bin/env python3
"""Ultra-lightweight, zero-JS Calibre library web UI built for Kindle e-ink browsers."""

import argparse
import html
import mimetypes
import os
import pathlib
import sqlite3
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FORMAT_ORDER = {"AZW3": 0, "MOBI": 1, "PDF": 2, "AZW": 3, "EPUB": 4}
MIME_MAP = {
    "AZW3": "application/vnd.amazon.ebook",
    "MOBI": "application/x-mobipocket-ebook",
    "AZW": "application/vnd.amazon.ebook",
    "PDF": "application/pdf",
    "EPUB": "application/epub+zip",
}

PAGE_CSS = (
    "body{font-family:sans-serif;background:#fff;color:#000;margin:0;padding:12px;"
    "font-size:18px;line-height:1.35}"
    "h1{font-size:24px;margin:0 0 10px 0;border-bottom:2px solid #000;padding-bottom:6px}"
    "form{margin:0 0 14px 0}"
    "input[type=text]{font-size:18px;padding:8px;width:65%;max-width:420px;"
    "border:2px solid #000;background:#fff;color:#000}"
    "button,a.btn{display:inline-block;font-size:16px;font-weight:bold;padding:8px 12px;"
    "border:2px solid #000;background:#fff;color:#000;text-decoration:none;margin:4px 6px 4px 0}"
    "a.btn-primary{background:#000;color:#fff}"
    ".book{border-bottom:1px solid #000;padding:10px 0}"
    ".title{font-size:19px;font-weight:bold;margin:0 0 2px 0}"
    ".author{font-size:15px;margin:0 0 6px 0}"
    ".meta{font-size:14px;margin-top:4px}"
)


def _connect_ro(db_path: str) -> sqlite3.Connection:
    uri = pathlib.Path(db_path).resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=5)
    conn.row_factory = sqlite3.Row
    return conn


def get_books(db_path: str, query: str = "") -> list[dict]:
    conn = _connect_ro(db_path)
    try:
        q = query.strip().lower()
        rows = conn.execute(
            """
            SELECT b.id, b.title, b.path,
                   COALESCE(GROUP_CONCAT(DISTINCT a.name), 'Unknown') AS authors
            FROM books b
            LEFT JOIN books_authors_link bal ON bal.book = b.id
            LEFT JOIN authors a ON a.id = bal.author
            GROUP BY b.id
            ORDER BY b.id DESC
            """
        ).fetchall()
        data_rows = conn.execute(
            "SELECT book, format, name, uncompressed_size FROM data"
        ).fetchall()
        formats_by_book: dict[int, list[tuple[str, str, int]]] = {}
        for d in data_rows:
            formats_by_book.setdefault(d["book"], []).append(
                (d["format"].upper(), d["name"], d["uncompressed_size"] or 0)
            )
        books = []
        for r in rows:
            title = r["title"] or "Untitled"
            authors = (r["authors"] or "Unknown").replace(",", ", ")
            if q and q not in title.lower() and q not in authors.lower():
                continue
            fmts = formats_by_book.get(r["id"], [])
            fmts.sort(key=lambda x: FORMAT_ORDER.get(x[0], 99))
            books.append(
                {
                    "id": r["id"],
                    "title": title,
                    "author": authors,
                    "path": r["path"],
                    "formats": fmts,
                }
            )
        return books
    finally:
        conn.close()


def get_book_file(library_dir: str, db_path: str, book_id: int, fmt: str):
    conn = _connect_ro(db_path)
    try:
        row = conn.execute(
            """
            SELECT b.path, d.name, d.format
            FROM books b
            JOIN data d ON d.book = b.id
            WHERE b.id = ? AND UPPER(d.format) = ?
            LIMIT 1
            """,
            (book_id, fmt.upper()),
        ).fetchone()
        if not row:
            return None, None, None
        rel_path, fname, actual_fmt = row
        ext = actual_fmt.lower()
        candidate = os.path.realpath(os.path.join(library_dir, rel_path, f"{fname}.{ext}"))
        lib_real = os.path.realpath(library_dir)
        if not candidate.startswith(lib_real + os.sep) or not os.path.isfile(candidate):
            return None, None, None
        dl_name = f"{fname}.{ext}"
        return candidate, dl_name, actual_fmt.upper()
    finally:
        conn.close()


def format_size(num_bytes: int) -> str:
    if num_bytes >= 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.1f} MB"
    return f"{max(1, num_bytes // 1024)} KB"


def make_handler(library_dir: str, db_path: str, site_title: str):
    class KindleHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def _send_bytes(self, status: int, content_type: str, body: bytes, head_only: bool = False):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if not head_only:
                self.wfile.write(body)

        def _handle(self, head_only: bool = False):
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            if path.startswith("/dl/"):
                parts = path.strip("/").split("/")
                if len(parts) == 3 and parts[1].isdigit():
                    book_id = int(parts[1])
                    fmt = urllib.parse.unquote(parts[2])
                    fpath, dl_name, actual_fmt = get_book_file(library_dir, db_path, book_id, fmt)
                    if fpath:
                        ctype = (
                            MIME_MAP.get(actual_fmt)
                            or mimetypes.guess_type(fpath)[0]
                            or "application/octet-stream"
                        )
                        size = os.path.getsize(fpath)
                        safe_ascii = (
                            dl_name.encode("ascii", "ignore").decode("ascii")
                            or f"book.{actual_fmt.lower()}"
                        )
                        quoted_utf8 = urllib.parse.quote(dl_name)
                        self.send_response(200)
                        self.send_header("Content-Type", ctype)
                        self.send_header("Content-Length", str(size))
                        self.send_header(
                            "Content-Disposition",
                            f'attachment; filename="{safe_ascii}"; filename*=UTF-8\'\'{quoted_utf8}',
                        )
                        self.end_headers()
                        if not head_only:
                            with open(fpath, "rb") as f:
                                while True:
                                    chunk = f.read(65536)
                                    if not chunk:
                                        break
                                    self.wfile.write(chunk)
                        return
                self._send_bytes(404, "text/plain; charset=utf-8", b"Not found", head_only)
                return

            if path in ("/", ""):
                qs = urllib.parse.parse_qs(parsed.query)
                q = qs.get("q", [""])[0]
                try:
                    books = get_books(db_path, q)
                except Exception as exc:
                    self._send_bytes(
                        500,
                        "text/plain; charset=utf-8",
                        f"Error reading library: {exc}".encode("utf-8"),
                        head_only,
                    )
                    return

                items = []
                for b in books:
                    btns = []
                    for fmt, _name, sz in b["formats"]:
                        cls = "btn btn-primary" if fmt in ("AZW3", "MOBI") else "btn"
                        btns.append(
                            f'<a class="{cls}" href="/dl/{b["id"]}/{urllib.parse.quote(fmt)}">'
                            f"{html.escape(fmt)} ({format_size(sz)})</a>"
                        )
                    if not btns:
                        btns.append('<span class="meta">No formats</span>')
                    items.append(
                        '<div class="book">'
                        f'<div class="title">{html.escape(b["title"])}</div>'
                        f'<div class="author">{html.escape(b["author"])}</div>'
                        f'<div>{"".join(btns)}</div>'
                        "</div>"
                    )

                clear_link = ' <a class="btn" href="/">All</a>' if q else ""
                doc = (
                    "<!DOCTYPE html><html lang='en'><head>"
                    "<meta charset='utf-8'>"
                    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                    f"<title>{html.escape(site_title)}</title>"
                    f"<style>{PAGE_CSS}</style></head><body>"
                    f"<h1>{html.escape(site_title)} ({len(books)})</h1>"
                    '<form method="get" action="/">'
                    f'<input type="text" name="q" value="{html.escape(q)}" '
                    'placeholder="Search title or author...">'
                    f' <button type="submit">Search</button>{clear_link}</form>'
                    f'{"".join(items) if items else "<p>No results.</p>"}'
                    "</body></html>"
                )
                self._send_bytes(200, "text/html; charset=utf-8", doc.encode("utf-8"), head_only)
                return

            self._send_bytes(404, "text/plain; charset=utf-8", b"Not found", head_only)

        def do_GET(self):
            self._handle(head_only=False)

        def do_HEAD(self):
            self._handle(head_only=True)

    return KindleHandler


def main():
    parser = argparse.ArgumentParser(
        description="Lightweight, zero-JS Calibre library page for Kindle e-ink browsers."
    )
    parser.add_argument(
        "--library",
        default=os.environ.get("CALIBRE_LIBRARY", "./library"),
        help="Path to Calibre library directory containing metadata.db (env: CALIBRE_LIBRARY)",
    )
    parser.add_argument(
        "--host",
        default=os.environ.get("HOST", "0.0.0.0"),
        help="Bind host (default: 0.0.0.0, env: HOST)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("PORT", "8084")),
        help="Bind port (default: 8084, env: PORT)",
    )
    parser.add_argument(
        "--title",
        default=os.environ.get("SITE_TITLE", "Books"),
        help="Page heading/title (default: Books, env: SITE_TITLE)",
    )
    args = parser.parse_args()

    library_dir = os.path.abspath(args.library)
    db_path = os.path.join(library_dir, "metadata.db")
    if not os.path.isfile(db_path):
        raise SystemExit(f"metadata.db not found at: {db_path}")

    handler = make_handler(library_dir, db_path, args.title)
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"{args.title} server running on http://{args.host}:{args.port} (library: {library_dir})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
