"""Gmail API 래퍼 서비스"""
import os
from typing import List, Dict, Optional
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials


def fetch_gmail_emails(access_token: str, max_results: int = 200) -> Optional[List[Dict]]:
    """
    Gmail API를 사용하여 실제 이메일 목록(제목, 발신자, 날짜)을 가져옵니다.
    access_token이 없거나 실패하면 None 반환 → analyzer에서 mock으로 fallback
    """
    try:
        creds = Credentials(token=access_token)
        service = build("gmail", "v1", credentials=creds)

        # 받은 편지함에서 최대 max_results개 가져오기
        result = service.users().messages().list(
            userId="me",
            maxResults=max_results,
            labelIds=["INBOX"],
        ).execute()

        messages = result.get("messages", [])
        if not messages:
            return []

        emails = []
        for msg in messages:
            msg_detail = service.users().messages().get(
                userId="me",
                id=msg["id"],
                format="metadata",
                metadataHeaders=["From", "Subject", "Date"],
            ).execute()

            headers = {h["name"]: h["value"] for h in msg_detail.get("payload", {}).get("headers", [])}
            emails.append({
                "id": msg["id"],
                "subject": headers.get("Subject", "(제목 없음)"),
                "sender": headers.get("From", "Unknown"),
                "timestamp": headers.get("Date", ""),
            })

        return emails

    except Exception as e:
        print(f"[Gmail API] 실패: {e}")
        return None
