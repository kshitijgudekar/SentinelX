# CICIDS2017 dataset preparation

SentinelX includes a preparation adapter for the CICIDS2017 MachineLearningCSV flow export.

## 1. Obtain the data

Download the MachineLearningCSV flow export from the Canadian Institute for Cybersecurity official dataset page. Keep original files outside Git because they can be large.

## 2. Prepare a sample

From PowerShell, with the backend virtual environment active:

    cd backend
    python prepare_cicids.py "C:\data\Monday-WorkingHours.pcap_ISCX.csv" "data\cicids_sample.csv" --limit 50000

The adapter recognizes standard columns for destination port, flow duration, forward and backward total packet lengths, protocol and label. Flow duration is converted from microseconds to seconds. Forward and backward byte totals are combined. Protocol IDs map TCP=0, UDP=1, ICMP=2, OTHER=3.

## 3. Feature caveat

The SentinelX schema includes connection_count and failed_connections. A CICIDS flow row is represented as connection_count=1. failed_connections=0 is a placeholder because the standard flow export does not provide a reliable failed-handshake count. Never describe these as observed values. Zeek connection-log aggregation can provide real counts in a later stage.

Label 0 represents Benign/Normal; other labels map to 1. Inspect class counts and source labels before training.

## 4. Train

    python train_model.py "data\cicids_sample.csv"

The script reports held-out metrics and writes the model locally. Do not commit the artifact. Random stratified splits can overstate generalization because similar flows may appear in both partitions. Prefer day/time-aware evaluation for a stronger experiment.

Record the source filename, download date, row limit, preparation command, row counts, label distribution and split method in your report. Never claim full-dataset evaluation when only a sample was used.
