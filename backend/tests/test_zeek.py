from app.services.zeek import normalize_zeek_conn


def test_normalize_zeek_conn_record():
    event = normalize_zeek_conn({
        "ts": 1700000000.0,
        "id.orig_h": "192.0.2.10",
        "id.resp_h": "198.51.100.20",
        "id.resp_p": 22,
        "proto": "tcp",
        "duration": 2.5,
        "orig_bytes": 120,
        "resp_bytes": 80,
        "conn_state": "REJ",
    })
    assert event.source_ip == "192.0.2.10"
    assert event.destination_port == 22
    assert event.bytes_transferred == 200
    assert event.failed_connections == 1
    assert event.protocol == "TCP"


def test_zeek_rejects_missing_fields():
    try:
        normalize_zeek_conn({"proto": "tcp"})
    except ValueError as exc:
        assert "Missing Zeek fields" in str(exc)
    else:
        raise AssertionError("Expected invalid record to be rejected")
