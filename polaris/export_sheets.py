"""
export_sheets.py — Auto-export screened candidates to Google Sheets
"""

import os
import sys
import json
import csv

def build_curated_data(candidates: list) -> list:
    """Helper to build a clean, ordered, and formatted dataset for Sheets."""
    headers = [
        "Candidate Name", "Email", "Phone", "Location", "Current Role",
        "Years Experience", "Education", "Overall Score", "Shortlist Recommendation",
        "Hiring Risk Level", "Verification Risk Level", "Key Strengths", "Key Concerns"
    ]
    
    data = [headers]
    for c in candidates:
        # Format key concerns/risks
        concerns_list = c.get("hiring_risk_factors", [])
        if isinstance(concerns_list, list) and concerns_list and isinstance(concerns_list[0], dict):
            concerns = ", ".join(f"[{rf.get('severity', 'LOW')}] {rf.get('factor')}: {rf.get('details')}" for rf in concerns_list)
        else:
            concerns = ", ".join(c.get("gaps", []) or c.get("red_flags", []) or [])
            
        strengths = c.get("key_strengths", [])
        if isinstance(strengths, list):
            strengths_str = ", ".join(strengths)
        else:
            strengths_str = str(strengths)
            
        row = [
            str(c.get("candidate_name") or "N/A"),
            str(c.get("email") or "N/A"),
            str(c.get("phone") or "N/A"),
            str(c.get("location") or "N/A"),
            str(c.get("current_role") or "N/A"),
            str(c.get("years_experience") or 0),
            str(c.get("education") or "N/A"),
            str(c.get("overall_score") or 0),
            str(c.get("shortlist_recommendation") or "Maybe"),
            str(c.get("hiring_risk_level") or "Low Risk"),
            str(c.get("verification_risk_level") or "Low Risk"),
            strengths_str,
            concerns
        ]
        data.append(row)
    return data

def export_to_sheets_oauth(candidates: list, oauth_token: str, sheet_title: str = "Polaris — Screened Candidates"):
    try:
        import gspread
        from google.oauth2.credentials import Credentials
    except ImportError:
        raise ImportError("Google Sheets export dependencies missing. Run: pip install gspread google-auth")

    creds = Credentials(token=oauth_token)
    client = gspread.authorize(creds)

    if not candidates:
        return None

    data = build_curated_data(candidates)

    # Create sheet
    sh = client.create(sheet_title)
    ws = sh.get_worksheet(0)
    ws.update("A1", data)

    # Format header row (bold, freeze)
    ws.format("1:1", {"textFormat": {"bold": True}, "backgroundColor": {"red": 0.05, "green": 0.05, "blue": 0.05}})
    ws.freeze(rows=1)

    url = f"https://docs.google.com/spreadsheets/d/{sh.id}"
    return url

def export_to_sheets(candidates: list, sheet_title: str = "Polaris — Screened Candidates"):
    try:
        import gspread
        from google.oauth2.service_account import Credentials
    except ImportError:
        raise ImportError("Google Sheets export dependencies missing. Run: pip install gspread google-auth")

    creds_path = os.getenv("GOOGLE_CREDS")
    if not creds_path:
        raise ValueError("Set GOOGLE_CREDS env var to your service account JSON path.")

    scope = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = Credentials.from_service_account_file(creds_path, scopes=scope)
    client = gspread.authorize(creds)

    if not candidates:
        return None

    data = build_curated_data(candidates)

    # Create sheet
    sh = client.create(sheet_title)
    ws = sh.get_worksheet(0)
    ws.update("A1", data)

    # Format header row (bold, freeze)
    ws.format("1:1", {"textFormat": {"bold": True}, "backgroundColor": {"red": 0.05, "green": 0.05, "blue": 0.05}})
    ws.freeze(rows=1)

    url = f"https://docs.google.com/spreadsheets/d/{sh.id}"
    print(f"\n✅ Exported to Google Sheets!\n🔗 {url}\n")
    return url

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python export_sheets.py screened_candidates.csv")
        sys.exit(1)
    
    # Simple CLI wrapper
    try:
        with open(sys.argv[1], mode='r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            candidates_list = list(reader)
        export_to_sheets(candidates_list)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
