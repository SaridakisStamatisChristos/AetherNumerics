import time
import pytest
from aethernumerics.gallery import template

def test_publish_job_and_cancel(tmp_path):
    from fastapi.testclient import TestClient
    from aethernumerics.studio.app import create_app
    app=create_app(tmp_path,token="test")
    h={"X-Numerics-Token":"test"}
    with TestClient(app,base_url="http://127.0.0.1:8777") as client:
        def wait(id):
            for _ in range(500):
                r=client.get("/api/v1/jobs/"+id,headers=h).json()
                if r["state"] not in ("running","cancelling"):return r
                time.sleep(.1)
            pytest.fail("worker did not finish")
        p=template("R01").model_dump(mode="json",by_alias=True)
        job=client.post("/api/v1/jobs",json=p,headers=h).json()
        rec=wait(job["id"]);assert rec["state"]=="completed",rec
        id=rec["result_id"]
        plan={"timeline":{"frames":3,"fps":3,"width":640,"height":480}}
        job=client.post("/api/v1/results/"+id+"/publish",json=plan,headers=h)
        assert job.status_code==202,job.text
        rec=wait(job.json()["id"]);assert rec["state"]=="completed",rec
        pub=rec["publication_id"];m=client.get("/api/v1/publications/"+pub,headers=h)
        assert m.status_code==200,m.text
        assert m.json()["plan"]["timeline"]["frames"]==3
        assert client.get("/api/v1/publications/"+pub+"/artifact/contact-sheet.png",headers=h).content.startswith(b"\x89PNG")
        assert client.get("/api/v1/publications/"+pub+"/artifact/invalid",headers=h).status_code==400
        job=client.post("/api/v1/results/"+id+"/publish",json={"timeline":{"frames":450,"fps":30}},headers=h)
        assert job.status_code==202,job.text
        ident=job.json()["id"]
        assert client.post("/api/v1/jobs/"+ident+"/cancel",json={},headers=h).status_code==200
        rec=wait(ident);assert rec["state"]=="cancelled",rec
        assert not (tmp_path/"publications"/ident).exists()
