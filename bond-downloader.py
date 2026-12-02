import os
import re
import sys
import json
import queue
import argparse
import threading
from difflib import SequenceMatcher
from urllib.parse import urlparse
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import requests

API_URL = "https://mediathekviewweb.de/api/query"
USER_AGENT = "Mozilla/5.0 (compatible; BondIMDbPlexDownloader/2.3)"

# Alle 25 offiziellen James-Bond-Kinofilme (Eon) mit deutschem Kinotitel,
# englischem Originaltitel, Erscheinungsjahr und IMDb-ID.
BOND_MOVIES = [
    {
        "de": "James Bond 007 - Jagt Dr. No",
        "en": "Dr. No",
        "aliases": ["jagt dr no", "dr no", "doktor no", "james bond jagt dr no"],
        "year": 1962,
        "imdb": "tt0055928",
    },
    {
        "de": "James Bond 007 - Liebesgrüße aus Moskau",
        "en": "From Russia with Love",
        "aliases": ["liebesgrüße aus moskau", "from russia with love"],
        "year": 1963,
        "imdb": "tt0057076",
    },
    {
        "de": "James Bond 007 - Goldfinger",
        "en": "Goldfinger",
        "aliases": ["goldfinger"],
        "year": 1964,
        "imdb": "tt0058150",
    },
    {
        "de": "James Bond 007 - Feuerball",
        "en": "Thunderball",
        "aliases": ["feuerball", "thunderball"],
        "year": 1965,
        "imdb": "tt0059800",
    },
    {
        "de": "James Bond 007 - Man lebt nur zweimal",
        "en": "You Only Live Twice",
        "aliases": ["man lebt nur zweimal", "you only live twice"],
        "year": 1967,
        "imdb": "tt0062512",
    },
    {
        "de": "James Bond 007 - Im Geheimdienst Ihrer Majestät",
        "en": "On Her Majesty's Secret Service",
        "aliases": ["im geheimdienst ihrer majestät", "on her majesty's secret service"],
        "year": 1969,
        "imdb": "tt0064757",
    },
    {
        "de": "James Bond 007 - Diamantenfieber",
        "en": "Diamonds Are Forever",
        "aliases": ["diamantenfieber", "diamonds are forever"],
        "year": 1971,
        "imdb": "tt0066995",
    },
    {
        "de": "James Bond 007 - Leben und sterben lassen",
        "en": "Live and Let Die",
        "aliases": ["leben und sterben lassen", "live and let die"],
        "year": 1973,
        "imdb": "tt0070328",
    },
    {
        "de": "James Bond 007 - Der Mann mit dem goldenen Colt",
        "en": "The Man with the Golden Gun",
        "aliases": ["der mann mit dem goldenen colt", "mann mit dem goldenen colt", "the man with the golden gun"],
        "year": 1974,
        "imdb": "tt0071807",
    },
    {
        "de": "James Bond 007 - Der Spion, der mich liebte",
        "en": "The Spy Who Loved Me",
        "aliases": ["der spion der mich liebte", "spion der mich liebte", "the spy who loved me"],
        "year": 1977,
        "imdb": "tt0076752",
    },
    {
        "de": "James Bond 007 - Moonraker - Streng geheim",
        "en": "Moonraker",
        "aliases": ["moonraker", "moonraker streng geheim"],
        "year": 1979,
        "imdb": "tt0079574",
    },
    {
        "de": "James Bond 007 - In tödlicher Mission",
        "en": "For Your Eyes Only",
        "aliases": ["in tödlicher mission", "for your eyes only"],
        "year": 1981,
        "imdb": "tt0082398",
    },
    {
        "de": "James Bond 007 - Octopussy",
        "en": "Octopussy",
        "aliases": ["octopussy"],
        "year": 1983,
        "imdb": "tt0086034",
    },
    {
        "de": "James Bond 007 - Im Angesicht des Todes",
        "en": "A View to a Kill",
        "aliases": ["im angesicht des todes", "a view to a kill"],
        "year": 1985,
        "imdb": "tt0090264",
    },
    {
        "de": "James Bond 007 - Der Hauch des Todes",
        "en": "The Living Daylights",
        "aliases": ["der hauch des todes", "hauch des todes", "the living daylights"],
        "year": 1987,
        "imdb": "tt0093428",
    },
    {
        "de": "James Bond 007 - Lizenz zum Töten",
        "en": "Licence to Kill",
        "aliases": ["lizenz zum töten", "licence to kill", "license to kill"],
        "year": 1989,
        "imdb": "tt0097742",
    },
    {
        "de": "James Bond 007 - GoldenEye",
        "en": "GoldenEye",
        "aliases": ["goldeneye", "golden eye"],
        "year": 1995,
        "imdb": "tt0113189",
    },
    {
        "de": "James Bond 007 - Der Morgen stirbt nie",
        "en": "Tomorrow Never Dies",
        "aliases": ["der morgen stirbt nie", "morgen stirbt nie", "tomorrow never dies"],
        "year": 1997,
        "imdb": "tt0120347",
    },
    {
        "de": "James Bond 007 - Die Welt ist nicht genug",
        "en": "The World Is Not Enough",
        "aliases": ["die welt ist nicht genug", "the world is not enough"],
        "year": 1999,
        "imdb": "tt0143145",
    },
    {
        "de": "James Bond 007 - Stirb an einem anderen Tag",
        "en": "Die Another Day",
        "aliases": ["stirb an einem anderen tag", "die another day"],
        "year": 2002,
        "imdb": "tt0246460",
    },
    {
        "de": "James Bond 007 - Casino Royale",
        "en": "Casino Royale",
        "aliases": ["casino royale"],
        "year": 2006,
        "imdb": "tt0381061",
    },
    {
        "de": "James Bond 007 - Ein Quantum Trost",
        "en": "Quantum of Solace",
        "aliases": ["ein quantum trost", "quantum trost", "quantum of solace"],
        "year": 2008,
        "imdb": "tt0830515",
    },
    {
        "de": "James Bond 007 - Skyfall",
        "en": "Skyfall",
        "aliases": ["skyfall"],
        "year": 2012,
        "imdb": "tt1074638",
    },
    {
        "de": "James Bond 007 - Spectre",
        "en": "Spectre",
        "aliases": ["spectre"],
        "year": 2015,
        "imdb": "tt2379713",
    },
    {
        "de": "James Bond 007 - Keine Zeit zu sterben",
        "en": "No Time to Die",
        "aliases": ["keine zeit zu sterben", "no time to die"],
        "year": 2021,
        "imdb": "tt2382320",
    },
]

