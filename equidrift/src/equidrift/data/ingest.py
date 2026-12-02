"""Bounded-memory XES ingestion preserving trace order and original attributes."""

from collections import Counter
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


def checksum(path, algorithm="sha256"):
    h = hashlib.new(algorithm)
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def local_tag(element):
    return element.tag.rsplit("}", 1)[-1]


def attributes(element):
    result = {}
    for child in element:
        if "key" not in child.attrib:
            continue
        key, value = child.attrib["key"], child.attrib.get("value")
        if key in result:
            raise ValueError(f"Duplicate XES attribute key: {key}")
        kind = local_tag(child)
        if kind in ("int", "float") and value is not None:
            value = int(value) if kind == "int" else float(value)
        elif kind == "boolean":
            if value not in ("true", "false"):
                raise ValueError(f"Invalid XES boolean: {value}")
            value = value == "true"
        result[key] = value
    return result


def timestamp(value):
    if not value:
        raise ValueError("Event without timestamp")
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("Naive event timestamp; timezone must be explicit")
    return t


def iter_traces(path):
    """Yield one trace at a time; never read the one-line XML as a text line."""
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rb") as stream:
        context = ET.iterparse(stream, events=("start", "end"))
        _, root = next(context)
        for event, element in context:
            if event == "end" and local_tag(element) == "trace":
                trace = attributes(element)
                events = [attributes(c) for c in element if local_tag(c) == "event"]
                yield trace, events
                element.clear()
                root.clear()


EVENT_SCHEMA = pa.schema([
    ("case_id", pa.string()), ("trace_index", pa.int32()),
    ("event_index", pa.int32()), ("activity", pa.string()),
    ("timestamp", pa.timestamp("us", tz="UTC")),
    ("lifecycle", pa.string()), ("event_id", pa.string()),
    ("offer_id", pa.string()), ("event_origin", pa.string()),
    ("attributes_json", pa.string()),
])


def ingest(path, processed_dir):
    processed_dir = Path(processed_dir)
    processed_dir.mkdir(parents=True, exist_ok=True)
    event_path = processed_dir / "events.parquet"
    temporary = event_path.with_suffix(".parquet.partial")
    trace_rows, buffer = [], []
    counts, lifecycle = Counter(), Counter()
    missing_id = 0
    try:
        with pq.ParquetWriter(temporary, EVENT_SCHEMA, compression="zstd") as writer:
            for ti, (trace, events) in enumerate(iter_traces(path)):
                cid = trace.get("concept:name")
                if not cid or not events:
                    raise ValueError("Missing case ID or empty trace")
                trace_rows.append({
                    "case_id": cid, "trace_index": ti,
                    "loan_goal": trace.get("LoanGoal"),
                    "application_type": trace.get("ApplicationType"),
                    "requested_amount": trace.get("RequestedAmount"),
                    "trace_attributes_json": json.dumps(trace, sort_keys=True),
                })
                for ei, attrs in enumerate(events):
                    activity = attrs.get("concept:name")
                    if not activity:
                        raise ValueError("Missing event activity")
                    counts[activity] += 1
                    lifecycle[str(attrs.get("lifecycle:transition"))] += 1
                    missing_id += attrs.get("EventID") is None
                    buffer.append({
                        "case_id": cid, "trace_index": ti, "event_index": ei,
                        "activity": activity, "timestamp": timestamp(attrs.get("time:timestamp")),
                        "lifecycle": attrs.get("lifecycle:transition"),
                        "event_id": attrs.get("EventID"),
                        "offer_id": attrs.get("OfferID") or (
                            attrs.get("EventID") if activity == "O_Create Offer" else None),
                        "event_origin": attrs.get("EventOrigin"),
                        "attributes_json": json.dumps(attrs, sort_keys=True),
                    })
                if len(buffer) >= 25000:
                    writer.write_table(pa.Table.from_pylist(buffer, schema=EVENT_SCHEMA))
                    buffer.clear()
            if buffer:
                writer.write_table(pa.Table.from_pylist(buffer, schema=EVENT_SCHEMA))
        traces = pd.DataFrame(trace_rows)
        if traces.case_id.duplicated().any():
            raise ValueError("Duplicate trace case IDs")
        traces.to_parquet(processed_dir / "traces.parquet", index=False)
        temporary.replace(event_path)
    finally:
        temporary.unlink(missing_ok=True)
    return {
        "cases": len(traces), "events": sum(counts.values()),
        "activities": dict(sorted(counts.items())),
        "lifecycles": dict(sorted(lifecycle.items())), "missing_event_ids": missing_id,
    }
