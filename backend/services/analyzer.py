import random
import os
import json
import re
from typing import List, Dict, Optional
import anthropic
from groq import Groq
from services.gmail import fetch_gmail_emails


def _extract_json(text: str):
    # Remove markdown fences
    text = re.sub(r"```(?:json)?\s*", "", text).strip()
    text = text.replace("```", "").strip()

    # Try direct parse first
    try:
        cleaned = re.sub(r",\s*([}\]])", r"\1", text)
        return json.loads(cleaned)
    except Exception:
        pass

    # Find JSON array of objects [{ or JSON object {
    # Prefer [{ over lone [ to avoid matching [word] patterns
    arr_match = re.search(r'\[\s*\{', text)
    obj_match = re.search(r'\{', text)

    if arr_match and (not obj_match or arr_match.start() <= obj_match.start()):
        first = arr_match.start()
        opener, closer = '[', ']'
    elif obj_match:
        first = obj_match.start()
        opener, closer = '{', '}'
    else:
        raise ValueError("No JSON found in response")

    # Walk characters to find matching closer (skip content inside strings)
    depth = 0
    in_string = False
    escape_next = False
    end = first
    for i, ch in enumerate(text[first:], start=first):
        if escape_next:
            escape_next = False
            continue
        if ch == '\\' and in_string:
            escape_next = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == opener:
            depth += 1
        elif ch == closer:
            depth -= 1
            if depth == 0:
                end = i
                break

    json_str = text[first:end + 1]
    json_str = re.sub(r",\s*([}\]])", r"\1", json_str)
    return json.loads(json_str)


