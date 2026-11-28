"""Serveur de jeu sur le r�seau local, sans d�pendance externe."""

import argparse
import json
from contextlib import closing
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sqlite3
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent
TEXT_IDS = range(1, 6)
MAX_BODY = 8192


class GameServer(ThreadingHTTPServer):
    def __init__(self, address, database):
        self.database = database
        with closing(sqlite3.connect(database)) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS reponses (
                    texte INTEGER NOT NULL CHECK (texte BETWEEN 1 AND 5),
                    equipe TEXT NOT NULL,
                    cle_equipe TEXT NOT NULL,
                    proposition TEXT NOT NULL,
                    PRIMARY KEY (texte, cle_equipe)
                )
            """)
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
        port = self.server.server_port
        hosts = {"127.0.0.1", "localhost", f"127.0.0.1:{port}", f"localhost:{port}"}
        return self.client_address[0] == "127.0.0.1" and self.headers.get("Host") in hosts

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in {"/resultats", "/api/resultats"} and not self.is_organizer():
            self.send_json(HTTPStatus.FORBIDDEN, {"erreur": "Page r�serv�e � l'ordinateur de l'organisation."})
        elif path in {"/", "/index.html", "/resultats"}:
            self.send_data(HTTPStatus.OK, "text/html; charset=utf-8", (ROOT / "index.html").read_bytes())
        elif path == "/api/resultats":
            with closing(sqlite3.connect(self.server.database)) as db:
                rows = db.execute("SELECT texte, proposition FROM reponses ORDER BY rowid").fetchall()
            self.send_json(HTTPStatus.OK, [{"texte": texte, "proposition": guess} for texte, guess in rows])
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
            guess = data["proposition"].strip()
            if (type(texte) is not int or texte not in TEXT_IDS
                    or not 1 <= len(equipe) <= 60 or not 1 <= len(guess) <= 300):
                raise ValueError
            equipe.encode("utf-8")
            guess.encode("utf-8")
        except (AttributeError, KeyError, OSError, TypeError, ValueError):
            self.send_json(HTTPStatus.BAD_REQUEST, {"erreur": "V�rifiez le nom d'�quipe et la r�ponse."})
            return

        key = equipe.casefold()
        try:
            with closing(sqlite3.connect(self.server.database)) as db, db:
                db.execute("INSERT INTO reponses VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING",
                           (texte, equipe, key, guess))
                saved, = db.execute("SELECT proposition FROM reponses WHERE texte = ? AND cle_equipe = ?",
                                    (texte, key)).fetchone()
        except sqlite3.Error:
            self.send_json(HTTPStatus.SERVICE_UNAVAILABLE, {"erreur": "Enregistrement indisponible. R�essayez."})
            return

        if saved == guess:
            self.send_json(HTTPStatus.OK, {"ok": True})
        else:
            self.send_json(HTTPStatus.CONFLICT, {"erreur": "Cette �quipe a d�j� r�pondu pour ce texte."})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--base", type=Path, default=ROOT / "reponses.sqlite3",
                        help="Fichier SQLite � utiliser pour cette partie")
    args = parser.parse_args()
    with GameServer(("0.0.0.0", args.port), args.base) as server:
        print(f"R�sultats sur cet ordinateur : http://127.0.0.1:{server.server_port}/resultats")
        print(f"Pour les QR : ouvrir http://ADRESSE-IPV4:{server.server_port}/ depuis cet ordinateur.")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