NON_GERMAN_PATTERNS = [
    r"\(\s*englisch\s*\)",
    r"\benglisch\b",
    r"\benglish\b",
    r"\bov\b",
    r"\bomu\b",
    r"\boriginalversion\b",
    r"\boriginal\s+version\b",
    r"\bfranzösisch\b",
    r"\bitalienisch\b",
    r"\bspanisch\b",
]

EXCLUDE_PATTERNS = [
    r"\bhörfassung\b",
    r"\baudiodeskription\b",
    r"\bgebärdensprache\b",
    r"\btranskript\b",
    r"\bmaking[\s-]?of\b",
    r"\btrailer\b",
    r"\bdoku\b",
    r"\bdokumentation\b",
]


def has_non_german_marker(entry: dict) -> bool:
    text = f"{entry.get('title', '')} {entry.get('topic', '')} {entry.get('description', '')}".lower()
    return any(re.search(pat, text) for pat in NON_GERMAN_PATTERNS)


def is_german_entry(entry: dict) -> bool:
    if has_non_german_marker(entry):
        return False

    channel = (entry.get("channel") or "").lower()
    german_channels = [
        "srf", "orf", "ard", "zdf", "ndr", "wdr", "swr", "br",
        "mdr", "rbb", "hr", "3sat", "arte", "phoenix", "one", "kika", "funk"
    ]
    if any(tag in channel for tag in german_channels):
        return True

    sample = f"{entry.get('title', '')} {entry.get('description', '')}".lower()
    german_markers = [" der ", " die ", " das ", " und ", " mit ", " von ", " im "]
    return any(m in f" {sample} " for m in german_markers)


