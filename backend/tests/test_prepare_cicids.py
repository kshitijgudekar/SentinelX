import pandas as pd
from prepare_cicids import prepare


def test_prepare_maps_standard_cicids_columns(tmp_path):
    source = tmp_path / "input.csv"
    output = tmp_path / "prepared.csv"
    pd.DataFrame({
        " Destination Port ": [443, 22, 80],
        " Flow Duration ": [1_000_000, 2_000_000, 500_000],
        " Total Length of Fwd Packets ": [100, 200, 50],
        " Total Length of Bwd Packets ": [300, 400, 25],
        " Protocol ": [6, 6, 17],
        " Label ": ["BENIGN", "SSH-Patator", "BENIGN"],
    }).to_csv(source, index=False)

    prepare(source, output)
    result = pd.read_csv(output)
    assert list(result.columns) == [
        "connection_count", "failed_connections", "bytes_transferred",
        "destination_port", "protocol_code", "duration_seconds", "label"
    ]
    assert result["bytes_transferred"].tolist() == [400, 600, 75]
    assert result["duration_seconds"].tolist() == [1.0, 2.0, 0.5]
    assert result["protocol_code"].tolist() == [0, 0, 1]
    assert result["label"].tolist() == [0, 1, 0]
    assert result["connection_count"].tolist() == [1, 1, 1]
    assert result["failed_connections"].tolist() == [0, 0, 0]
