"""Prepare UNSW-NB15 train/test CSV rows for the SentinelX feature schema.

UNSW-NB15 rows represent flows. The exported schema does not provide a
per-flow failed TCP handshake count, so connection_count=1 and
failed_connections=0 are explicit placeholders, not measured values.
"""
import argparse
from pathlib import Path
import pandas as pd

PROTO={"tcp":0,"udp":1,"icmp":2,"icmpv6":2,"icmp6":2}


def find_column(frame, *names):
    lookup={str(c).strip().lower():c for c in frame.columns}
    for name in names:
        if name.lower() in lookup:return lookup[name.lower()]
    raise ValueError(f"Required UNSW-NB15 column missing; tried {names}")


def prepare(input_path:Path,output_path:Path,limit=None):
    frame=pd.read_csv(input_path,nrows=limit,low_memory=False)
    duration=find_column(frame,"dur","duration")
    source_bytes=find_column(frame,"sbytes","src_bytes")
    dest_bytes=find_column(frame,"dbytes","dst_bytes")
    port=find_column(frame,"dsport","destination_port","dst_port")
    protocol=find_column(frame,"proto","protocol")
    label=find_column(frame,"label")
    numeric=lambda values:pd.to_numeric(values,errors="coerce")
    labels=numeric(frame[label])
    if labels.isna().any() or not labels.isin([0,1]).all():
        raise ValueError("UNSW-NB15 label must contain only binary values 0 and 1")
    prepared=pd.DataFrame({
      "connection_count":1,
      "failed_connections":0,
      "bytes_transferred":numeric(frame[source_bytes]).fillna(0)+numeric(frame[dest_bytes]).fillna(0),
      "destination_port":numeric(frame[port]),
      "protocol_code":frame[protocol].astype(str).str.lower().map(PROTO).fillna(3),
      "duration_seconds":numeric(frame[duration]),
      "label":labels.astype(int),
    })
    prepared=prepared.replace([float("inf"),float("-inf")],pd.NA).dropna()
    prepared=prepared[prepared.destination_port.between(1,65535)]
    prepared=prepared[(prepared.bytes_transferred>=0)&(prepared.duration_seconds>=0)]
    if prepared.label.nunique()!=2:raise ValueError("Input must contain both benign and attack rows.")
    output_path.parent.mkdir(parents=True,exist_ok=True)
    prepared.to_csv(output_path,index=False)
    print(f"Input rows: {len(frame):,}")
    print(f"Prepared rows: {len(prepared):,}")
    print(f"Label counts: {prepared.label.value_counts().sort_index().to_dict()}")
    print(f"Saved: {output_path}")
    print("Caveat: connection_count=1 and failed_connections=0 are placeholders.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_csv",type=Path)
    parser.add_argument("output_csv",type=Path)
    parser.add_argument("--limit",type=int,default=None)
    args=parser.parse_args()
    prepare(args.input_csv,args.output_csv,args.limit)


if __name__=="__main__":main()
