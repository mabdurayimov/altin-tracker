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
    creds_json = os.environ.get("GOOGLE_CREDENTIALS")
    creds_dict = json.loads(creds_json)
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
            text = li.get_text(strip=True)
            if "Tam Alt" in text:
                try:
                    alis  = items[i+1].get_text(strip=True).replace(",", ".")
                    satis = items[i+2].get_text(strip=True).replace(",", ".")
                    return float(alis), float(satis)
                except:
                    pass
        # fallback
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
            return candidates[0], candidates[1]
    except Exception as e:
        print(f"Fetch error: {e}")
    return None, None

def init_sheet(ws):
    ws.clear()
    ws.update("A1:F1", [["#", "Tarih", "Saat", "Alış (TL)", "Satış (TL)", "Durum"]])
    # Header formatting
    ws.format("A1:F1", {
        "backgroundColor": {"red": 0.788, "green": 0.655, "blue": 0.298},
        "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}, "fontSize": 11},
        "horizontalAlignment": "CENTER"
    })
    ws.freeze(rows=1)

def main():
    print("Connecting to Google Sheets...")
    ws = get_sheet()
    init_sheet(ws)
    print("Sheet ready. Tracking Tam Altın Satış...")

    row = 2
    prev_satis = None

    while True:
        alis, satis = fetch_satis()
        if satis is not None:
            now = datetime.now()
            if prev_satis is None:
                durum = "▶ Başlangıç"
            elif satis > prev_satis:
                durum = f"▲ +{satis - prev_satis:.2f}"
            elif satis < prev_satis:
                durum = f"▼ -{prev_satis - satis:.2f}"
            else:
                durum = "= Değişmedi"

            ws.append_row([
                row - 1,
                now.strftime("%d.%m.%Y"),
                now.strftime("%H:%M:%S"),
                alis,
                satis,
                durum
            ])

            # Color row green/red based on change
            if prev_satis is not None and satis != prev_satis:
                color = {"red": 0.839, "green": 0.961, "blue": 0.839} if satis > prev_satis else {"red": 0.98, "green": 0.843, "blue": 0.843}
                ws.format(f"A{row}:F{row}", {"backgroundColor": color})

            print(f"[{now.strftime('%H:%M:%S')}] Alış: {alis:,.2f} TL | Satış: {satis:,.2f} TL | {durum}")
            prev_satis = satis
            row += 1
        else:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] Could not fetch price, retrying...")

        time.sleep(INTERVAL)

if __name__ == "__main__":
    main()
