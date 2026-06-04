from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from typing import List, Dict, Optional
import os
from dotenv import load_dotenv
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from services.analyzer import AnalyzerService

load_dotenv()

# gmail.readonly 미동의 시 scope mismatch 경고를 에러로 처리하지 않음
os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")

app = FastAPI(title="Mailfolio API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

analyzer = AnalyzerService()

GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID", "")
GOOGLE_CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET", "")
GOOGLE_REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/callback")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

GOOGLE_SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/gmail.readonly",
]


class AnalysisState:
    def __init__(self):
        self.emails = []
        self.summary = None
        self.coaching = None
        self.status = "idle"

state = AnalysisState()

# state → code_verifier 매핑 (PKCE)
_pending_verifiers: dict = {}


# ─────────────── Root ───────────────

@app.get("/")
async def root():
    return {"message": "Welcome to Mailfolio API"}


# ─────────────── Auth ───────────────

@app.get("/auth/google")
async def auth_google():
    """Google OAuth 로그인 URL로 리다이렉트"""
    if not GOOGLE_CLIENT_ID or GOOGLE_CLIENT_ID == "your_google_client_id_here":
        raise HTTPException(
            status_code=503,
            detail="Google OAuth 미설정: .env에 GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET을 입력하세요."
        )
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "redirect_uris": [GOOGLE_REDIRECT_URI],
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=GOOGLE_SCOPES,
        redirect_uri=GOOGLE_REDIRECT_URI,
        autogenerate_code_verifier=False,
    )
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return RedirectResponse(url=auth_url)


@app.get("/auth/callback")
async def auth_callback(code: str = Query(...), state: str = Query(default=None)):
    """OAuth 콜백 — code를 access_token으로 교환 후 프론트엔드로 리다이렉트"""
    if not GOOGLE_CLIENT_ID or GOOGLE_CLIENT_ID == "your_google_client_id_here":
        raise HTTPException(status_code=503, detail="Google OAuth 미설정")

    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": GOOGLE_CLIENT_ID,
                "client_secret": GOOGLE_CLIENT_SECRET,
                "redirect_uris": [GOOGLE_REDIRECT_URI],
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        scopes=GOOGLE_SCOPES,
        redirect_uri=GOOGLE_REDIRECT_URI,
        autogenerate_code_verifier=False,
    )
    flow.fetch_token(code=code)
    credentials = flow.credentials
    access_token = credentials.token

    granted_scopes = set(credentials.scopes or [])
    has_gmail = "https://www.googleapis.com/auth/gmail.readonly" in granted_scopes

    return RedirectResponse(url=f"{FRONTEND_URL}/?access_token={access_token}&has_gmail={str(has_gmail).lower()}")


@app.get("/auth/me")
async def get_me(access_token: str = Query(...)):
    """access_token으로 Google 유저 정보 반환"""
    try:
        creds = Credentials(token=access_token)
        service = build("oauth2", "v2", credentials=creds)
        user_info = service.userinfo().get().execute()
        return {
            "email": user_info.get("email"),
            "name": user_info.get("name"),
            "picture": user_info.get("picture"),
        }
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"인증 실패: {e}")


# ─────────────── Analyze ───────────────

@app.post("/analyze/start")
async def start_analysis(access_token: Optional[str] = Query(default=None)):
    """
    이메일 분석 시작 (Groq API 2회 호출로 최적화).
    access_token이 있으면 실제 Gmail, 없으면 mock 이메일 사용.
    """
    state.status = "analyzing"

    # Stage 1: 이메일 수집 + 제목 기반 분류 (1 API call)
    raw_emails = analyzer.get_emails(access_token=access_token)
    state.emails = analyzer.categorize_titles(raw_emails)

    # Stage 2: 심층 분석 (1 API call)
    state.summary = analyzer.deep_analyze_top_10_percent(state.emails)

    # Stage 3: 커리어 코칭 — 분석 직후 함께 생성 (1 API call)
    state.coaching = analyzer.career_coaching(state.summary)

    state.status = "completed"

    return {"message": "분석 완료", "summary": state.summary}


@app.get("/analyze/status")
async def get_status():
    return {
        "status": state.status,
        "emails_count": len(state.emails),
        "summary": state.summary,
    }


@app.get("/analyze/emails", response_model=List[Dict])
async def get_scored_emails():
    if not state.emails:
        raise HTTPException(status_code=404, detail="분석 결과 없음")
    return state.emails


# ─────────────── Career Coaching ───────────────

@app.get("/career/coaching")
async def get_career_coaching():
    """분석 결과 기반 AI 커리어 코칭 반환 (analyze/start 시 이미 생성됨)"""
    if not state.summary:
        raise HTTPException(status_code=404, detail="먼저 /analyze/start를 호출하세요.")

    if state.coaching is None:
        state.coaching = analyzer.career_coaching(state.summary)

    return state.coaching


@app.get("/growth/trend")
async def get_growth_trend():
    if not state.emails:
        raise HTTPException(status_code=404, detail="먼저 /analyze/start를 호출하세요.")
    return analyzer.growth_trend_report(state.emails)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
