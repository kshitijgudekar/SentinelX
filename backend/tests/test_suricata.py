from app.services.suricata import normalize_suricata_event


def test_normalize_suricata_eve_record():
    event=normalize_suricata_event({
      "src_ip":"192.0.2.12","dest_ip":"198.51.100.25","dest_port":443,"proto":"TCP",
      "event_type":"alert","alert":{"signature":"ET TEST signature"},
      "flow":{"pkts_toserver":3,"pkts_toclient":2,"bytes_toserver":100,"bytes_toclient":200,"age":4}
    })
    assert event.protocol=="TCP"
    assert event.connection_count==1
    assert event.bytes_transferred==300
    assert "ET TEST signature" in event.description
    assert event.failed_connections==0


def test_suricata_rejects_invalid_destination_port():
    try:
        normalize_suricata_event({"src_ip":"192.0.2.1","dest_ip":"198.51.100.1","dest_port":70000,"proto":"tcp"})
    except ValueError as exc:
        assert "destination port" in str(exc)
    else:
        raise AssertionError("Expected invalid port rejection")


def test_only_signature_alert_gets_contextual_risk_bonus(monkeypatch):
    from app.services import detector
    monkeypatch.setattr(detector, "_load_model", lambda: None)
    flow = normalize_suricata_event({"src_ip":"192.0.2.1","dest_ip":"198.51.100.1","dest_port":443,"proto":"tcp","event_type":"flow"})
    alert = normalize_suricata_event({"src_ip":"192.0.2.1","dest_ip":"198.51.100.1","dest_port":443,"proto":"tcp","event_type":"alert","alert":{"signature":"ET TEST signature"}})
    assert detector.analyze_event(flow).risk_score < 30
    assert detector.analyze_event(alert).risk_score >= 30
