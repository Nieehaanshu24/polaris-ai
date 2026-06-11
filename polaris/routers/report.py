import json
import html
from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import HTMLResponse

router = APIRouter()

def sanitize(value):
    if not isinstance(value, str):
        return str(value)
    return html.escape(value)

@router.post("/api/report")
async def report_endpoint(candidate_data: str = Form(...)):
    try:
        data = json.loads(candidate_data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid JSON candidate data: {str(e)}")
    
    # Sanitize all inputs to prevent Reflected XSS
    name = sanitize(data.get('candidate_name', 'Unknown'))
    score = sanitize(data.get('overall_score', 'N/A'))
    auth_score_raw = data.get('authenticity_score', 0)
    auth_score = sanitize(auth_score_raw)
    auth_color = '#16a34a' if isinstance(auth_score_raw, int) and auth_score_raw >= 70 else '#dc2626'
    rec = sanitize(data.get('shortlist_recommendation', 'N/A'))
    role = sanitize(data.get('current_role', 'N/A'))
    exp = sanitize(data.get('years_experience', 'N/A'))
    edu = sanitize(data.get('education', 'N/A'))
    summary = sanitize(data.get('overall_reasoning') or data.get('score_rationale') or data.get('summary', 'No summary provided.'))
    
    strengths = "".join(f"<li>{sanitize(s)}</li>" for s in data.get('key_strengths', []))
    gaps = "".join(f"<li>{sanitize(g)}</li>" for g in data.get('gaps', []))
    
    reasoning = sanitize(data.get('score_explainability', {}).get('overall_score', {}).get('reasoning', 'N/A'))
    red_flags = sanitize(", ".join(data.get('red_flags', [])) if data.get('red_flags') else 'None detected.')
    bs_flags = sanitize(", ".join(data.get('bs_detector_flags', [])) if data.get('bs_detector_flags') else 'Clean.')

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Polaris Hiring Report - {name}</title>
        <style>
            body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; line-height: 1.6; color: #333; max-width: 800px; margin: 0 auto; padding: 2rem; }}
            h1 {{ border-bottom: 2px solid #6366f1; padding-bottom: 0.5rem; color: #111; }}
            h2 {{ margin-top: 2rem; color: #444; border-bottom: 1px solid #eee; padding-bottom: 0.5rem; }}
            .score-box {{ background: #f8fafc; border: 1px solid #e2e8f0; padding: 1rem; border-radius: 8px; text-align: center; display: inline-block; min-width: 120px; margin-right: 1rem; }}
            .score-val {{ font-size: 2rem; font-weight: bold; color: #6366f1; }}
            .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 2rem; }}
            .tag {{ background: #e0e7ff; color: #4f46e5; padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.85rem; display: inline-block; margin: 0.2rem; }}
            .red-flag {{ color: #dc2626; }}
            .print-btn {{ position: fixed; top: 20px; right: 20px; background: #6366f1; color: white; border: none; padding: 10px 20px; border-radius: 5px; cursor: pointer; }}
            @media print {{ .print-btn {{ display: none; }} body {{ padding: 0; }} }}
        </style>
    </head>
    <body>
        <button class="print-btn" onclick="window.print()">Print to PDF</button>
        <h1>Executive Hiring Report</h1>
        
        <div style="display: flex; margin-bottom: 2rem;">
            <div class="score-box">
                <div>Overall Match</div>
                <div class="score-val">{score}</div>
            </div>
            <div class="score-box">
                <div>Authenticity</div>
                <div class="score-val" style="color: {auth_color}">{auth_score}</div>
            </div>
            <div class="score-box">
                <div>Recommendation</div>
                <div class="score-val" style="font-size: 1.2rem; margin-top: 0.5rem; color: #333;">{rec}</div>
            </div>
        </div>

        <div class="grid">
            <div>
                <h2>Candidate Profile</h2>
                <p><strong>Name:</strong> {name}</p>
                <p><strong>Role:</strong> {role}</p>
                <p><strong>Experience:</strong> {exp} years</p>
                <p><strong>Education:</strong> {edu}</p>
            </div>
            <div>
                <h2>Executive Summary</h2>
                <p>{summary}</p>
            </div>
        </div>

        <h2>Strengths & Gaps</h2>
        <div class="grid">
            <div>
                <h3 style="color: #16a34a;">Key Strengths</h3>
                <ul>{strengths}</ul>
            </div>
            <div>
                <h3 style="color: #dc2626;">Identified Gaps</h3>
                <ul>{gaps}</ul>
            </div>
        </div>

        <h2>AI Explainability & Risk</h2>
        <p><strong>Reasoning:</strong> {reasoning}</p>
        <p class="red-flag"><strong>Risk Factors:</strong> {red_flags}</p>
        <p class="red-flag"><strong>BS Detector:</strong> {bs_flags}</p>
    </body>
    </html>
    """
    
    return HTMLResponse(content=html_content)
