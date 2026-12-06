import time
import pytest
from aethernumerics.gallery import template

def test_local_api(tmp_path):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from aethernumerics.studio.app import create_app
    app=create_app(tmp_path,token="test-token")
    headers={"X-Numerics-Token":"test-token"}
    with TestClient(app,base_url="http://127.0.0.1:8777") as client:
        assert client.get("/").status_code==200
        assert client.get("/api/v1/gallery").status_code==403
        assert client.get("/api/v1/gallery",headers=headers|{"Origin":"https://evil.example"}).status_code==403
        assert client.get("/api/v1/gallery",headers=headers|{"Host":"evil.example"}).status_code==403
        p=template("Q01");raw=p.model_dump(mode="json",by_alias=True)
        assert client.post("/api/v1/projects",json=raw,headers=headers).status_code==201
        assert client.put("/api/v1/projects/Q01",json=raw,headers=headers).status_code==200
        assert client.put("/api/v1/projects/Q01",json=raw,headers=headers).status_code==409
        job=client.post("/api/v1/jobs",json=raw,headers=headers)
        assert job.status_code==202,job.text
        ident=job.json()["id"]
        for _ in range(150):
            rec=client.get("/api/v1/jobs/"+ident,headers=headers).json()
            if rec["state"]!="running":break
            time.sleep(.1)
        assert rec["state"]=="completed",rec
        r=client.get("/api/v1/results/"+ident+"/artifact/result.json",headers=headers)
        assert r.json()["problem_digest"]==p.digest()
        from aethernumerics import solve,Result
        assert Result.model_validate(r.json()).scientific_digest()==solve(p).scientific_digest()
        assert client.get("/api/v1/results/"+ident+"/artifact/table.csv",headers=headers).status_code==200
        assert client.get("/api/v1/results/"+ident+"/artifact/invalid",headers=headers).status_code==400
        assert client.post("/api/v1/validate",content=b"x"*(2*1024*1024+1),headers=headers).status_code==413

def test_killed_worker_cannot_publish(tmp_path):
    from aethernumerics.studio.jobs import Jobs
    manager=Jobs(tmp_path)
    try:
        job=manager.start(template("Q01"))
        ident=job["id"]
        with manager.lock:
            proc=manager.processes[ident]
            proc.kill()
        for _ in range(150):
            rec=manager.get(ident)
            if rec["state"]!="running":break
            time.sleep(.1)
        assert rec["state"]=="failed",rec
        assert not (manager.results/ident).exists()
        next_job=manager.start(template("Q01"))
        for _ in range(150):
            rec=manager.get(next_job["id"])
            if rec["state"]!="running":break
            time.sleep(.1)
        assert rec["state"]=="completed",rec
    finally:
        manager.close()
