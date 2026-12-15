# UNSW-NB15 dataset preparation

SentinelX includes an adapter for the commonly distributed UNSW-NB15 training/test CSV schema.

From the backend folder:

    python prepare_unsw.py "C:\data\UNSW_NB15_training-set.csv" "data\unsw_train_prepared.csv"

The adapter maps duration (dur), source/destination bytes (sbytes + dbytes), destination port (dsport), protocol (proto) and binary label (label) into the SentinelX training schema. Protocol categories map TCP=0, UDP=1, ICMP=2, OTHER=3.

The adapter treats each row as one flow. connection_count=1 and failed_connections=0 are placeholders because the selected exported fields do not provide a reliable per-flow connection-attempt count or failed-handshake count. These values are not observed measurements.

The output can be uploaded through the Datasets workspace or used directly with train_model.py. Preserve the official training and testing partitions where possible; do not randomly mix them before final evaluation. Record source file, version, label distribution and preprocessing steps.