def normalize_text(text: str) -> str:
    t = text.lower()
    t = re.sub(r"\(?(?:wh\.?|wiederholung)\s*v(?:om|\.)?\s*\d{1,2}\.\d{1,2}\.\d{2,4}\)?", " ", t)
    t = re.sub(r"\((?:englisch|english|ov|omu|hörfassung|audiodeskription|ad|ut|dgs|hd|19\d\d|20\d\d)\)", " ", t)
    t = re.sub(r"\bjames\s+bond\s*(?:007)?\s*[-:–—]?\s*", " ", t)
    t = re.sub(r"[^a-z0-9äöüß\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*]+', "", name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def match_imdb_bond_movie(entry: dict) -> dict | None:
    raw_title = entry.get("title") or ""
    raw_topic = entry.get("topic") or ""
    norm_title = normalize_text(raw_title)
    norm_topic = normalize_text(raw_topic)

    if not norm_title and not norm_topic:
        return None

    best_movie = None
    best_score = 0.0

    for movie in BOND_MOVIES:
        candidates = [
            normalize_text(movie["de"]),
            normalize_text(movie["en"]),
            *[normalize_text(a) for a in movie["aliases"]],
        ]
        for cand in candidates:
            if not cand:
                continue
            if cand == norm_title or cand == norm_topic:
                return movie
            if len(cand) >= 6 and (cand in norm_title or norm_title in cand):
                score = 0.96
            else:
                score = max(
                    SequenceMatcher(None, norm_title, cand).ratio(),
                    SequenceMatcher(None, norm_topic, cand).ratio() * 0.9,
                )

            if score > best_score:
                best_score = score
                best_movie = movie

    if best_score >= 0.84:
        return best_movie
    return None


def build_plex_paths(base_dir: str, movie: dict, video_url: str, create_subfolder: bool) -> tuple[str, str]:
    ext = os.path.splitext(urlparse(video_url).path)[1].lower()
    if ext not in {".mp4", ".m4v", ".mkv", ".webm", ".mov"}:
        ext = ".mp4"

    plex_base = sanitize_filename(f"{movie['de']} ({movie['year']}) {{imdb-{movie['imdb']}}}")
    filename = f"{plex_base}{ext}"

    if create_subfolder:
        folder = os.path.join(base_dir, plex_base)
        return os.path.join(folder, filename), f"{plex_base}/{filename}"
    return os.path.join(base_dir, filename), filename


def should_exclude(entry: dict, filter_extras: bool, min_duration_sec: int) -> bool:
    duration = int(entry.get("duration") or 0)
    if min_duration_sec > 0 and duration > 0 and duration < min_duration_sec:
        return True

    if filter_extras:
        haystack = f"{entry.get('title', '')} {entry.get('topic', '')} {entry.get('description', '')}".lower()
        if any(re.search(pat, haystack) for pat in EXCLUDE_PATTERNS):
            return True

    return False


def pick_video_url(entry: dict, require_hd: bool) -> tuple[str | None, str]:
    hd_url = (entry.get("url_video_hd") or "").strip()
    std_url = (entry.get("url_video") or "").strip()
    if hd_url:
        return hd_url, "HD"
    if not require_hd and std_url:
        return std_url, "SD/Standard"
    return None, ""


class EventSink:
    """Abstrakte Schnittstelle für Status-, Fortschritts- und Log-Meldungen (GUI oder CLI)."""

    def status(self, text: str):
        raise NotImplementedError

    def current_file(self, text: str):
        raise NotImplementedError

    def overall_max(self, count: int):
        raise NotImplementedError

    def overall_val(self, val: int):
        raise NotImplementedError

    def file_progress(self, pct: float):
        raise NotImplementedError

    def log(self, message: str):
        raise NotImplementedError

    def done(self):
        raise NotImplementedError


class QueueSink(EventSink):
    def __init__(self, msg_queue: queue.Queue):
        self.q = msg_queue

    def status(self, text: str):
        self.q.put(("status", text))

    def current_file(self, text: str):
        self.q.put(("current_file", text))

    def overall_max(self, count: int):
        self.q.put(("overall_max", count))

    def overall_val(self, val: int):
        self.q.put(("overall_val", val))

    def file_progress(self, pct: float):
        self.q.put(("file_progress", pct))

    def log(self, message: str):
        self.q.put(("log", message))

    def done(self):
        self.q.put(("done", None))


class ConsoleSink(EventSink):
    """Gibt Fortschritt und Logs direkt auf der Konsole aus (--nogui)."""

    def __init__(self):
        self._last_pct = -1

    def status(self, text: str):
        print(f"[STATUS] {text}", flush=True)

    def current_file(self, text: str):
        self._last_pct = -1
        print(f"[DATEI]  {text}", flush=True)

    def overall_max(self, count: int):
        print(f"[GESAMT] {count} Film(e) in Warteschlange.", flush=True)

    def overall_val(self, val: int):
        print(f"[GESAMT] Abgeschlossen: {val}", flush=True)

    def file_progress(self, pct: float):
        step = int(pct // 10) * 10
        if step > self._last_pct and step <= 100:
            self._last_pct = step
            print(f"\r  Download-Fortschritt: {step:3d}%", end="" if step < 100 else "\n", flush=True)

    def log(self, message: str):
        print(message, flush=True)

    def done(self):
        print("[FERTIG] Alle Aufgaben beendet.", flush=True)


def fetch_mediathek_results(include_future: bool, stop_event: threading.Event) -> list[dict]:
    """Sucht nach 'james bond' und '007' über alle Seiten hinweg auf MediathekViewWeb."""
    combined: list[dict] = []
    seen_ids: set[str] = set()

    for query_term in ("james bond", "007"):
        offset = 0
        page_size = 100
        while not stop_event.is_set():
            payload = {
                "queries": [{"fields": ["title", "topic"], "query": query_term}],
                "sortBy": "topic",
                "sortOrder": "asc",
                "future": include_future,
                "offset": offset,
                "size": page_size,
            }
            resp = requests.post(
                API_URL,
                data=json.dumps(payload),
                headers={"User-Agent": USER_AGENT, "Content-Type": "text/plain;charset=UTF-8"},
                timeout=20,
            )
            resp.raise_for_status()
            results = resp.json().get("result", {}).get("results", [])
            if not results:
                break

            for r in results:
                uid = str(r.get("id") or r.get("url_video_hd") or r.get("url_video") or "")
                if uid and uid not in seen_ids:
                    seen_ids.add(uid)
                    combined.append(r)

            if len(results) < page_size:
                break
            offset += page_size

    return combined


def download_video_file(url: str, dest_path: str, sink: EventSink, stop_event: threading.Event):
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    temp_path = dest_path + ".part"
    with requests.get(url, headers={"User-Agent": USER_AGENT}, stream=True, timeout=30) as r:
        r.raise_for_status()
        total = int(r.headers.get("Content-Length") or 0)
        downloaded = 0
        sink.file_progress(0.0)

        with open(temp_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 256):
                if stop_event.is_set():
                    f.close()
                    if os.path.exists(temp_path):
                        os.remove(temp_path)
                    raise InterruptedError("Download abgebrochen.")
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total > 0:
                        sink.file_progress((downloaded / total) * 100.0)

    os.replace(temp_path, dest_path)
    sink.file_progress(100.0)


def run_download_pipeline(
    target_dir: str,
    only_hd: bool,
    include_future: bool,
    filter_extras: bool,
    create_subfolder: bool,
    min_duration_sec: int,
    sink: EventSink,
    stop_event: threading.Event,
):
    try:
        os.makedirs(target_dir, exist_ok=True)
        sink.status("Suche alle deutschen James-Bond-Kinofilme…")
        sink.log(f"Zielordner: {os.path.abspath(target_dir)}")
        sink.log(f"Lade Treffer von MediathekViewWeb (future={include_future}, nur_hd={only_hd})…")

        raw_items = fetch_mediathek_results(include_future=include_future, stop_event=stop_event)
        if stop_event.is_set():
            sink.log("Vorgang abgebrochen.")
            return

        sink.log(f"{len(raw_items)} Roh-Einträge geladen. Filtere auf Deutsch & IMDb-Kinofilme…")

        matched_by_imdb: dict[str, tuple[dict, dict, str, str]] = {}
        skipped_non_german = 0

        for item in raw_items:
            if not is_german_entry(item):
                if has_non_german_marker(item):
                    skipped_non_german += 1
                continue

            url, quality = pick_video_url(item, require_hd=only_hd)
            if not url:
                continue

            if should_exclude(item, filter_extras=filter_extras, min_duration_sec=min_duration_sec):
                continue

            movie = match_imdb_bond_movie(item)
            if not movie:
                continue

            imdb_id = movie["imdb"]
            current_dur = int(item.get("duration") or 0)

            if imdb_id not in matched_by_imdb:
                matched_by_imdb[imdb_id] = (movie, item, url, quality)
            else:
                _, prev_item, _, prev_qual = matched_by_imdb[imdb_id]
                prev_dur = int(prev_item.get("duration") or 0)
                if (quality == "HD" and prev_qual != "HD") or (quality == prev_qual and current_dur > prev_dur):
                    matched_by_imdb[imdb_id] = (movie, item, url, quality)

        if skipped_non_german > 0:
            sink.log(f"Hinweis: {skipped_non_german} nicht-deutsche Fassung(en) (z. B. Englisch/OV) ausgeschlossen.")

        to_download = sorted(matched_by_imdb.values(), key=lambda x: x[0]["year"])
        total_count = len(to_download)
        missing_movies = [m for m in BOND_MOVIES if m["imdb"] not in matched_by_imdb]

        sink.log(f"{total_count} von {len(BOND_MOVIES)} James-Bond-Kinofilmen aktuell auf Deutsch verfügbar.")
        for movie, item, _, quality in to_download:
            sink.log(
                f"  ✔ {movie['de']} ({movie['year']}) [IMDb: {movie['imdb']}] "
                f"<- '{item.get('title')}' ({item.get('channel')}, {quality})"
            )

        if missing_movies:
            missing_names = ", ".join(f"{m['de']} ({m['year']})" for m in missing_movies)
            sink.log(f"  ℹ Noch nicht abrufbar ({len(missing_movies)}): {missing_names}")

        if total_count == 0:
            sink.status("Aktuell keine deutschen James-Bond-Kinofilme gefunden.")
            return

        sink.overall_max(total_count)

        for idx, (movie, item, url, quality) in enumerate(to_download, start=1):
            if stop_event.is_set():
                sink.log("Download durch Benutzer abgebrochen.")
                break

            dest_path, rel_display = build_plex_paths(target_dir, movie, url, create_subfolder)

            sink.status(f"Lade deutschen Kinofilm {idx} von {total_count} [{quality}]…")
            sink.current_file(f"{rel_display} | Sender: {item.get('channel', 'Unbekannt')}")

            if os.path.exists(dest_path) and os.path.getsize(dest_path) > 0:
                sink.log(f"Übersprungen (existiert bereits): {rel_display}")
                sink.overall_val(idx)
                continue

            try:
                sink.log(f"[{idx}/{total_count}] Lade herunter: {rel_display}")
                download_video_file(url, dest_path, sink=sink, stop_event=stop_event)
                sink.log(f"Gespeichert: {dest_path}")
            except InterruptedError:
                sink.log(f"Abgebrochen bei: {rel_display}")
                break
            except Exception as exc:
                sink.log(f"Fehler bei '{rel_display}': {exc}")

            sink.overall_val(idx)

        if not stop_event.is_set():
            sink.status(f"Fertig ({total_count} deutsche(r) Kinofilm(e) verarbeitet).")
            sink.log("Alle verfügbaren deutschen Kinofilme wurden verarbeitet.")
        else:
            sink.status("Abgebrochen.")

    except Exception as exc:
        sink.status("Fehler aufgetreten.")
        sink.log(f"Kritischer Fehler: {exc}")
    finally:
        sink.done()


class BondIMDbPlexGUI:
    def __init__(self, root: tk.Tk, default_dir: str):
        self.root = root
        self.root.title("James Bond Kinofilme Downloader (Nur Deutsch · IMDb + Plex HD)")
        self.root.geometry("920x640")
        self.root.minsize(760, 500)

        self.msg_queue: queue.Queue = queue.Queue()
        self.stop_event = threading.Event()
        self.worker_thread: threading.Thread | None = None

        self.folder_var = tk.StringVar(value=default_dir)
        self.only_hd_var = tk.BooleanVar(value=True)
        self.include_future_var = tk.BooleanVar(value=True)
        self.filter_extras_var = tk.BooleanVar(value=True)
        self.subfolder_var = tk.BooleanVar(value=True)
        self.min_minutes_var = tk.IntVar(value=85)
        self.status_var = tk.StringVar(value="Bereit.")
        self.current_file_var = tk.StringVar(value="-")

        self._build_ui()
        self.root.after(100, self._poll_queue)

    def _build_ui(self):
        pad = {"padx": 10, "pady": 6}

        folder_frame = ttk.LabelFrame(self.root, text="Zielordner (Plex Filme-Mediathek)")
        folder_frame.pack(fill="x", **pad)

        ttk.Entry(folder_frame, textvariable=self.folder_var).pack(side="left", fill="x", expand=True, padx=(8, 6), pady=8)
        ttk.Button(folder_frame, text="Ordner wählen…", command=self._choose_folder).pack(side="right", padx=(0, 8), pady=8)

        opts_frame = ttk.LabelFrame(self.root, text="Filter- & Plex-Optionen (Standard: Nur Deutsch & HD)")
        opts_frame.pack(fill="x", **pad)

        row1 = ttk.Frame(opts_frame)
        row1.pack(fill="x", padx=8, pady=(8, 4))
        ttk.Checkbutton(row1, text="Nur HD (`url_video_hd`)", variable=self.only_hd_var).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(row1, text="Zukünftige Sendungen einbeziehen", variable=self.include_future_var).pack(side="left", padx=(0, 14))
        ttk.Checkbutton(row1, text="Plex-Unterordner je Film", variable=self.subfolder_var).pack(side="left")

        row2 = ttk.Frame(opts_frame)
        row2.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Checkbutton(
            row2,
            text="Ohne Hörfassung / Gebärdensprache / Transkript / Doku",
            variable=self.filter_extras_var,
        ).pack(side="left", padx=(0, 18))

        ttk.Label(row2, text="Mindestlaufzeit (Min.):").pack(side="left")
        ttk.Spinbox(row2, from_=60, to=200, increment=5, textvariable=self.min_minutes_var, width=5).pack(side="left", padx=(6, 12))

        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(fill="x", **pad)

        self.start_btn = ttk.Button(btn_frame, text="Alle 25 deutschen Kinofilme suchen & laden", command=self._start_download)
        self.start_btn.pack(side="left")

        self.stop_btn = ttk.Button(btn_frame, text="Abbrechen", command=self._stop_download, state="disabled")
        self.stop_btn.pack(side="left", padx=(8, 0))

        status_frame = ttk.LabelFrame(self.root, text="Statusanzeige")
        status_frame.pack(fill="x", **pad)

        ttk.Label(status_frame, textvariable=self.status_var, font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=8, pady=(6, 2))
        ttk.Label(status_frame, textvariable=self.current_file_var).pack(anchor="w", padx=8, pady=(0, 4))

        ttk.Label(status_frame, text="Gesamtfortschritt:").pack(anchor="w", padx=8)
        self.overall_bar = ttk.Progressbar(status_frame, orient="horizontal", mode="determinate")
        self.overall_bar.pack(fill="x", padx=8, pady=(2, 6))

        ttk.Label(status_frame, text="Aktueller Download:").pack(anchor="w", padx=8)
        self.file_bar = ttk.Progressbar(status_frame, orient="horizontal", mode="determinate")
        self.file_bar.pack(fill="x", padx=8, pady=(2, 8))

        log_frame = ttk.LabelFrame(self.root, text="Protokoll (Deutsch-Filter, IMDb-Abgleich & Downloads)")
        log_frame.pack(fill="both", expand=True, **pad)

        self.log_text = tk.Text(log_frame, height=12, wrap="word", state="disabled")
        scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        scrollbar.pack(side="right", fill="y", padx=(0, 8), pady=8)

    def _choose_folder(self):
        selected = filedialog.askdirectory(initialdir=self.folder_var.get() or os.getcwd())
        if selected:
            self.folder_var.set(selected)

    def _start_download(self):
        target_dir = self.folder_var.get().strip()
        if not target_dir:
            messagebox.showwarning("Fehlender Ordner", "Bitte einen Zielordner auswählen.")
            return

        os.makedirs(target_dir, exist_ok=True)
        self.stop_event.clear()
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.overall_bar["value"] = 0
        self.file_bar["value"] = 0

        sink = QueueSink(self.msg_queue)
        self.worker_thread = threading.Thread(
            target=run_download_pipeline,
            kwargs={
                "target_dir": target_dir,
                "only_hd": self.only_hd_var.get(),
                "include_future": self.include_future_var.get(),
                "filter_extras": self.filter_extras_var.get(),
                "create_subfolder": self.subfolder_var.get(),
                "min_duration_sec": max(0, int(self.min_minutes_var.get())) * 60,
                "sink": sink,
                "stop_event": self.stop_event,
            },
            daemon=True,
        )
        self.worker_thread.start()

    def _stop_download(self):
        self.stop_event.set()
        self.msg_queue.put(("status", "Abbruch angefordert…"))

    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.msg_queue.get_nowait()
                if kind == "status":
                    self.status_var.set(payload)
                elif kind == "current_file":
                    self.current_file_var.set(payload)
                elif kind == "overall_max":
                    self.overall_bar["maximum"] = payload
                    self.overall_bar["value"] = 0
                elif kind == "overall_val":
                    self.overall_bar["value"] = payload
                elif kind == "file_progress":
                    self.file_bar["value"] = payload
                elif kind == "log":
                    self.log_text.configure(state="normal")
                    self.log_text.insert("end", payload + "\n")
                    self.log_text.see("end")
                    self.log_text.configure(state="disabled")
                elif kind == "done":
                    self.start_btn.config(state="normal")
                    self.stop_btn.config(state="disabled")
        except queue.Empty:
            pass

        self.root.after(100, self._poll_queue)


def parse_args():
    parser = argparse.ArgumentParser(description="James Bond Kinofilme Mediathek Downloader (Plex)")
    parser.add_argument("--nogui", action="store_true", help="Startet ohne GUI und lädt direkt im Ausführungsordner herunter.")
    parser.add_argument("--dir", default=None, help="Optionaler Zielordner (Standard im --nogui-Modus: aktueller Ausführungsordner).")
    parser.add_argument("--no-future", action="store_true", help="Zukünftige Sendungen nicht einbeziehen.")
    parser.add_argument("--no-subfolder", action="store_true", help="Keine Unterordner pro Film anlegen.")
    parser.add_argument("--allow-non-hd", action="store_true", help="Fallback auf Standard/SD erlauben, falls kein HD vorhanden ist.")
    parser.add_argument("--min-minutes", type=int, default=85, help="Mindestlaufzeit in Minuten (Standard: 85).")
    return parser.parse_args()


def main():
    args = parse_args()
    # Ausführungsordner = aktuelles Arbeitsverzeichnis, in dem das Skript aufgerufen wird
    exec_dir = args.dir or os.getcwd()

    if args.nogui:
        stop_event = threading.Event()
        sink = ConsoleSink()
        try:
            run_download_pipeline(
                target_dir=exec_dir,
                only_hd=not args.allow_non_hd,
                include_future=not args.no_future,
                filter_extras=True,
                create_subfolder=not args.no_subfolder,
                min_duration_sec=max(0, args.min_minutes) * 60,
                sink=sink,
                stop_event=stop_event,
            )
        except KeyboardInterrupt:
            stop_event.set()
            print("\nAbbruch durch Benutzer (Strg+C).", flush=True)
            sys.exit(1)
    else:
        root = tk.Tk()
        app = BondIMDbPlexGUI(root, default_dir=exec_dir)
        root.mainloop()


if __name__ == "__main__":
    main()
