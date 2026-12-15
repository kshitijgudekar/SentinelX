import pandas as pd
from prepare_unsw import prepare


def test_prepare_unsw_nb15_rows(tmp_path):
    source=tmp_path/"unsw.csv"
    output=tmp_path/"prepared.csv"
    pd.DataFrame({
      "dur":[1.2,2.5],"proto":["tcp","udp"],"dsport":[443,53],
      "sbytes":[100,200],"dbytes":[300,400],"label":[0,1]
    }).to_csv(source,index=False)
    prepare(source,output)
    result=pd.read_csv(output)
    assert result["bytes_transferred"].tolist()==[400,600]
    assert result["protocol_code"].tolist()==[0,1]
    assert result["label"].tolist()==[0,1]
    assert result["connection_count"].tolist()==[1,1]
    assert result["failed_connections"].tolist()==[0,0]
