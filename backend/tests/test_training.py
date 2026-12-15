import subprocess
import sys
import pandas as pd
from pathlib import Path


def test_training_script_saves_model_and_reports_metrics(tmp_path):
    rows=[]
    for index in range(60):
        malicious=index%2
        rows.append({
          "connection_count": 2 if not malicious else 180+index,
          "failed_connections": 0 if not malicious else 12+index,
          "bytes_transferred": 500+index if not malicious else 8000+index*10,
          "destination_port": 443 if not malicious else 22,
          "protocol_code": 0,
          "duration_seconds": 1.0+index/100,
          "label": malicious,
        })
    csv_path=tmp_path/"tiny_train.csv"
    model_path=tmp_path/"sentinelx_test_model.joblib"
    pd.DataFrame(rows).to_csv(csv_path,index=False)
    script=Path(__file__).resolve().parents[1]/"train_model.py"
    result=subprocess.run([sys.executable,str(script),str(csv_path),"--output",str(model_path)],
      cwd=script.parent,capture_output=True,text=True,timeout=120)
    assert result.returncode==0, result.stderr
    assert model_path.exists()
    assert "Confusion matrix" in result.stdout
    assert "False-positive rate" in result.stdout
