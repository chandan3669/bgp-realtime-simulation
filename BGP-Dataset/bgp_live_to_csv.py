"""Stream real-time BGP updates from RIPE RIS Live and write them to CSV.

Usage:
    python bgp_live_to_csv.py --output bgp_live_updates.csv --minutes 5

By default, the script listens to the global RIS Live stream and records each
announcement and withdrawal as a separate CSV row.
"""

from __future__ import annotations

import argparse
import csv
import json
import signal
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, cast

try:
    import websocket
except ImportError as exc:  # pragma: no cover - handled at runtime
    raise SystemExit(
        "Missing dependency: websocket-client. Install it with: pip install websocket-client"
    ) from exc


RIS_LIVE_URL = "wss://ris-live.ripe.net/v1/ws/?client=bgp-dataset-copilot"


@dataclass(frozen=True)
class CsvRow:
    received_at: str
    event_timestamp: str
    event_type: str
    host: str
    peer: str
    peer_asn: str
    prefix: str
    next_hop: str
    as_path: str
    community: str
    message_id: str
    raw_message: str

    def as_dict(self) -> dict[str, str]:
        return {
            "received_at": self.received_at,
            "event_timestamp": self.event_timestamp,
            "event_type": self.event_type,
            "host": self.host,
            "peer": self.peer,
            "peer_asn": self.peer_asn,
            "prefix": self.prefix,
            "next_hop": self.next_hop,
            "as_path": self.as_path,
            "community": self.community,
            "message_id": self.message_id,
            "raw_message": self.raw_message,
        }


CSV_FIELDS = [
    "received_at",
    "event_timestamp",
    "event_type",
    "host",
    "peer",
    "peer_asn",
    "prefix",
    "next_hop",
    "as_path",
    "community",
    "message_id",
    "raw_message",
]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("bgp_live_updates.csv"),
        help="CSV file to append rows to.",
    )
    parser.add_argument(
        "--minutes",
        type=float,
        default=0,
        help="Stop after this many minutes. Use 0 to run until interrupted.",
    )
    parser.add_argument(
        "--host",
        default=None,
        help="Optional RIS collector host filter, for example rrc00.ripe.net.",
    )
    parser.add_argument(
        "--peer-asn",
        default=None,
        help="Optional peer ASN filter, for example 3356.",
    )
    return parser


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def format_event_timestamp(ts: Any) -> str:
    if isinstance(ts, (int, float)):
        try:
            return datetime.fromtimestamp(ts, timezone.utc).isoformat()
        except Exception:
            return str(ts)
    return str(ts or "")


