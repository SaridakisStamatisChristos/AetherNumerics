import time
import pytest
from aethernumerics.gallery import template

def test_study_api(tmp_path):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from aethernumerics.studio.app import create_app
    with TestClient(create_app(tmp_path,token="test"),base_url="http://127.0.0.1:8777") as client:
        h={"X-Numerics-Token":"test"}
        plan={"base":template("Q01").model_dump(mode="json",by_alias=True),"parameter":"panels","levels":[8,16,32],"reference":1/3}
        r=client.post("/api/v1/experiments",headers=h,json=plan)
        assert r.status_code==202,r.text
        ident=r.json()["id"]
        for _ in range(150):
            rec=client.get("/api/v1/jobs/"+ident,headers=h).json()
            if rec["state"]!="running":break
            time.sleep(.1)
        assert rec["state"]=="completed",rec
        s=client.get("/api/v1/studies/"+ident,headers=h)
        assert s.status_code==200,s.text
        assert s.json()["slope"]==pytest.approx(2,abs=1e-9)
