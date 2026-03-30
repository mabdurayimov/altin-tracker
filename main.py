import time
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials
import os
import json

SHEET_ID = "1j9_PUnr4rDtoM-vZYcvProoZUrvPmHO1NlEKpv1f060"
URL = "https://altin.in/fiyat/tam-altin"
INTERVAL = 5

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "tr-TR,tr;q=0.9",
}

def get_sheet():
    creds_dict = json.loads(os.environ.get("GOOGLE_CREDENTIALS"))
    scopes = ["https://www.googleapis.com/auth/spreadsheets"]
    creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
    client = gspread.authorize(creds)
    return client.open_by_key(SHEET_ID).sheet1

def fetch_satis():
    try:
        r = requests.get(URL, headers=HEADERS, timeout=10)
        r.encoding = "iso-8859-9"
        soup = BeautifulSoup(r.text, "html.parser")
        items = soup.select("ul li")
        for i, li in enumerate(items):
            if "Tam Alt" in li.get_text(strip=True):
                try:
                    satis = items[i+2].get_text(strip=True).replace(",", ".")
                    return float(satis)
                except:
                    pass
        candidates = []
        for li in items:
            t = li.get_text(strip=True).replace(",", ".")
            try:
                v = float(t)
                if 30000 < v < 200000:
                    candidates.append(v)
            except:
                pass
        if len(candidates) >= 2:
            return candidates[1]
    except Exception as e:
        print(f"Fetch error: {e}")
    return None

def main():
    print("Connecting to Google Sheets...")
    ws = get_sheet()
    ws.clear()

    # Just a label in A1 and the live price in B1
    ws.update("A1", [["Tam Altın Satış (TL)"]])
    ws.format("A1", {
        "textFormat": {"bold": True, "fontSize": 14},
        "horizontalAlignment": "CENTER"
    })
    ws.format("B1", {
        "textFormat": {"bold": True, "fontSize": 24, "foregroundColor": {"red": 0.13, "green": 0.55, "blue": 0.13}},
        "horizontalAlignment": "CENTER"
    })
    ws.column_dimensions = None  # reset
    # Widen columns
    ws.update("A1", [["Tam Altın Satış (TL)"]])

    print("Sheet ready. Updating single cell...")

    while True:
        satis = fetch_satis()
        if satis is not None:
            ws.update("B1", [[satis]])
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Updated → {satis:,.2f} TL")
        else:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Could not fetch, retrying...")
        time.sleep(INTERVAL)

if __name__ == "__main__":
    main()