def json_compact(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def normalize_paths(paths: Iterable[Any]) -> str:
    parts: list[str] = []
    for item in paths:
        if isinstance(item, (list, tuple)):
            parts.append("{" + ",".join(str(x) for x in item) + "}")
        else:
            parts.append(str(item))
    return " ".join(parts)


def flatten_communities(communities: Iterable[Any]) -> str:
    pairs: list[str] = []
    for item in communities:
        if isinstance(item, (list, tuple)):
            pairs.append(":".join(str(part) for part in item))
        else:
            pairs.append(str(item))
    return " ".join(pairs)


def ensure_dict(value: Any) -> dict[str, Any]:
    return cast(dict[str, Any], value) if isinstance(value, dict) else {}


def ensure_list(value: Any) -> list[Any]:
    return cast(list[Any], value) if isinstance(value, list) else []


def extract_rows(message: dict[str, Any]) -> list[CsvRow]:
    raw_ts = message.get("timestamp")
    event_timestamp = format_event_timestamp(raw_ts)
    event_type = str(message.get("type", ""))
    host = str(message.get("host", ""))
    peer = str(message.get("peer", ""))
    peer_asn = str(message.get("peer_asn", ""))
    message_id = str(message.get("id", ""))
    raw_message = json_compact(message)
    rows: list[CsvRow] = []

    announcements = [ensure_dict(item) for item in ensure_list(message.get("announcements"))]
    for announcement in announcements:
        next_hop = str(announcement.get("next_hop", ""))
        prefixes = [str(item) for item in ensure_list(announcement.get("prefixes"))]
        for prefix in prefixes:
            rows.append(
                CsvRow(
                    received_at=utc_now(),
                    event_timestamp=event_timestamp,
                    event_type=event_type,
                    host=host,
                    peer=peer,
                    peer_asn=peer_asn,
                    prefix=str(prefix),
                    next_hop=next_hop,
                    as_path=normalize_paths(message.get("path") or []),
                    community=flatten_communities(message.get("community") or []),
                    message_id=message_id,
                    raw_message=raw_message,
                )
            )

    withdrawals = ensure_list(message.get("withdrawals"))
    for item in withdrawals:
        prefix = item.get("prefix", "") if isinstance(item, dict) else str(item)
        rows.append(
            CsvRow(
                received_at=utc_now(),
                event_timestamp=event_timestamp,
                event_type=event_type,
                host=host,
                peer=peer,
                peer_asn=peer_asn,
                prefix=str(prefix),
                next_hop="",
                as_path=normalize_paths(message.get("path") or []),
                community=flatten_communities(message.get("community") or []),
                message_id=message_id,
                raw_message=raw_message,
            )
        )

    if not rows:
        rows.append(
            CsvRow(
                received_at=utc_now(),
                event_timestamp=event_timestamp,
                event_type=event_type,
                host=host,
                peer=peer,
                peer_asn=peer_asn,
                prefix="",
                next_hop="",
                as_path=normalize_paths(message.get("path") or []),
                community=flatten_communities(message.get("community") or []),
                message_id=message_id,
                raw_message=raw_message,
            )
        )

    return rows


def ensure_csv_header(output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists() and output_path.stat().st_size > 0:
        return
    with output_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        writer.writeheader()


def append_rows(output_path: Path, rows: list[CsvRow]) -> None:
    if not rows:
        return
    with output_path.open("a", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        for row in rows:
            writer.writerow(row.as_dict())


def build_subscription(host: str | None, peer_asn: str | None) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "socketOptions": {"includeRaw": True, "acknowledge": True},
    }
    if host:
        payload["host"] = host
    if peer_asn:
        payload["peer"] = peer_asn
    return {"type": "ris_subscribe", "data": payload}


def main() -> int:
    args = build_parser().parse_args()
    ensure_csv_header(args.output)

    stop_requested = False

    def handle_signal(signum: int, frame: Any) -> None:
        nonlocal stop_requested
        stop_requested = True

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    deadline = time.monotonic() + (args.minutes * 60 if args.minutes and args.minutes > 0 else 0)
    subscription = build_subscription(args.host, args.peer_asn)

    ws: Any = None
    total_written = 0
    buffer: list[CsvRow] = []
    last_flush_time = time.monotonic()

    while not stop_requested:
        if deadline and time.monotonic() >= deadline:
            break

        try:
            ws = websocket.create_connection(RIS_LIVE_URL, timeout=30)  # type: ignore[reportUnknownMemberType]
            ws.send(json.dumps(subscription))
            print(f"Connected to RIS Live WebSocket ({RIS_LIVE_URL})", file=sys.stderr)

            while not stop_requested:
                if deadline and time.monotonic() >= deadline:
                    stop_requested = True
                    break

                try:
                    raw = ws.recv()
                except websocket.WebSocketTimeoutException:
                    raw = None

                if not raw:
                    # Flush buffer periodically on timeout
                    if buffer and (time.monotonic() - last_flush_time >= 2):
                        append_rows(args.output, buffer)
                        total_written += len(buffer)
                        print(f"Flushed {len(buffer)} row(s) to {args.output} (total: {total_written})", file=sys.stderr)
                        buffer.clear()
                        last_flush_time = time.monotonic()
                    continue

                packet = json.loads(raw)
                packet_type = packet.get("type")

                # RIPE RIS Live sends messages wrapped in {"type": "ris_message", "data": {...}}
                if packet_type != "ris_message":
                    continue

                data = packet.get("data")
                if not isinstance(data, dict):
                    continue

                if data.get("type") != "UPDATE":
                    continue

                rows = extract_rows(data)
                buffer.extend(rows)

                # Batch write to disk every 50 rows or every 2 seconds
                now = time.monotonic()
                if len(buffer) >= 50 or (now - last_flush_time >= 2):
                    append_rows(args.output, buffer)
                    total_written += len(buffer)
                    print(f"Wrote {len(buffer)} row(s) to {args.output} (total: {total_written})", file=sys.stderr)
                    buffer.clear()
                    last_flush_time = now

        except KeyboardInterrupt:
            stop_requested = True
        except Exception as exc:
            print(f"Connection error: {exc}", file=sys.stderr)
            time.sleep(5)
        finally:
            if buffer:
                append_rows(args.output, buffer)
                total_written += len(buffer)
                print(f"Flushed remaining {len(buffer)} row(s) to {args.output} (total: {total_written})", file=sys.stderr)
                buffer.clear()
            if ws is not None:
                try:
                    ws.close()
                except Exception:
                    pass

    print(f"Finished. Total {total_written} row(s) saved to {args.output.resolve()}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
