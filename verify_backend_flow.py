import requests
import sys

BASE_URL = "http://localhost:8000/api/v1"

def test_flow():
    print(f"[*] Testing Backend Flow on {BASE_URL}")
    
    # 1. Login
    login_data = {
        "email": "demo@test.com",
        "password": "test1234"
    }
    
    try:
        print("[*] Logging in...")
        resp = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        if resp.status_code != 200:
            print(f"[!] Login Failed: {resp.status_code} - {resp.text}")
            return
        
        token = resp.json()["access_token"]
        print("[OK] Login successful. Token obtained.")
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # 2. Get Business Profile
        print("[*] Fetching Business Profile...")
        resp = requests.get(f"{BASE_URL}/business/profile", headers=headers)
        
        if resp.status_code != 200:
            print(f"[!] Profile Failed: {resp.status_code} - {resp.text}")
        else:
            data = resp.json()
            print(f"[OK] Profile Data: {data}")
            if data.get("needs_setup") is True:
                print("[OK] needs_setup is TRUE (Correct for Demo User)")
            else:
                print("[!] needs_setup is FALSE (Incorrect for Demo User)")
                
        # 3. Check Dashboard KPI (Just to see if other APIs work)
        print("[*] Fetching Dashboard KPI...")
        resp = requests.get(f"{BASE_URL}/dashboard/kpi", headers=headers)
        if resp.status_code != 200:
             print(f"[!] Dashboard KPI Failed: {resp.status_code} - {resp.text}")
        else:
             print(f"[OK] Dashboard KPI Data: {resp.json()}")

    except Exception as e:
        print(f"[!] Exception: {e}")

if __name__ == "__main__":
    test_flow()
