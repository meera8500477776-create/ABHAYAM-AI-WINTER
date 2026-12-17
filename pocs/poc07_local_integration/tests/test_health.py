import http.client
import json
import threading

from pocs.poc07_local_integration.server import LocalHTTPServer


class Model:
    def predict(self, _audio):
        raise AssertionError("Health checks must never call inference")


def request(server, path, host=None):
    conn=http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
    headers={"Host":host} if host else {}
    conn.request("GET",path,headers=headers)
    res=conn.getresponse()
    data=res.read()
    conn.close()
    return res.status,dict(res.getheaders()),json.loads(data)


def test_health_is_local_and_non_sensitive():
    srv=LocalHTTPServer(("127.0.0.1",0),Model())
    thread=threading.Thread(target=srv.serve_forever,daemon=True)
    thread.start()
    try:
        status,headers,result=request(srv,"/api/health")
        assert status==200
        assert result=={"status":"ready","mode":"local_model"}
        assert headers["Cache-Control"]=="no-store"
        assert "account" not in str(result)
        bad,_,result=request(srv,"/api/health",host="attacker.example")
        assert bad==403
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=3)
