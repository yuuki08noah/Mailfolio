<script>
  import { Mail, ArrowRight, Shield, Zap, Layout, LogIn } from 'lucide-svelte';
  import { onMount } from 'svelte';
  import Dashboard from './lib/Dashboard.svelte';
  import Portfolio from './lib/Portfolio.svelte';
  import CareerCoach from './lib/CareerCoach.svelte';
  import MainLayout from './lib/MainLayout.svelte';
  import { accessToken, user, hasGmailAccess } from './lib/auth.js';

  // 현재 페이지: 'landing' | 'dashboard' | 'portfolio' | 'career'
  let page = 'dashboard';
  let summary = null;
  let coaching = null;
  let token = null;
  let userInfo = null;
  let coachLoading = false;
  let growthTrend = null;
  let gmailAccess = false;

  accessToken.subscribe(v => token = v);
  user.subscribe(v => userInfo = v);
  hasGmailAccess.subscribe(v => gmailAccess = v);

  onMount(async () => {
    // Pre-load cached analysis so sidebar nav to Portfolio/Coach works immediately
    try {
      const statusRes = await fetch('http://localhost:8000/analyze/status');
      if (statusRes.ok) {
        const statusData = await statusRes.json();
        if (statusData.status === 'completed' && statusData.summary) {
          summary = statusData.summary;
        }
      }
    } catch (_) {}
    try {
      const trendRes = await fetch('http://localhost:8000/growth/trend');
      if (trendRes.ok) growthTrend = await trendRes.json();
    } catch (_) {}

    // OAuth 콜백 후 토큰이 있으면 유저 정보 조회
    if (token) {
      try {
        const res = await fetch(`http://localhost:8000/auth/me?access_token=${token}`);
        if (res.ok) {
          const info = await res.json();
          user.set(info);
          userInfo = info;
        }
      } catch (_) {}
    }
  });

  function goGoogleLogin() {
    window.location.href = 'http://localhost:8000/auth/google';
  }

  function startAnalysis() {
    page = 'dashboard';
  }

  async function gotoCoach() {
    coachLoading = true;
    page = 'career';
    try {
      const res = await fetch('http://localhost:8000/career/coaching');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      // Merge summary data for richer coaching view
      coaching = { ...data, _summary: summary };
    } catch (e) {
      coaching = null;
      console.error('career/coaching 실패:', e);
    }
    coachLoading = false;
  }

  function changePage(newPage) {
    if (newPage === 'career') {
      gotoCoach();
    } else {
      page = newPage;
    }
  }
</script>

