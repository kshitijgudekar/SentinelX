"""Prepare a CICIDS2017 flow CSV for SentinelX.

CICIDS exports do not provide reliable failed-handshake counts. Therefore
connection_count=1 and failed_connections=0 are explicit placeholders, not
measured values. The model uses bytes, duration, port and protocol as well.
"""
import argparse
from pathlib import Path
import re
import pandas as pd

PROTOCOLS = {6: 0, 17: 1, 1: 2, 58: 2}


def normalize_column(name):
    return re.sub(r"[^a-z0-9]", "", str(name).strip().lower())


def find_column(columns, *candidates):
    normalized = {normalize_column(c): c for c in columns}
    for candidate in candidates:
        if normalize_column(candidate) in normalized:
            return normalized[normalize_column(candidate)]
    raise ValueError(f"Required CICIDS column not found. Tried: {candidates}")


def prepare(input_path: Path, output_path: Path, limit=None):
    frame = pd.read_csv(input_path, nrows=limit, low_memory=False)
    frame.columns = [str(c).strip() for c in frame.columns]
    port = find_column(frame.columns, "Destination Port")
    duration = find_column(frame.columns, "Flow Duration")
    fwd = find_column(frame.columns, "Total Length of Fwd Packets")
    bwd = find_column(frame.columns, "Total Length of Bwd Packets")
    protocol = find_column(frame.columns, "Protocol")
    label_col = find_column(frame.columns, "Label")

    numeric = lambda series: pd.to_numeric(series, errors="coerce")
    byte_count = numeric(frame[fwd]).fillna(0) + numeric(frame[bwd]).fillna(0)
    seconds = numeric(frame[duration]).clip(lower=0) / 1_000_000
    protocol_code = numeric(frame[protocol]).map(PROTOCOLS).fillna(3)
    labels = frame[label_col].astype(str).str.strip().str.lower()
    y = (~labels.isin({"benign", "normal", "0"})).astype(int)

    prepared = pd.DataFrame({
        "connection_count": 1,
        "failed_connections": 0,
        "bytes_transferred": byte_count,
        "destination_port": numeric(frame[port]),
        "protocol_code": protocol_code,
        "duration_seconds": seconds,
        "label": y,
    })
    prepared = prepared.replace([float("inf"), float("-inf")], pd.NA).dropna()
    prepared = prepared[prepared.destination_port.between(1, 65535)]
    prepared = prepared[prepared.bytes_transferred >= 0]
    prepared = prepared[prepared.duration_seconds >= 0]
    if prepared.label.nunique() != 2:
        raise ValueError("Input must contain both benign and attack-labelled rows.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    prepared.to_csv(output_path, index=False)
    print(f"Input rows: {len(frame):,}")
    print(f"Prepared rows: {len(prepared):,}")
    print(f"Label counts: {prepared.label.value_counts().sort_index().to_dict()}")
    print(f"Saved: {output_path}")
    print("Caveat: connection_count=1 and failed_connections=0 are placeholders.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("output_csv", type=Path)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    prepare(args.input_csv, args.output_csv, args.limit)


if __name__ == "__main__":
    main()
