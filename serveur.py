"""Serveur de jeu sur le réseau local, sans dépendance externe."""

import argparse
import json
from contextlib import closing
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import sqlite3
from urllib.parse import parse_qs, urlsplit


ROOT = Path(__file__).resolve().parent
TEXT_IDS = range(1, 5)
MAX_BODY = 8192
MAX_COUNT = 2**53 - 1
DOCUMENT_PATH = re.compile(r"/documents/(?:lessard-hamel|brousseau|tayama|thibault)(?:\.pdf|-[1-7]\.webp)")


class GameServer(ThreadingHTTPServer):
    def __init__(self, address, database):
        self.database = database
        with closing(sqlite3.connect(database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            legacy = db.execute("""
                SELECT sql FROM sqlite_master
                WHERE type = 'table' AND name = 'reponses_occurrences'
            """).fetchone()
            needs_migration = legacy is not None and "texte BETWEEN 1 AND 3" in legacy[0]
            if needs_migration:
                db.execute("ALTER TABLE reponses_occurrences RENAME TO anciennes_occurrences")
            db.execute("""
                CREATE TABLE IF NOT EXISTS reponses_occurrences (
                    texte INTEGER NOT NULL CHECK (texte >= 1),
                    equipe TEXT NOT NULL,
                    cle_equipe TEXT NOT NULL,
                    mot_1 INTEGER NOT NULL CHECK (mot_1 >= 0),
                    mot_2 INTEGER NOT NULL CHECK (mot_2 >= 0),
                    mot_3 INTEGER NOT NULL CHECK (mot_3 >= 0),
                    mot_4 INTEGER NOT NULL CHECK (mot_4 >= 0),
                    PRIMARY KEY (texte, cle_equipe)
                )
            """)
            if needs_migration:
                db.execute("""
                    INSERT INTO reponses_occurrences
                    SELECT texte, equipe, cle_equipe, mot_1, mot_2, mot_3, mot_4
                    FROM anciennes_occurrences ORDER BY rowid
                """)
                db.execute("DROP TABLE anciennes_occurrences")
        super().__init__(address, GameHandler)


class GameHandler(BaseHTTPRequestHandler):
    timeout = 10

    def send_data(self, status, content_type, data):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, status, value):
        self.send_data(status, "application/json; charset=utf-8",
                       json.dumps(value, ensure_ascii=False).encode("utf-8"))

    def is_organizer(self):
        bound_address = self.connection.getsockname()[0]
        if self.client_address[0] != bound_address:
            return False
        port = self.server.server_port
        names = (bound_address, "localhost") if bound_address == "127.0.0.1" else (bound_address,)
        hosts = {host for name in names for host in (name, f"{name}:{port}")}
        return self.headers.get("Host") in hosts

    def do_GET(self):
        url = urlsplit(self.path)
        path = url.path
        organizer = self.is_organizer()
        if path in {"/resultats", "/api/resultats"} and not organizer:
            self.send_json(HTTPStatus.FORBIDDEN, {"erreur": "Page réservée à l’ordinateur de l’organisation."})
        elif path in {"/", "/index.html", "/resultats"}:
            page = (ROOT / "index.html").read_bytes()
            if organizer and "texte" not in parse_qs(url.query):
                link = (b'<a class="host-link" href="/">Retour aux documents</a>' if path == "/resultats"
                        else b'<a class="host-link" href="/resultats">R&eacute;sultats</a>')
                page = page.replace(b"<!-- organizer-navigation -->", link, 1)
            self.send_data(HTTPStatus.OK, "text/html; charset=utf-8", page)
        elif path == "/api/resultats":
            with closing(sqlite3.connect(self.server.database)) as db:
                rows = db.execute("""
                    SELECT texte, equipe, mot_1, mot_2, mot_3, mot_4
                    FROM reponses_occurrences ORDER BY rowid
                """).fetchall()
            self.send_json(HTTPStatus.OK, [
                {"texte": texte, "equipe": equipe, "estimations": counts}
                for texte, equipe, *counts in rows
            ])
        elif DOCUMENT_PATH.fullmatch(path) and (document := ROOT / path[1:]).is_file():
            content_type = "application/pdf" if document.suffix == ".pdf" else "image/webp"
            self.send_data(HTTPStatus.OK, content_type, document.read_bytes())
        else:
            self.send_json(HTTPStatus.NOT_FOUND, {"erreur": "Page introuvable."})

    def do_POST(self):
        if self.path != "/api/reponses":
            self.send_json(HTTPStatus.NOT_FOUND, {"erreur": "Page introuvable."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= MAX_BODY or self.headers.get_content_type() != "application/json":
                raise ValueError
            data = json.loads(self.rfile.read(length))
            texte = data["texte"]
            equipe = " ".join(data["equipe"].split())
            estimates = data["estimations"]
            if (type(texte) is not int or texte not in TEXT_IDS
                    or not 1 <= len(equipe) <= 60 or not isinstance(estimates, list)
                    or len(estimates) != 4
                    or any(type(value) is not int or not 0 <= value <= MAX_COUNT for value in estimates)):
                raise ValueError
            equipe.encode("utf-8")
        except (AttributeError, KeyError, OSError, TypeError, ValueError):
            self.send_json(HTTPStatus.BAD_REQUEST, {"erreur": "Entrez le nom d’équipe et quatre nombres entiers de 0 ou plus."})
            return

        key = equipe.casefold()
        try:
            with closing(sqlite3.connect(self.server.database)) as db, db:
                db.execute("INSERT INTO reponses_occurrences VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
                           (texte, equipe, key, *estimates))
                saved = db.execute("""
                    SELECT mot_1, mot_2, mot_3, mot_4 FROM reponses_occurrences
                    WHERE texte = ? AND cle_equipe = ?
                """, (texte, key)).fetchone()
        except sqlite3.Error:
            self.send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"erreur": "Enregistrement indisponible. Réessayez."})
            return

        if saved == tuple(estimates):
            self.send_json(HTTPStatus.OK, {"ok": True})
        else:
            self.send_json(HTTPStatus.CONFLICT, {"erreur": "Cette équipe a déjà répondu pour ce texte."})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--base", type=Path, default=ROOT / "reponses.sqlite3",
                        help="Fichier SQLite à utiliser pour cette partie")
    args = parser.parse_args()
    with GameServer(("0.0.0.0", args.port), args.base) as server:
        print(f"Résultats sur cet ordinateur : http://127.0.0.1:{server.server_port}/resultats")
        print(f"Pour les QR : ouvrir http://ADRESSE-IPV4:{server.server_port}/ depuis cet ordinateur.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