{#if page === 'landing'}
<!-- ─── Landing Page ─── -->
<main class="lp-root">

  <!-- NAV -->
  <nav class="lp-nav">
    <div class="lp-logo">
      <div class="lp-logo-mark"><Mail size={14} /></div>
      <span class="lp-logo-text">Mailfolio</span>
    </div>
    <div class="lp-nav-right">
      {#if userInfo}
        <div class="lp-user">
          {#if userInfo.picture}<img src={userInfo.picture} alt="profile" class="lp-avatar" />{/if}
          <span>{userInfo.name}</span>
        </div>
        <button on:click={startAnalysis} class="lp-nav-cta">대시보드 열기</button>
      {:else}
        <button on:click={goGoogleLogin} class="lp-nav-login">
          <LogIn size={13} /> 로그인
        </button>
        <button on:click={goGoogleLogin} class="lp-nav-cta">무료로 시작하기</button>
      {/if}
    </div>
  </nav>

  <!-- HERO -->
  <section class="lp-hero">
    <div class="lp-hero-inner">

      <div class="lp-badge">
        <span class="lp-badge-dot"></span>
        Groq AI 기반 · 본문 미수집 · 무료
      </div>

      <h1 class="lp-headline">
        가장 오래된 이메일이<br>당신을 설명합니다
      </h1>

      <p class="lp-subtitle">
        Gmail의 제목과 헤더를 읽어 관심사·협업·성장 신호를 추출합니다.<br>
        본문은 수집하지 않고, 중요한 흐름만 포트폴리오로 정리합니다.
      </p>

      {#if userInfo && !gmailAccess}
        <div class="lp-warning">
          <span>⚠️</span>
          <span>Gmail 접근 권한이 없습니다.</span>
          <button on:click={goGoogleLogin} class="lp-warning-link">권한 재허용 →</button>
        </div>
      {/if}

      <div class="lp-ctas">
        {#if userInfo}
          <button on:click={startAnalysis} class="lp-btn-primary">
            {gmailAccess ? '분석 시작하기' : '샘플로 분석하기'} <ArrowRight size={14} />
          </button>
        {:else}
          <button on:click={goGoogleLogin} class="lp-btn-primary">
            Google OAuth로 시작하기 <ArrowRight size={14} />
          </button>
          <button on:click={startAnalysis} class="lp-btn-ghost">먼저 둘러보기</button>
        {/if}
      </div>
      <p class="lp-fine-print">신용카드 불필요 · 언제든 연결 해제 가능 · 오픈소스</p>

      <!-- Product Preview -->
      <div class="lp-preview">
        <div class="lp-preview-chrome">
          <div class="lp-chrome-bar">
            <div class="lp-chrome-dots"><span></span><span></span><span></span></div>
            <div class="lp-chrome-url">mailfolio.app/dashboard</div>
          </div>
          <div class="lp-preview-body">
            <div class="lp-prev-sidebar">
              <div class="lp-prev-nav-item active">
                <div class="lp-prev-nav-dot"></div>대시보드
              </div>
              <div class="lp-prev-nav-item">
                <div class="lp-prev-nav-dot"></div>포트폴리오
              </div>
              <div class="lp-prev-nav-item">
                <div class="lp-prev-nav-dot"></div>커리어 코치
              </div>
            </div>
            <div class="lp-prev-content">
              <div class="lp-prev-score-card">
                <div class="lp-prev-score-label">포트폴리오 점수</div>
                <div class="lp-prev-score-num">87<span>/100</span></div>
                <div class="lp-prev-score-bar"><div class="lp-prev-score-fill" style="width:87%"></div></div>
              </div>
              <div class="lp-prev-signals">
                <div class="lp-prev-sig">
                  <span>기술적인 깊이</span>
                  <div class="lp-prev-sig-track"><div class="lp-prev-sig-fill" style="width:92%"></div></div>
                  <span class="lp-prev-sig-val">92</span>
                </div>
                <div class="lp-prev-sig">
                  <span>협업 능력</span>
                  <div class="lp-prev-sig-track"><div class="lp-prev-sig-fill" style="width:87%"></div></div>
                  <span class="lp-prev-sig-val">87</span>
                </div>
                <div class="lp-prev-sig">
                  <span>프로젝트 관리</span>
                  <div class="lp-prev-sig-track"><div class="lp-prev-sig-fill" style="width:74%"></div></div>
                  <span class="lp-prev-sig-val">74</span>
                </div>
              </div>
              <div class="lp-prev-tags">
                <span>백엔드 개발</span>
                <span>오픈소스 기여</span>
                <span>AI 프로젝트</span>
                <span>팀 리더십</span>
              </div>
            </div>
          </div>
        </div>
      </div>

    </div>
  </section>

  <!-- DIVIDER LOGOS -->
  <div class="lp-trust-bar">
    <span>Gmail</span>
    <span class="lp-trust-dot">·</span>
    <span>Groq AI</span>
    <span class="lp-trust-dot">·</span>
    <span>Chrome Extension</span>
    <span class="lp-trust-dot">·</span>
    <span>Python FastAPI</span>
    <span class="lp-trust-dot">·</span>
    <span>Svelte</span>
  </div>

  <!-- HOW IT WORKS -->
  <section class="lp-steps">
    <div class="lp-section-inner">
      <div class="lp-section-header">
        <p class="lp-section-tag">작동 방식</p>
        <h2 class="lp-section-title">3단계로, 30초 안에</h2>
        <p class="lp-section-sub">복잡한 설정 없이 Google 계정만 있으면 바로 시작할 수 있습니다.</p>
      </div>
      <div class="lp-steps-grid">
        <div class="lp-step">
          <div class="lp-step-header">
            <div class="lp-step-num">01</div>
            <div class="lp-step-icon-wrap lp-icon-blue"><Layout size={16} /></div>
          </div>
          <h3>Google 연결</h3>
          <p>OAuth로 Gmail에 연결합니다. 제목과 헤더만 읽고, 본문은 수집하지 않습니다.</p>
        </div>
        <div class="lp-step">
          <div class="lp-step-header">
            <div class="lp-step-num">02</div>
            <div class="lp-step-icon-wrap lp-icon-amber"><Zap size={16} /></div>
          </div>
          <h3>Groq AI 분석</h3>
          <p>고속 추론 모델이 5단계 파이프라인으로 관심사·협업·성장 신호를 추출합니다.</p>
        </div>
        <div class="lp-step">
          <div class="lp-step-header">
            <div class="lp-step-num">03</div>
            <div class="lp-step-icon-wrap lp-icon-green"><Shield size={16} /></div>
          </div>
          <h3>포트폴리오 완성</h3>
          <p>즉시 공유 가능한 포트폴리오가 생성되고, Gmail을 읽을 때마다 자동 갱신됩니다.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- FEATURES -->
  <section class="lp-features">
    <div class="lp-section-inner">
      <div class="lp-section-header">
        <p class="lp-section-tag">주요 기능</p>
        <h2 class="lp-section-title">이메일 분석의 새로운 기준</h2>
      </div>
      <div class="lp-feat-grid">
        <div class="lp-feat-card lp-feat-wide">
          <div class="lp-feat-icon-wrap lp-fi-slate"><Mail size={18} /></div>
          <h3>민감 본문 미수집</h3>
          <p>제목·발신자·헤더만 분석합니다. 민감한 본문 내용은 절대 서버로 전송되지 않습니다. 개인정보 보호를 설계 단계부터 고려했습니다.</p>
          <div class="lp-feat-badge">Privacy First</div>
        </div>
        <div class="lp-feat-card">
          <div class="lp-feat-icon-wrap lp-fi-amber"><Zap size={18} /></div>
          <h3>5단계 AI 파이프라인</h3>
          <p>관심사 → 협업 → 성장 신호 → SWOT → 로드맵 순서로 체계적으로 분석합니다.</p>
        </div>
        <div class="lp-feat-card">
          <div class="lp-feat-icon-wrap lp-fi-blue"><Layout size={18} /></div>
          <h3>크롬 확장 실시간 연동</h3>
          <p>Gmail 안에서 탭 이동 없이 신호를 확인하고 포트폴리오를 실시간으로 갱신합니다.</p>
        </div>
        <div class="lp-feat-card">
          <div class="lp-feat-icon-wrap lp-fi-green"><Shield size={18} /></div>
          <h3>완전한 데이터 통제권</h3>
          <p>명시적 동의 없이는 아무것도 저장되지 않습니다. 언제든 연결을 해제할 수 있습니다.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- CTA SECTION -->
  <section class="lp-cta-section">
    <div class="lp-cta-inner">
      <div class="lp-cta-badge">지금 바로 무료로</div>
      <h2>이메일이 쌓아온<br>당신의 흐름을 확인하세요</h2>
      <p>Google 계정 하나로 30초 안에 시작할 수 있습니다.</p>
      {#if userInfo}
        <button on:click={startAnalysis} class="lp-btn-primary lp-btn-lg">
          {gmailAccess ? '분석 시작하기' : '샘플로 분석하기'} <ArrowRight size={15} />
        </button>
      {:else}
        <div class="lp-cta-btns">
          <button on:click={goGoogleLogin} class="lp-btn-primary lp-btn-lg">
            Google OAuth로 시작하기 <ArrowRight size={15} />
          </button>
          <button on:click={startAnalysis} class="lp-btn-ghost lp-btn-lg">먼저 둘러보기</button>
        </div>
      {/if}
      <p class="lp-cta-fine">신용카드 불필요 · 언제든 연결 해제 가능</p>
    </div>
  </section>

  <!-- FOOTER -->
  <footer class="lp-footer">
    <div class="lp-footer-inner">
      <div class="lp-footer-brand">
        <div class="lp-footer-logo"><Mail size={12} /></div>
        Mailfolio
      </div>
      <div class="lp-footer-links">
        <span>개인정보 처리방침</span>
        <span>이용약관</span>
        <span>GitHub</span>
      </div>
      <p class="lp-footer-copy">© 2026 Mailfolio. All rights reserved.</p>
    </div>
  </footer>

</main>

<style>
  /* ── Base ── */
  .lp-root {
    min-height: 100vh;
    background: #ffffff;
    font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, system-ui, sans-serif;
    color: #191919;
    overflow-x: hidden;
  }

  /* ── Nav ── */
  .lp-nav {
    position: fixed; top: 0; left: 0; right: 0; z-index: 100;
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 40px; height: 56px;
    background: rgba(255,255,255,0.92);
    backdrop-filter: blur(12px);
    border-bottom: 1px solid #e9e9e7;
  }
  .lp-logo { display: flex; align-items: center; gap: 9px; }
  .lp-logo-mark {
    width: 28px; height: 28px; background: #191919; border-radius: 7px;
    display: flex; align-items: center; justify-content: center; color: #fff;
  }
  .lp-logo-text { font-size: 15px; font-weight: 700; letter-spacing: -0.03em; }
  .lp-nav-right { display: flex; align-items: center; gap: 8px; }
  .lp-user { display: flex; align-items: center; gap: 8px; font-size: 13px; font-weight: 500; color: #6b6b6b; margin-right: 4px; }
  .lp-avatar { width: 26px; height: 26px; border-radius: 50%; }
  .lp-nav-login {
    display: flex; align-items: center; gap: 5px;
    background: none; border: none; font-size: 13px; font-weight: 500;
    color: #6b6b6b; cursor: pointer; transition: color .15s; font-family: inherit;
    padding: 6px 10px; border-radius: 6px;
  }
  .lp-nav-login:hover { color: #191919; background: #f7f7f5; }
  .lp-nav-cta {
    background: #191919; color: #fff; border: none; border-radius: 7px;
    padding: 7px 14px; font-size: 13px; font-weight: 600; cursor: pointer;
    font-family: inherit; transition: background .15s;
  }
  .lp-nav-cta:hover { background: #333; }

  /* ── Hero ── */
  .lp-hero {
    padding-top: 56px; background: #ffffff;
  }
  .lp-hero-inner {
    max-width: 800px; margin: 0 auto; padding: 96px 40px 72px;
    display: flex; flex-direction: column; align-items: center; text-align: center;
  }

  /* Badge */
  .lp-badge {
    display: inline-flex; align-items: center; gap: 7px;
    background: #f7f7f5; border: 1px solid #e9e9e7; border-radius: 100px;
    padding: 5px 13px; font-size: 12px; font-weight: 500; color: #6b6b6b;
    margin-bottom: 28px; animation: lp-up .5s ease both;
  }
  .lp-badge-dot {
    width: 6px; height: 6px; border-radius: 50%; background: #22c55e;
    animation: lp-pulse 2.4s ease infinite;
  }

  /* Headline */
  .lp-headline {
    font-size: clamp(42px, 6.5vw, 72px); font-weight: 800;
    line-height: 1.08; letter-spacing: -.04em; margin: 0 0 24px;
    color: #191919; animation: lp-up .5s .06s ease both;
  }

  .lp-subtitle {
    font-size: 17px; line-height: 1.65; color: #6b6b6b;
    margin: 0 0 36px; max-width: 560px;
    animation: lp-up .5s .12s ease both;
  }

  /* Warning */
  .lp-warning {
    display: inline-flex; align-items: center; gap: 8px;
    background: #fffbeb; border: 1px solid #fcd34d;
    border-radius: 8px; padding: 10px 14px; font-size: 13px;
    color: #92400e; margin-bottom: 20px;
  }
  .lp-warning-link {
    background: none; border: none; color: #92400e; font-weight: 700;
    text-decoration: underline; cursor: pointer; font-family: inherit; font-size: 13px;
  }

  /* CTAs */
  .lp-ctas {
    display: flex; gap: 10px; align-items: center;
    animation: lp-up .5s .18s ease both; margin-bottom: 14px;
  }
  .lp-btn-primary {
    display: inline-flex; align-items: center; gap: 6px;
    background: #191919; color: #fff; padding: 11px 22px;
    border-radius: 8px; font-size: 14px; font-weight: 600;
    letter-spacing: -.01em; border: none; cursor: pointer;
    transition: all .15s; font-family: inherit;
  }
  .lp-btn-primary:hover { background: #333; transform: translateY(-1px); box-shadow: 0 4px 12px rgba(0,0,0,0.15); }
  .lp-btn-ghost {
    display: inline-flex; align-items: center; gap: 6px;
    background: #fff; color: #6b6b6b; padding: 11px 20px;
    border-radius: 8px; font-size: 14px; font-weight: 600;
    border: 1px solid #e9e9e7; cursor: pointer; transition: all .15s; font-family: inherit;
  }
  .lp-btn-ghost:hover { color: #191919; border-color: #c9c9c7; background: #f7f7f5; }
  .lp-btn-lg { padding: 13px 26px; font-size: 15px; }
  .lp-fine-print {
    font-size: 12px; color: #b5b5b3; animation: lp-up .5s .24s ease both;
  }

  /* Product Preview */
  .lp-preview {
    width: 100%; max-width: 740px; margin-top: 56px;
    animation: lp-up .5s .28s ease both;
  }
  .lp-preview-chrome {
    border: 1px solid #e9e9e7; border-radius: 12px; overflow: hidden;
    box-shadow: 0 4px 24px rgba(0,0,0,.08), 0 1px 4px rgba(0,0,0,.04);
  }
  .lp-chrome-bar {
    background: #f7f7f5; border-bottom: 1px solid #e9e9e7;
    display: flex; align-items: center; gap: 12px; padding: 10px 16px;
  }
  .lp-chrome-dots { display: flex; gap: 5px; }
  .lp-chrome-dots span {
    width: 10px; height: 10px; border-radius: 50%; background: #e0e0de;
  }
  .lp-chrome-url {
    flex: 1; background: #ededeb; border-radius: 5px; padding: 4px 12px;
    font-size: 11px; color: #9b9b9b; text-align: center;
    font-family: 'IBM Plex Mono', monospace;
  }
  .lp-preview-body {
    background: #fff; display: grid; grid-template-columns: 160px 1fr; min-height: 240px;
  }
  .lp-prev-sidebar {
    background: #fafaf8; border-right: 1px solid #e9e9e7;
    padding: 20px 12px; display: flex; flex-direction: column; gap: 2px;
  }
  .lp-prev-nav-item {
    display: flex; align-items: center; gap: 8px;
    padding: 7px 10px; border-radius: 6px; font-size: 12px; font-weight: 500;
    color: #9b9b9b; cursor: default;
  }
  .lp-prev-nav-item.active { background: #efefed; color: #191919; font-weight: 600; }
  .lp-prev-nav-dot {
    width: 5px; height: 5px; border-radius: 50%; background: currentColor; opacity: 0.4;
  }
  .lp-prev-content { padding: 20px 24px; display: flex; flex-direction: column; gap: 16px; }
  .lp-prev-score-card {
    background: #f7f7f5; border: 1px solid #e9e9e7; border-radius: 8px; padding: 16px 18px;
  }
  .lp-prev-score-label { font-size: 11px; color: #9b9b9b; margin-bottom: 6px; }
  .lp-prev-score-num {
    font-size: 32px; font-weight: 800; letter-spacing: -.04em; color: #191919; line-height: 1;
  }
  .lp-prev-score-num span { font-size: 14px; color: #9b9b9b; font-weight: 500; margin-left: 2px; }
  .lp-prev-score-bar {
    height: 3px; background: #e9e9e7; border-radius: 2px; margin-top: 10px; overflow: hidden;
  }
  .lp-prev-score-fill { height: 100%; background: #191919; border-radius: 2px; }
  .lp-prev-signals { display: flex; flex-direction: column; gap: 10px; }
  .lp-prev-sig {
    display: flex; align-items: center; gap: 10px; font-size: 11px; color: #6b6b6b;
  }
  .lp-prev-sig span:first-child { width: 76px; flex-shrink: 0; text-align: left; }
  .lp-prev-sig-track { flex: 1; height: 3px; background: #e9e9e7; border-radius: 2px; overflow: hidden; }
  .lp-prev-sig-fill { height: 100%; background: #191919; border-radius: 2px; }
  .lp-prev-sig-val { font-size: 11px; color: #9b9b9b; width: 20px; text-align: right; }
  .lp-prev-tags { display: flex; flex-wrap: wrap; gap: 5px; }
  .lp-prev-tags span {
    font-size: 11px; font-weight: 500; color: #6b6b6b;
    background: #f7f7f5; border: 1px solid #e9e9e7;
    border-radius: 100px; padding: 3px 10px;
  }

  /* Trust Bar */
  .lp-trust-bar {
    display: flex; align-items: center; justify-content: center; flex-wrap: wrap; gap: 16px;
    padding: 20px 40px; border-top: 1px solid #e9e9e7; border-bottom: 1px solid #e9e9e7;
    background: #fafaf8;
  }
  .lp-trust-bar span { font-size: 12px; font-weight: 500; color: #b5b5b3; }
  .lp-trust-dot { color: #d9d9d7 !important; }

  /* ── Section Commons ── */
  .lp-section-inner { max-width: 1120px; margin: 0 auto; padding: 0 40px; }
  .lp-section-header { text-align: center; margin-bottom: 56px; }
  .lp-section-tag {
    display: inline-block; font-size: 11px; font-weight: 600; letter-spacing: .1em;
    text-transform: uppercase; color: #9b9b9b; margin-bottom: 12px;
  }
  .lp-section-title {
    font-size: clamp(28px, 4vw, 40px); font-weight: 800;
    letter-spacing: -.035em; margin: 0 0 12px; color: #191919;
  }
  .lp-section-sub { font-size: 15px; color: #6b6b6b; margin: 0; line-height: 1.6; }

  /* ── Steps ── */
  .lp-steps { padding: 96px 0; background: #ffffff; border-top: 1px solid #e9e9e7; }
  .lp-steps-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
  .lp-step {
    background: #fafaf8; border: 1px solid #e9e9e7; border-radius: 12px;
    padding: 28px 28px 32px; transition: box-shadow .2s, transform .2s;
  }
  .lp-step:hover { box-shadow: 0 4px 16px rgba(0,0,0,.07); transform: translateY(-2px); }
  .lp-step-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; }
  .lp-step-num {
    font-size: 12px; font-weight: 700; color: #b5b5b3; letter-spacing: .05em;
    font-family: 'IBM Plex Mono', monospace;
  }
  .lp-step-icon-wrap {
    width: 32px; height: 32px; border-radius: 8px;
    display: flex; align-items: center; justify-content: center;
  }
  .lp-icon-blue { background: #eff6ff; color: #3b82f6; }
  .lp-icon-amber { background: #fffbeb; color: #f59e0b; }
  .lp-icon-green { background: #f0fdf4; color: #22c55e; }
  .lp-step h3 { font-size: 16px; font-weight: 700; letter-spacing: -.02em; margin: 0 0 10px; color: #191919; }
  .lp-step p  { font-size: 13px; color: #6b6b6b; line-height: 1.65; margin: 0; }

  /* ── Features ── */
  .lp-features { padding: 96px 0; background: #fafaf8; border-top: 1px solid #e9e9e7; }
  .lp-feat-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  .lp-feat-card {
    background: #fff; border: 1px solid #e9e9e7; border-radius: 12px;
    padding: 28px 28px 32px; position: relative; overflow: hidden;
    transition: box-shadow .2s;
  }
  .lp-feat-card:hover { box-shadow: 0 4px 16px rgba(0,0,0,.07); }
  .lp-feat-wide { grid-column: span 2; display: grid; grid-template-columns: 1fr auto; grid-template-rows: auto auto; column-gap: 40px; }
  .lp-feat-wide h3 { font-size: 20px; }
  .lp-feat-wide p { grid-column: 1; }
  .lp-feat-icon-wrap {
    width: 40px; height: 40px; border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    margin-bottom: 20px; grid-column: 1;
  }
  .lp-fi-slate { background: #f1f5f9; color: #475569; }
  .lp-fi-amber { background: #fffbeb; color: #f59e0b; }
  .lp-fi-blue  { background: #eff6ff; color: #3b82f6; }
  .lp-fi-green { background: #f0fdf4; color: #22c55e; }
  .lp-feat-badge {
    align-self: start; justify-self: end;
    font-size: 11px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase;
    background: #f0fdf4; color: #16a34a; border: 1px solid #bbf7d0;
    padding: 4px 10px; border-radius: 100px;
  }
  .lp-feat-card h3 { font-size: 16px; font-weight: 700; letter-spacing: -.02em; margin: 0 0 10px; color: #191919; }
  .lp-feat-card p  { font-size: 13px; color: #6b6b6b; line-height: 1.65; margin: 0; }

  /* ── CTA Section ── */
  .lp-cta-section {
    padding: 96px 0; background: #191919; color: #fff; text-align: center;
    border-top: 1px solid #e9e9e7;
  }
  .lp-cta-inner { max-width: 600px; margin: 0 auto; padding: 0 40px; }
  .lp-cta-badge {
    display: inline-block; background: rgba(255,255,255,.1); color: rgba(255,255,255,.7);
    border: 1px solid rgba(255,255,255,.15); border-radius: 100px;
    font-size: 12px; font-weight: 500; padding: 5px 13px; margin-bottom: 24px;
  }
  .lp-cta-section h2 {
    font-size: clamp(28px, 4.5vw, 44px); font-weight: 800;
    letter-spacing: -.04em; line-height: 1.1; margin: 0 0 16px;
  }
  .lp-cta-section p { font-size: 15px; color: rgba(255,255,255,.5); margin: 0 0 36px; }
  .lp-cta-btns { display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; }
  .lp-cta-section .lp-btn-primary {
    background: #fff; color: #191919;
  }
  .lp-cta-section .lp-btn-primary:hover { background: #f0f0f0; }
  .lp-cta-section .lp-btn-ghost {
    background: transparent; color: rgba(255,255,255,.6); border-color: rgba(255,255,255,.2);
  }
  .lp-cta-section .lp-btn-ghost:hover { color: #fff; border-color: rgba(255,255,255,.4); background: transparent; }
  .lp-cta-fine { font-size: 12px; color: rgba(255,255,255,.3); margin-top: 16px !important; }

  /* ── Footer ── */
  .lp-footer { background: #191919; border-top: 1px solid rgba(255,255,255,.06); padding: 32px 0; }
  .lp-footer-inner {
    max-width: 1120px; margin: 0 auto; padding: 0 40px;
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px;
  }
  .lp-footer-brand {
    display: flex; align-items: center; gap: 8px;
    font-size: 14px; font-weight: 700; color: rgba(255,255,255,.6);
  }
  .lp-footer-logo {
    width: 24px; height: 24px; background: rgba(255,255,255,.1); border-radius: 6px;
    display: flex; align-items: center; justify-content: center; color: rgba(255,255,255,.6);
  }
  .lp-footer-links {
    display: flex; gap: 24px; font-size: 13px; color: rgba(255,255,255,.3);
  }
  .lp-footer-links span { cursor: pointer; transition: color .15s; }
  .lp-footer-links span:hover { color: rgba(255,255,255,.6); }
  .lp-footer-copy { font-size: 12px; color: rgba(255,255,255,.25); margin: 0; }

  /* ── Keyframes ── */
  @keyframes lp-up {
    from { opacity: 0; transform: translateY(14px); }
    to   { opacity: 1; transform: translateY(0);    }
  }
  @keyframes lp-pulse {
    0%,100% { opacity: .4; }
    50%      { opacity: 1;  }
  }

  /* ── Responsive ── */
  @media (max-width: 900px) {
    .lp-nav { padding: 0 20px; }
    .lp-hero-inner { padding: 72px 20px 48px; }
    .lp-section-inner { padding: 0 20px; }
    .lp-steps-grid { grid-template-columns: 1fr; }
    .lp-feat-grid { grid-template-columns: 1fr; }
    .lp-feat-wide { grid-column: span 1; grid-template-columns: 1fr; }
    .lp-feat-badge { justify-self: start; }
    .lp-preview-body { grid-template-columns: 1fr; }
    .lp-prev-sidebar { display: none; }
    .lp-footer-inner { flex-direction: column; align-items: flex-start; gap: 16px; }
    .lp-trust-bar { gap: 10px; padding: 16px 20px; }
    .lp-cta-inner { padding: 0 20px; }
  }
</style>

{:else}
  <!-- Main App Layout (after login/start) -->
  <MainLayout {page} {userInfo} {changePage}>
    {#if page === 'dashboard'}
      <Dashboard
        onBack={() => changePage('landing')}
        onPortfolio={(s, gt) => { summary = s; growthTrend = gt; changePage('portfolio'); }}
        onCoach={() => changePage('career')}
        accessToken={token}
      />
    {:else if page === 'portfolio'}
      <Portfolio
        {summary}
        {growthTrend}
        onBack={() => changePage('dashboard')}
      />
    {:else if page === 'career'}
      {#if coachLoading}
        <div class="h-full flex items-center justify-center">
          <div class="text-center">
            <Mail class="w-12 h-12 mx-auto animate-pulse mb-4" />
            <p class="text-gray-500">AI 커리어 코칭 생성 중...</p>
          </div>
        </div>
      {:else if coaching}
        <CareerCoach {coaching} onBack={() => changePage('dashboard')} />
      {:else}
        <div class="h-full flex items-center justify-center">
          <div class="text-center">
            <p class="text-red-500 mb-4">코칭 데이터를 불러오지 못했습니다.</p>
            <button on:click={() => changePage('dashboard')} class="bg-black text-white px-4 py-2 rounded-lg text-[14px]">돌아가기</button>
          </div>
        </div>
      {/if}
    {/if}
  </MainLayout>
{/if}