class AnalyzerService:
    def __init__(self):
        groq_key = os.getenv("GROQ_API_KEY")
        self.groq = Groq(api_key=groq_key) if groq_key else None
        # fallback: Anthropic (unused if Groq key is set)
        claude_key = os.getenv("CLAUDE_API_KEY")
        self.client = anthropic.Anthropic(api_key=claude_key)
        # openai/gpt-oss-120b preferred (200K TPD limit), fallback to llama-3.3-70b-versatile
        self.model = "llama-3.3-70b-versatile"
        self.model_premium = "openai/gpt-oss-120b"
        self.categories = ["Work", "Project", "Newsletter", "Finance", "Social", "Spam"]

    def _chat(self, prompt: str, max_tokens: int = 4000, prefer_premium: bool = False) -> str:
        """Groq chat completion with multi-model fallback on rate limits."""
        # Model priority: premium first if requested, then cascade through available models
        if prefer_premium:
            models_to_try = [self.model_premium, self.model, "qwen/qwen3-32b", "meta-llama/llama-4-scout-17b-16e-instruct"]
        else:
            models_to_try = [self.model, self.model_premium, "qwen/qwen3-32b", "meta-llama/llama-4-scout-17b-16e-instruct"]
        last_err = None
        for model in models_to_try:
            try:
                resp = self.groq.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=max_tokens,
                    temperature=0.3,
                )
                content = (resp.choices[0].message.content or "").strip()
                if content:
                    return content
                print(f"[_chat] Empty response from {model}")
            except Exception as e:
                last_err = e
                err_str = str(e)
                print(f"[_chat] {model}: {err_str[:120]}")
                # Continue to next model on rate limits (429) or size errors (413)
                is_retryable = "429" in err_str or "rate_limit" in err_str or "413" in err_str or "too large" in err_str.lower()
                if not is_retryable:
                    break
        raise last_err or ValueError("All models failed")

    def generate_mock_emails(self, count: int = 60) -> List[Dict]:
        subject_groups = [
            # ── Project / Technical (high importance) ──
            ("RE: Architecture Review - auth service (v2)", "cto@startup.io"),
            ("Postmortem: DB outage Jan 15 — root cause & fix", "manager@corp.com"),
            ("GitHub: PR #142 merged — feature/auth-v2 (2,300 LOC)", "bot@github.com"),
            ("Open Source PR merged — django-filter #897", "bot@github.com"),
            ("Jira: [PROJ-234] Backend API rate limiter completed", "noreply@jira.atlassian.com"),
            ("RE: System Design: distributed job queue proposal", "tech-lead@corp.com"),
            ("Code Review request: GraphQL schema migration", "colleague@corp.com"),
            ("Vercel: Deploy successful — production (v3.7.1)", "noreply@vercel.com"),
            ("GitHub Actions: CI pipeline green on main", "bot@github.com"),
            ("RE: Performance optimization — 40% API latency reduction", "tech-lead@corp.com"),
            ("Security audit report: auth module — 0 critical findings", "security@corp.com"),
            ("RE: RFC — migrating monolith to microservices", "architect@corp.com"),
            ("GitHub: Issue #421 closed — memory leak fixed", "bot@github.com"),
            ("RE: Tech debt sprint results — 12 legacy endpoints refactored", "manager@corp.com"),
            ("Datadog: Anomaly detected & resolved — checkout service", "alerts@datadoghq.com"),
            # ── Work / Leadership (high importance) ──
            ("Conference Talk Accepted: if(kakao) 2025 — AI in Production", "organizer@if.kakao.com"),
            ("RE: Onboarding plan for 3 new backend engineers", "hr@corp.com"),
            ("OKR Review Q4 — Engineering team scores: 0.87/1.0", "manager@corp.com"),
            ("RE: Cross-team sync — payments × platform alignment", "pm@corp.com"),
            ("RE: Tech interview feedback — Senior Engineer (Hire)", "hr@corp.com"),
            ("RE: Product Roadmap Q2 — backend feasibility sign-off", "product@corp.com"),
            ("RE: Engineering blog post: 'How we scaled to 10M events/day'", "editor@techblog.corp.com"),
            ("Podcast invitation: 'Backend Stories' — distributed systems ep.", "host@backendstories.fm"),
            ("RE: Mentorship session notes — junior dev growth plan", "mentee@corp.com"),
            ("RE: Incident response drill — 15-min recovery achieved", "sre@corp.com"),
            ("RE: Hiring committee — final decision: Staff Engineer offer", "hiring@bigco.com"),
            ("PyCon KR 2025 CFP — Talk selected: Zero-downtime deployments", "committee@pycon.kr"),
            ("RE: 1:1 notes — career progression to Senior II", "manager@corp.com"),
            ("AWS re:Invent — Speaker confirmation (Nov session)", "speakers@reinvent.aws"),
            ("RE: API design proposal — approved by architecture board", "arch-board@corp.com"),
            # ── Newsletter / Learning (medium) ──
            ("The Pragmatic Engineer: Inside high-growth eng orgs", "newsletter@pragmaticengineer.com"),
            ("ByteByteGo: How Discord stores messages", "newsletter@bytebytego.com"),
            ("TLDR: This week in tech", "newsletter@tldr.tech"),
            ("Kubernetes Newsletter — CNCF project updates", "newsletter@cncf.io"),
            ("Hacker Newsletter #624", "newsletter@hackernewsletter.com"),
            ("LangChain Weekly: RAG patterns in production", "newsletter@langchain.ai"),
            ("Staff Eng Newsletter: Influence without authority", "newsletter@staffeng.com"),
            # ── Finance / Admin (low) ──
            ("AWS Invoice Feb 2025 — $1,240.50", "billing@aws.amazon.com"),
            ("Stripe: Consulting payment received $3,500", "notifications@stripe.com"),
            ("GitHub Copilot: Subscription active", "billing@github.com"),
            ("AWS Usage Alert: 85% budget threshold", "alerts@aws.amazon.com"),
            ("1Password Business: Renewal confirmation", "billing@1password.com"),
            # ── Social / Community (low-medium) ──
            ("LinkedIn: 3 people reacted to your post on system design", "notifications@linkedin.com"),
            ("RE: Coffee chat — Senior Engineer at Kakao", "kim.junghyun@kakao.com"),
            ("GDG Seoul DevFest — Speaker confirmation", "events@gdgseoul.com"),
            ("RE: Open source maintainer Q&A — your PR was featured", "maintainer@opensource.com"),
            ("Medium: Your article 'Async patterns in Python' — 1.2K reads", "noreply@medium.com"),
        ]
        # Weighted: project/work emails 2.5x more likely for rich analysis signal
        weighted_subjects = subject_groups[:30] * 2 + subject_groups[30:]
        emails = []
        import datetime
        today = datetime.date.today()
        # Distribute over past 12 months for realistic calendar view
        start_date = today - datetime.timedelta(days=364)
        for i in range(count):
            days_offset = random.randint(0, 364)
            email_date = start_date + datetime.timedelta(days=days_offset)
            # Skip future dates
            if email_date > today:
                email_date = today - datetime.timedelta(days=random.randint(1, 30))
            # Business hours pattern: 70% of emails during 9-18
            if random.random() < 0.7:
                hour = random.randint(9, 18)
            else:
                hour = random.choice([7, 8, 19, 20, 21, 22])
            minute = random.randint(0, 59)
            subj_sender = random.choice(weighted_subjects)
            # Add slight variation to subjects
            subject = subj_sender[0]
            sender = subj_sender[1]
            emails.append({
                "id": str(i),
                "subject": subject,
                "sender": sender,
                "timestamp": f"{email_date.strftime('%Y-%m-%d')} {hour:02d}:{minute:02d}",
            })
        return emails

    def get_emails(self, access_token: Optional[str] = None, count: int = 60) -> List[Dict]:
        if access_token:
            real = fetch_gmail_emails(access_token, max_results=count)
            if real is not None:
                return real
        return self.generate_mock_emails(count)

    def categorize_titles(self, emails: List[Dict]) -> List[Dict]:
        """Stage 1: 이메일 제목 기반 카테고리 분류 + 중요도 + 간단 이유"""
        batch_size = 60  # single batch — one API call
        scored_emails = []

        for batch_start in range(0, len(emails), batch_size):
            batch = emails[batch_start:batch_start + batch_size]
            subjects_list = "\n".join(
                [f"{i+1}. [{e['sender']}] {e['subject']}" for i, e in enumerate(batch)]
            )
            prompt = f"""다음 이메일 목록을 분석하여 JSON 배열로만 반환하세요. 모든 텍스트는 한국어로 작성하세요.

이메일 목록:
{subjects_list}

반환 형식 (JSON 배열, 다른 텍스트 없이):
[{{"index": 1, "category": "Work|Project|Newsletter|Finance|Social|Spam", "importance_score": 0.0~1.0, "brief_reason": "중요한 이유 한 문장 (한국어)"}}, ...]

카테고리 기준:
- Work: 업무 협업, 회의, 피드백, 팀 소통
- Project: 프로젝트, GitHub, Jira, 개발, 코드리뷰
- Newsletter: 뉴스레터, 구독, 마케팅 콘텐츠
- Finance: 청구서, 결제, 금융 관련
- Social: 개인 연락, SNS, 행사
- Spam: 스팸, 광고, 무관련

중요도(0.0~1.0) 기준:
- 0.8~1.0: 핵심 협업/의사결정/프로젝트 성과물
- 0.5~0.7: 일반 업무/학습
- 0.2~0.4: 정보성/뉴스레터
- 0.0~0.2: 스팸/광고"""

            try:
                response_text = self._chat(prompt, max_tokens=8000)
                try:
                    results = _extract_json(response_text)
                except Exception as parse_err:
                    print(f"[categorize_titles] JSON parse error: {parse_err}\nRaw (first 300): {repr(response_text[:300])}")
                    raise
                for result in results:
                    idx = result["index"] - 1
                    if 0 <= idx < len(batch):
                        scored_emails.append({
                            **batch[idx],
                            "importance_score": min(1.0, float(result.get("importance_score", 0.5))),
                            "category": result.get("category", "Social"),
                            "brief_reason": result.get("brief_reason", ""),
                        })
            except Exception as e:
                print(f"[categorize_titles] 배치 실패, fallback: {e}")
                for email in batch:
                    score = random.uniform(0.1, 0.9)
                    subj_lower = email["subject"].lower()
                    if any(k in subj_lower for k in ["project", "update", "jira", "github", "feedback", "review", "design"]):
                        score = random.uniform(0.6, 0.9)
                        category = "Project"
                    elif any(k in subj_lower for k in ["meeting", "sync", "agenda", "weekly", "sprint"]):
                        score = random.uniform(0.5, 0.8)
                        category = "Work"
                    elif "news" in subj_lower or "newsletter" in subj_lower:
                        score = random.uniform(0.2, 0.5)
                        category = "Newsletter"
                    elif any(k in subj_lower for k in ["invoice", "payment", "billing", "stripe"]):
                        score = random.uniform(0.3, 0.6)
                        category = "Finance"
                    else:
                        score = random.uniform(0.1, 0.4)
                        category = random.choice(self.categories)
                    scored_emails.append({
                        **email,
                        "importance_score": min(1.0, score),
                        "category": category,
                        "brief_reason": "이메일 패턴 기반 자동 분류",
                    })

        scored_emails.sort(key=lambda x: x["importance_score"], reverse=True)
        return scored_emails

    def _analyze_core(self, emails_summary: str) -> Dict:
        """Prompt 2/5: 핵심 분석 — 점수, SWOT, 키워드, 강점, 내러티브"""
        prompt = f"""커리어 분석가로서 아래 이메일 패턴을 한국어로 심층 분석하고 JSON만 반환하세요. 이메일 제목을 직접 인용하여 구체적으로 작성하세요.

이메일 데이터:
{emails_summary}

JSON 구조 (한국어, 상세하게):
{{
  "narrative": "5~6문장. 이메일 제목을 따옴표로 인용하며 이 사람의 커리어 스토리를 구체적으로 서술. 협업, 기술, 성장 측면 포함.",
  "overall_assessment": "3~4문장. 이메일 패턴에서 드러나는 커리어 수준, 차별화 포인트, 시장 가치 평가.",
  "communication_style": "소통 방식과 협업 패턴 특징 2문장.",
  "top_keywords": ["역량1","역량2","역량3","역량4","역량5","역량6","역량7","역량8"],
  "strengths": [
    {{"title":"강점 이름","description":"이메일 근거를 포함한 구체적 설명 2~3문장","evidence":"인용한 이메일 제목과 패턴"}},
    {{"title":"강점 이름","description":"설명","evidence":"근거"}},
    {{"title":"강점 이름","description":"설명","evidence":"근거"}}
  ],
  "swot": {{
    "strengths": ["구체적 강점1 (이메일 근거 포함)","구체적 강점2","구체적 강점3"],
    "weaknesses": ["구체적 약점1","구체적 약점2","구체적 약점3"],
    "opportunities": ["시장 기회1","시장 기회2","시장 기회3"],
    "threats": ["리스크1","리스크2"]
  }},
  "portfolio_score": {{"total":0~100,"collaboration":0~100,"technical_depth":0~100,"communication":0~100,"growth_trajectory":0~100,"diversity":0~100,"rationale":"점수 산정 근거 2~3문장 (이메일 패턴 인용)"}},
  "communication_patterns": {{"dominant_type":"소통 유형 (협업자/결정자/학습자 등)","response_style":"응답 패턴 특징","collaboration_score":0~100,"key_collaborators":["주요 협업 영역 1","영역 2"],"content_focus":"주요 소통 내용"}},
  "keyword_weights": {{"역량1":100,"역량2":85,"역량3":70,"역량4":60,"역량5":55,"역량6":45,"역량7":40,"역량8":35}}
}}"""
        response = self._chat(prompt, max_tokens=4000)
        return _extract_json(response)

    def _analyze_sections(self, emails_summary: str, keywords: str) -> Dict:
        """Prompt 3/5: 포트폴리오 섹션, 이메일 분석, 타임라인, 체크리스트"""
        prompt = f"""커리어 분석가로서 아래 이메일 패턴을 바탕으로 실용적인 포트폴리오 섹션을 생성하고 JSON만 반환하세요.

이메일 데이터:
{emails_summary}
핵심 역량: {keywords}

JSON 구조 (한국어, 구체적으로):
{{
  "portfolio_sections": [
    {{"title":"섹션명 (5글자 이내 명사형)","description":"이메일 패턴 기반 2~3문장 설명. 구체적 수치나 프로젝트명 포함","evidence":"인용 이메일 제목","why_important":"채용 담당자 관점에서 왜 중요한지 1~2문장","skill_signals":["관련스킬1","관련스킬2","관련스킬3"],"emails":["이메일 제목 그대로"],"action_items":["포트폴리오에 추가할 구체적 행동1","행동2"]}},
    ... (4~5개 섹션)
  ],
  "email_analysis": [
    {{"subject":"이메일제목 그대로","importance_reason":"포트폴리오 관점에서 중요한 이유 1~2문장","skills_shown":["드러나는스킬1","스킬2","스킬3"],"portfolio_value":"포트폴리오에서 어떻게 활용할지 구체적 방법","career_signal":"이 이메일이 보여주는 커리어 성장 신호"}}
    ... (모든 이메일 분석)
  ],
  "growth_opportunities": [
    {{"area":"성장 영역명","description":"현재 이메일 패턴에서 발견한 기회 설명","action":"지금 당장 할 수 있는 구체적 행동 (동사로 시작)","timeline":"단기(1~3개월)|중기(3~6개월)|장기(6개월+)"}}
    ... (4~5개)
  ],
  "portfolio_checklist": [
    {{"item":"핵심 역량 증명","status":"strong|weak|missing","tip":"구체적인 개선 팁 1문장"}},
    {{"item":"협업 경험","status":"strong|weak|missing","tip":"팁"}},
    {{"item":"수치화된 성과","status":"strong|weak|missing","tip":"팁"}},
    {{"item":"리더십 / 멘토링","status":"strong|weak|missing","tip":"팁"}},
    {{"item":"외부 가시성","status":"strong|weak|missing","tip":"팁"}},
    {{"item":"기술 깊이 증명","status":"strong|weak|missing","tip":"팁"}},
    {{"item":"성장 스토리","status":"strong|weak|missing","tip":"팁"}},
    {{"item":"다양성 / 폭","status":"strong|weak|missing","tip":"팁"}}
  ],
  "career_timeline": [
    {{"period":"YYYY-MM","milestone":"마일스톤 (10자 이내)","description":"이 시기 이메일 패턴이 보여주는 성장 내용 1~2문장","type":"project|achievement|collaboration|learning"}}
    ... (5~6개, 시간 순서)
  ],
  "skill_matrix": {{}}
}}"""
        response = self._chat(prompt, max_tokens=4000)
        return _extract_json(response)

    def deep_analyze_top_10_percent(self, scored_emails: List[Dict]) -> Dict:
        """Prompts 2+3/5: 코어 분석 → 섹션 분석 순차 호출 (커리어 관련 상위 이메일)"""
        # Prefer career-relevant categories: Work and Project rank highest
        PRIORITY_CATS = {"Work", "Project", "Social"}
        top_count = max(3, len(scored_emails) // 5)  # ~20% target

        # Primary: career-relevant emails by importance, secondary: the rest
        career_emails = [e for e in scored_emails if e.get("category") in PRIORITY_CATS]
        other_emails = [e for e in scored_emails if e.get("category") not in PRIORITY_CATS]
        # Fill up to top_count, career-relevant first
        top_emails = (career_emails + other_emails)[:top_count]

        emails_summary = "\n".join([
            f"- [{e['category']}] 제목: \"{e['subject']}\" | 발신: {e['sender']} | 중요도: {e['importance_score']:.2f}"
            for e in top_emails
        ])

        _CORE_FALLBACK = {
            "narrative": "기술 협업과 프로젝트 주도에 강점을 가진 개발자입니다. 코드 리뷰, 스프린트 운영, 아키텍처 논의 등 팀 기반 업무에서 반복적인 기여 패턴이 나타납니다. 지속적인 학습과 오픈소스 참여로 기술 깊이를 넓히고 있으며, 협업 도구를 적극 활용하는 실용적인 엔지니어입니다.",
            "overall_assessment": "이메일 패턴에서 협업 중심의 업무 스타일이 명확히 드러납니다. GitHub, Jira 등의 도구를 통한 팀 소통이 활발하고, 코드 리뷰와 프로젝트 업데이트에 지속적으로 참여하고 있습니다.",
            "communication_style": "요청에 빠르게 반응하고 명확한 근거를 제시하는 소통 방식이 특징입니다.",
            "top_keywords": ["기술 협업", "프로젝트 관리", "코드 리뷰", "지속적 학습", "시스템 설계", "배포 자동화", "기술 문서화", "팀 리더십"],
            "strengths": [
                {"title": "협업 주도력", "description": "팀 내 코드 리뷰와 아키텍처 논의를 적극적으로 이끌고 있습니다.", "evidence": "GitHub PR 리뷰 요청과 아키텍처 리뷰 이메일이 반복적으로 나타납니다."},
                {"title": "프로젝트 실행력", "description": "스프린트 계획부터 배포까지 전 과정에 참여하는 패턴이 보입니다.", "evidence": "Sprint Planning, Vercel 배포 알림, Jira 작업 완료 이메일이 연속적으로 확인됩니다."},
                {"title": "기술 학습 의지", "description": "기술 뉴스레터 구독과 컨퍼런스 참여로 최신 동향을 꾸준히 추적합니다.", "evidence": "Tech Weekly, 컨퍼런스 발표 수락 이메일이 주기적으로 나타납니다."},
            ],
            "swot": {
                "strengths": ["코드 리뷰와 협업을 통한 팀 품질 기여", "프로젝트 전 주기 참여 경험", "지속적인 기술 학습 의지"],
                "weaknesses": ["기술 블로그 등 외부 가시성 부족", "리더십 역할 전환 기회 필요"],
                "opportunities": ["협업 경험을 시니어/리드 역할로 전환", "오픈소스 기여로 외부 인지도 확보"],
                "threats": ["비슷한 경험을 가진 개발자와의 차별화 필요", "빠르게 변화하는 기술 스택 대응"],
            },
            "portfolio_score": {"total": 68, "collaboration": 80, "technical_depth": 65, "communication": 70, "growth_trajectory": 60, "diversity": 55, "rationale": "협업 역량은 높지만 외부 공개 자료와 리더십 경험이 부족합니다."},
            "communication_patterns": {"dominant_type": "협업자", "response_style": "팀 기반 소통을 선호하며 도구를 통한 비동기 협업에 능숙합니다.", "collaboration_score": 78, "key_collaborators": ["개발팀", "프로젝트 관리 도구"], "content_focus": "기술 협업과 프로젝트 업데이트 중심"},
            "keyword_weights": {"기술 협업": 95, "프로젝트 관리": 85, "코드 리뷰": 80, "지속적 학습": 65, "시스템 설계": 55},
        }
        _SECTIONS_FALLBACK = {
            "portfolio_sections": [
                {"title": "기술 협업 & 코드 리뷰", "description": "팀 내 기술 의사결정과 코드 품질 향상에 기여한 실적입니다.", "evidence": "GitHub PR 리뷰 요청과 아키텍처 리뷰 이메일", "why_important": "코드 리뷰 문화를 주도하는 개발자는 팀 전체 품질을 높입니다.", "skill_signals": ["코드 리뷰", "기술 문서화", "팀 커뮤니케이션"], "emails": [], "action_items": ["PR 리뷰 코멘트 수 수치화", "아키텍처 결정 문서 링크 추가"]},
                {"title": "프로젝트 배포 & 운영", "description": "실제 서비스 배포와 안정적인 운영 경험을 보여주는 섹션입니다.", "evidence": "Vercel 배포 알림, AWS 알림, 포스트모템 이메일", "why_important": "운영 경험이 있는 개발자는 시스템 신뢰성에 대한 이해가 깊습니다.", "skill_signals": ["배포 자동화", "모니터링", "인시던트 대응"], "emails": [], "action_items": ["배포 빈도/성공률 수치 추가", "주요 인시던트 대응 사례 작성"]},
            ],
            "email_analysis": [],
            "growth_opportunities": [
                {"area": "기술 리더십", "description": "협업 패턴에서 리드 역할로의 전환 가능성이 보입니다.", "action": "팀 내 기술 결정 과정을 문서화하고 공유하세요.", "timeline": "중기(3~6개월)"},
                {"area": "오픈소스 기여", "description": "기술 관심사가 오픈소스 생태계와 연결될 수 있습니다.", "action": "관심 프로젝트에 PR을 제출하고 GitHub 프로필을 강화하세요.", "timeline": "단기(1~3개월)"},
            ],
            "portfolio_checklist": [
                {"item": "핵심 역량 증명", "status": "strong", "tip": "코드 리뷰와 협업 이메일이 역량을 잘 증명하고 있습니다."},
                {"item": "협업 경험", "status": "strong", "tip": "팀 기반 프로젝트 참여 패턴이 명확하게 보입니다."},
                {"item": "수치화된 성과", "status": "weak", "tip": "배포 횟수, PR 리뷰 수 등 수치를 포트폴리오에 추가하세요."},
                {"item": "리더십 / 멘토링", "status": "weak", "tip": "기술 결정 주도나 신규 팀원 온보딩 경험을 발굴하세요."},
                {"item": "외부 가시성", "status": "missing", "tip": "기술 블로그 작성 또는 오픈소스 기여로 외부 인지도를 높이세요."},
                {"item": "기술 깊이 증명", "status": "weak", "tip": "아키텍처 설계나 포스트모템 문서를 포트폴리오에 포함하세요."},
                {"item": "성장 스토리", "status": "strong", "tip": "지속적인 학습 패턴이 이메일에서 잘 드러납니다."},
                {"item": "다양성 / 폭", "status": "missing", "tip": "도메인을 넓히는 프로젝트나 사이드 프로젝트를 추가하세요."},
            ],
            "career_timeline": [
                {"period": "2025-06", "milestone": "신규 프로젝트 온보딩", "description": "새로운 프로젝트에 합류하여 코드리뷰와 스프린트 사이클을 시작했습니다.", "type": "project"},
                {"period": "2025-08", "milestone": "아키텍처 리뷰 주도", "description": "시스템 아키텍처 논의를 주도하며 기술 의사결정에 참여했습니다.", "type": "achievement"},
                {"period": "2026-01", "milestone": "오픈소스 PR 머지", "description": "오픈소스 프로젝트에 첫 기여가 성공적으로 반영되었습니다.", "type": "collaboration"},
            ],
            "skill_matrix": {},
        }

        try:
            core = self._analyze_core(emails_summary)
        except Exception as e:
            print(f"[analyze_core] 실패: {e}")
            core = _CORE_FALLBACK

        keywords_str = ", ".join(core.get("top_keywords", []))
        try:
            sections = self._analyze_sections(emails_summary, keywords_str)
        except Exception as e:
            print(f"[analyze_sections] 실패: {e}")
            sections = _SECTIONS_FALLBACK

        strengths_raw = core.get("strengths", [])
        strengths_normalized = [
            s if isinstance(s, dict) else {"title": s, "description": "", "evidence": ""}
            for s in strengths_raw
        ]
        core["strengths"] = strengths_normalized

        return {
            **core,
            **sections,
            "analyzed_count": top_count,
            "highlighted_emails": top_emails[:5],
        }

    def _coaching_roles(self, narrative: str, overall: str, keywords: str, strengths_text: str) -> Dict:
        """Prompt 4/5: 직무 추천, 스킬 추천, 스킬갭, 액션플랜"""
        prompt = f"""커리어 코치로서 아래 포트폴리오를 바탕으로 한국어로 직무 코칭을 작성하고 JSON만 반환하세요.

내러티브: {narrative}
종합 평가: {overall}
핵심 역량: {keywords}
강점: {strengths_text}

JSON 구조 (각 배열 3~4개):
{{
  "job_recommendations": [{{"title":"직무명","reason":"추천 이유 2문장","match_score":85,"key_fit":"핵심 적합 포인트","matching_skills":["보유스킬"],"missing_skills":["부족스킬"]}},...],
  "skill_recommendations": [{{"skill":"기술명","reason":"필요 이유","level":"중급","resource":"학습 리소스","expected_impact":"커리어 임팩트"}},...],
  "skill_gap": [{{"skill":"스킬명","current":40,"required":80,"for_role":"직무","how_to_close":"해결 방법"}},...],
  "action_plan": [{{"week":1,"action":"이번 주 행동","goal":"목표"}},{{"week":2,"action":"행동","goal":"목표"}},{{"week":4,"action":"행동","goal":"목표"}}]
}}"""
        response = self._chat(prompt, max_tokens=4000)
        return _extract_json(response)

    def _coaching_content(self, narrative: str, keywords: str, strengths_text: str) -> Dict:
        """Prompt 5/5: GitHub README, LinkedIn, 면접 질문, 자기소개서, 뉴스레터, 격려 메시지"""
        prompt = f"""커리어 코치로서 아래 정보를 바탕으로 전문 콘텐츠를 한국어로 작성하고 JSON만 반환하세요.

내러티브: {narrative}
핵심 역량: {keywords}
강점: {strengths_text}

JSON 구조:
{{
  "github_readme": "GitHub 프로필 README 마크다운 전문 (헤더·기술스택·역량·연락처 포함, 200자 이상)",
  "linkedin_about": "링크드인 자기소개 1인칭 한국어 2~3단락",
  "interview_questions": [{{"question":"예상 질문","hint":"이메일 패턴 기반 답변 힌트"}},...],
  "cover_letter_outline": {{"opening":"오프닝 2~3문장","strengths_paragraph":"강점 3~4문장","growth_paragraph":"성장 의지 2~3문장","closing":"클로징 1~2문장"}},
  "newsletter_recommendations": [{{"name":"뉴스레터명","topic":"주제","reason":"추천 이유","url":"실제URL"}},...],
  "growth_message": "강점을 언급하는 격려 메시지 3~4문장"
}}"""
        response = self._chat(prompt, max_tokens=4000)
        return _extract_json(response)

    def career_coaching(self, summary: Dict) -> Dict:
        """Prompts 4+5/5: 직무 코칭 + 콘텐츠 생성 순차 호출"""
        narrative = summary.get("narrative", "")
        keywords = ", ".join(summary.get("top_keywords", []))
        strengths_raw = summary.get("strengths", [])
        strengths_text = ", ".join(
            s["title"] if isinstance(s, dict) else s for s in strengths_raw
        )
        overall = summary.get("overall_assessment", "")

        _ROLES_FALLBACK = {
            "job_recommendations": [
                {"title": "소프트웨어 엔지니어", "reason": "기술적 역량과 협업 경험이 풍부합니다. 코드 리뷰와 프로젝트 주도 경험이 즉시 기여 가능한 수준입니다.", "match_score": 90, "key_fit": "코드 리뷰와 프로젝트 주도 경험", "matching_skills": ["코드 리뷰", "기술 협업", "프로젝트 관리"], "missing_skills": ["알고리즘 심화", "대규모 시스템 설계"]},
                {"title": "테크니컬 프로덕트 매니저", "reason": "기술 이해도와 팀 소통 능력을 동시에 보유합니다. 개발자와 비개발자 간의 브리지 역할에 적합합니다.", "match_score": 80, "key_fit": "기술-비즈니스 브리지 역할", "matching_skills": ["기술 협업", "소통 능력"], "missing_skills": ["비즈니스 메트릭 이해", "사용자 리서치"]},
                {"title": "DevOps 엔지니어", "reason": "배포 자동화와 시스템 운영 경험이 있습니다. AWS와 Vercel 배포 경험이 기반이 됩니다.", "match_score": 72, "key_fit": "CI/CD 파이프라인 경험", "matching_skills": ["배포 자동화", "클라우드 운영"], "missing_skills": ["Kubernetes", "Terraform"]},
            ],
            "skill_recommendations": [
                {"skill": "System Design", "reason": "대규모 시스템 설계 역량이 시니어 엔지니어 성장에 필수입니다.", "level": "중급", "resource": "System Design Primer (GitHub)", "expected_impact": "시니어 직급 인터뷰 통과율 향상"},
                {"skill": "Kubernetes", "reason": "배포 경험을 컨테이너 오케스트레이션으로 확장할 수 있습니다.", "level": "입문", "resource": "Kubernetes 공식 튜토리얼", "expected_impact": "클라우드 네이티브 역량 추가"},
            ],
            "skill_gap": [
                {"skill": "System Design", "current": 40, "required": 80, "for_role": "Senior Engineer", "how_to_close": "System Design Primer를 읽고 주요 시스템을 직접 설계해보세요."},
                {"skill": "기술 문서화", "current": 50, "required": 80, "for_role": "Tech Lead", "how_to_close": "ADR을 팀 프로젝트에 도입하여 기록을 시작하세요."},
                {"skill": "클라우드 아키텍처", "current": 35, "required": 70, "for_role": "DevOps Engineer", "how_to_close": "AWS Solutions Architect 자격증 학습으로 역량을 쌓으세요."},
                {"skill": "리더십 커뮤니케이션", "current": 55, "required": 75, "for_role": "Engineering Manager", "how_to_close": "팀 내 기술 공유 세션을 주도하며 리더십 경험을 쌓으세요."},
            ],
            "action_plan": [
                {"week": 1, "action": "GitHub 프로필 README 업데이트", "goal": "포트폴리오 첫인상 개선"},
                {"week": 2, "action": "주요 프로젝트 README 상세화", "goal": "기여도 가시화"},
                {"week": 4, "action": "기술 블로그 첫 포스팅 발행", "goal": "전문성 공개 증명"},
            ],
        }
        _CONTENT_FALLBACK = {
            "github_readme": "# 안녕하세요 👋\n\n저는 기술 협업과 프로젝트 주도에 강점을 가진 소프트웨어 엔지니어입니다.\n\n## 🔧 기술 스택\n- **Languages**: Python, JavaScript/TypeScript\n- **Tools**: GitHub, Jira, AWS, Docker\n\n## 💼 주요 역량\n- 코드 리뷰와 아키텍처 논의를 통한 팀 품질 향상\n- 스프린트 기반 프로젝트 전 주기 경험\n\n## 📫 연락\n[![LinkedIn](https://img.shields.io/badge/LinkedIn-연결-blue)](https://linkedin.com)",
            "linkedin_about": "소프트웨어 엔지니어로서 기술 협업과 프로젝트 실행에 강점을 가지고 있습니다. 코드 리뷰, 아키텍처 논의, 스프린트 운영 등 팀 기반 업무에서 일관된 기여 패턴을 보여왔으며, 프로젝트의 아이디어 단계부터 배포까지 전 과정을 주도한 경험이 있습니다.\n\n지속적인 학습을 통해 최신 기술 트렌드를 따라가고 있습니다.",
            "interview_questions": [
                {"question": "팀 내 코드 리뷰 문화를 어떻게 개선한 경험이 있나요?", "hint": "GitHub PR 리뷰 패턴에서 보인 적극적인 피드백 제공 경험을 서술하세요."},
                {"question": "프로젝트에서 기술적 의사결정을 주도한 사례를 말해주세요.", "hint": "아키텍처 리뷰 이메일을 바탕으로 시스템 설계 결정 과정을 설명하세요."},
                {"question": "장애 대응(포스트모템) 경험이 있나요?", "hint": "DB 장애 포스트모템 이메일을 근거로 원인 분석과 재발 방지 조치를 설명하세요."},
            ],
            "cover_letter_outline": {
                "opening": "저는 기술 협업과 프로젝트 주도를 통해 팀의 성과를 이끌어온 소프트웨어 엔지니어입니다.",
                "strengths_paragraph": "GitHub PR 리뷰와 스프린트 운영 경험을 통해 코드 품질과 팀 생산성을 높이는 역할을 담당해왔습니다.",
                "growth_paragraph": "지속적인 기술 학습과 오픈소스 기여를 통해 성장하고 있으며, 리더십 역할로 나아가고 싶습니다.",
                "closing": "이 자리를 통해 협업 역량과 기술적 깊이를 발휘할 수 있기를 기대합니다.",
            },
            "newsletter_recommendations": [
                {"name": "The Pragmatic Engineer", "topic": "소프트웨어 엔지니어링", "reason": "실무 중심의 깊이 있는 기술 인사이트", "url": "https://newsletter.pragmaticengineer.com"},
                {"name": "ByteByteGo", "topic": "시스템 설계", "reason": "대규모 시스템 설계 개념을 시각적으로 학습", "url": "https://blog.bytebytego.com"},
                {"name": "TLDR", "topic": "기술 동향", "reason": "매일 5분으로 최신 기술 트렌드 파악", "url": "https://tldr.tech"},
            ],
            "growth_message": "이메일 패턴에서 꾸준한 협업과 기술 성장 의지가 명확히 보입니다. 지금 쌓은 경험을 체계적으로 정리하면 강력한 포트폴리오가 될 것입니다.",
        }

        try:
            roles = self._coaching_roles(narrative, overall, keywords, strengths_text)
        except Exception as e:
            print(f"[coaching_roles] 실패: {e}")
            roles = _ROLES_FALLBACK

        try:
            content = self._coaching_content(narrative, keywords, strengths_text)
        except Exception as e:
            print(f"[coaching_content] 실패: {e}")
            content = _CONTENT_FALLBACK

        return {**roles, **content}

    def growth_trend_report(self, scored_emails: List[Dict]) -> Dict:
        if not scored_emails:
            return self._mock_growth_trend()

        try:
            monthly_data = {}
            for email in scored_emails:
                ts = email.get("timestamp", "")
                if not ts:
                    continue
                parts = ts.replace(" ", "T").split("-")
                if len(parts) >= 2:
                    month_key = f"{parts[0]}-{parts[1]}"
                    if month_key not in monthly_data:
                        monthly_data[month_key] = []
                    monthly_data[month_key].append(email)

            if len(monthly_data) < 2:
                return self._mock_growth_trend()

            sorted_months = sorted(monthly_data.keys())
            recent = monthly_data.get(sorted_months[-1], [])
            prev = monthly_data.get(sorted_months[-2], [])

            def category_counts(emails):
                counts = {c: 0 for c in self.categories}
                for e in emails:
                    cat = e.get("category", "Work")
                    if cat in counts:
                        counts[cat] += 1
                return counts

            recent_cats = category_counts(recent)
            prev_cats = category_counts(prev)

            total_recent = len(recent) or 1
            total_prev = len(prev) or 1

            work_ratio_recent = recent_cats.get("Work", 0) / total_recent
            project_ratio_recent = recent_cats.get("Project", 0) / total_recent
            work_ratio_prev = prev_cats.get("Work", 0) / total_prev
            project_ratio_prev = prev_cats.get("Project", 0) / total_prev

            collaboration_delta = (work_ratio_recent + project_ratio_recent) - (work_ratio_prev + project_ratio_prev)
            solo_delta = (recent_cats.get("Newsletter", 0) / total_recent) - (prev_cats.get("Newsletter", 0) / total_prev)

            avg_score_recent = sum(e.get("importance_score", 0) for e in recent) / max(1, len(recent))
            avg_score_prev = sum(e.get("importance_score", 0) for e in prev) / max(1, len(prev))
            score_delta_pct = ((avg_score_recent - avg_score_prev) / max(0.01, avg_score_prev)) * 100
            growth_pct = min(99, max(-30, int(score_delta_pct)))

            if collaboration_delta > 0.05:
                trend_direction = "rising_collaboration"
            elif solo_delta > 0.05:
                trend_direction = "rising_solo"
            else:
                trend_direction = "balanced"

            # Build insight strings without API call
            collab_recent_pct = int((work_ratio_recent + project_ratio_recent) * 100)
            collab_prev_pct = int((work_ratio_prev + project_ratio_prev) * 100)
            work_delta = recent_cats.get("Work", 0) - prev_cats.get("Work", 0)
            proj_delta = recent_cats.get("Project", 0) - prev_cats.get("Project", 0)

            if trend_direction == "rising_collaboration":
                insight = f"협업 및 프로젝트 관련 이메일이 전월 대비 증가했습니다. Work 카테고리가 {abs(work_delta)}건 {'늘었고' if work_delta >= 0 else '줄었고'}, Project 카테고리도 {abs(proj_delta)}건 {'증가하여' if proj_delta >= 0 else '감소하여'} 전반적인 업무 강도가 {'높아' if work_delta + proj_delta >= 0 else '낮아'}지고 있습니다."
                highlight = f"이번 달 협업 비율이 {collab_recent_pct}%로 전월({collab_prev_pct}%)보다 상승하여 팀 중심 역할이 강화되고 있습니다."
                recommendation = "협업 활동이 증가하는 시기에 주요 기여 내용을 바로 기록해두세요. 포트폴리오로 전환하기 가장 좋은 타이밍입니다."
            else:
                insight = f"최근 월 이메일 패턴이 전월 대비 변화했습니다. 협업 비율은 {collab_recent_pct}%로 전월 {collab_prev_pct}% 대비 {'증가' if collab_recent_pct >= collab_prev_pct else '감소'}했습니다."
                highlight = f"이번 달 이메일 총 {len(recent)}건으로 전월 {len(prev)}건과 비교해 {'증가' if len(recent) >= len(prev) else '감소'}했습니다."
                recommendation = "이메일 패턴을 주기적으로 검토하여 커리어 성장 방향을 점검해보세요."

            monthly_volumes = [
                {"month": m, "count": len(monthly_data[m])} for m in sorted_months
            ]

            return {
                "trend_direction": trend_direction,
                "growth_pct": growth_pct,
                "monthly_volumes": monthly_volumes,
                "category_breakdown": {
                    cat: {"recent": recent_cats.get(cat, 0), "prev": prev_cats.get(cat, 0)}
                    for cat in self.categories
                },
                "insight": insight,
                "recommendation": recommendation,
                "highlight": highlight,
            }
        except Exception as e:
            return self._mock_growth_trend()

    def _mock_growth_trend(self) -> Dict:
        import datetime
        today = datetime.date.today()
        # Build 6 months of monthly data
        monthly_volumes = []
        base_counts = [31, 38, 42, 45, 51, 58]
        for i in range(5, -1, -1):
            ref = today.replace(day=1)
            for _ in range(i):
                ref = (ref - datetime.timedelta(days=1)).replace(day=1)
            monthly_volumes.append({
                "month": ref.strftime("%Y-%m"),
                "count": base_counts[5 - i],
            })
        prev_count = monthly_volumes[-2]["count"]
        recent_count = monthly_volumes[-1]["count"]
        growth_pct = round((recent_count - prev_count) / max(prev_count, 1) * 100)
        return {
            "trend_direction": "rising_collaboration",
            "growth_pct": growth_pct,
            "monthly_volumes": monthly_volumes,
            "category_breakdown": {
                "Work": {"recent": 28, "prev": 18},
                "Project": {"recent": 15, "prev": 10},
                "Newsletter": {"recent": 8, "prev": 7},
                "Finance": {"recent": 3, "prev": 4},
                "Social": {"recent": 3, "prev": 2},
                "Spam": {"recent": 1, "prev": 1},
            },
            "insight": "협업 및 프로젝트 관련 이메일이 전월 대비 38% 증가했습니다. Work 카테고리가 10건 늘었고, Project 카테고리도 5건 증가하여 전반적인 업무 강도가 높아지고 있습니다.",
            "recommendation": "협업 활동이 증가하는 시기에 주요 기여 내용을 바로 기록해두세요. 포트폴리오로 전환하기 가장 좋은 타이밍입니다.",
            "highlight": "이번 달 협업 비율이 전월 대비 15%p 상승하여 팀 중심 역할이 강화되고 있습니다.",
        }
