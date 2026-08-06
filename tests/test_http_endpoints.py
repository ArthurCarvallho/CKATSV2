"""
Test HTTP routes against the running Flask server using requests.Session
"""
import requests

def test_routes():
    base_url = "http://127.0.0.1:5000"
    session = requests.Session()

    # 1. Login
    login_data = {
        "email": "renata@cakalabs.com",
        "senha": "admin123",
        "id_empresa": "1"
    }
    
    resp_login = session.post(f"{base_url}/login", data=login_data)
    print(f"Login POST: {resp_login.status_code}")
    assert resp_login.status_code == 200, f"Login falhou: {resp_login.status_code}"

    # 2. Dashboard
    resp_dash = session.get(f"{base_url}/dashboard")
    print(f"Dashboard GET: {resp_dash.status_code} (Length: {len(resp_dash.text)})")
    assert resp_dash.status_code == 200

    # 3. API Podium
    resp_podium = session.get(f"{base_url}/api/vagas/1/podium")
    print(f"API Podium GET: {resp_podium.status_code}")
    data_podium = resp_podium.json()
    print(f"Total Podium: {len(data_podium.get('podium', []))}")
    assert resp_podium.status_code == 200

    # 4. Vagas Pipeline
    resp_pipeline = session.get(f"{base_url}/vagas/1/pipeline")
    print(f"Pipeline GET: {resp_pipeline.status_code} (Length: {len(resp_pipeline.text)})")
    assert resp_pipeline.status_code == 200

    # 5. Talentos
    resp_talentos = session.get(f"{base_url}/talentos")
    print(f"Talentos GET: {resp_talentos.status_code} (Length: {len(resp_talentos.text)})")
    assert resp_talentos.status_code == 200

    # 6. Mover Status
    resp_mover = session.post(
        f"{base_url}/api/pipeline/mover-status",
        json={"id_aplicacao": 1, "novo_status": "ENTREVISTA"}
    )
    print(f"API Mover Status POST: {resp_mover.status_code}, Resp: {resp_mover.json()}")
    assert resp_mover.status_code == 200

    print("ALL HTTP ENDPOINTS VERIFIED AND WORKING 100%!")

if __name__ == "__main__":
    test_routes()
