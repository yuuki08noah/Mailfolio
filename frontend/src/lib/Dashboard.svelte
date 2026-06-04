<script>
  import { Mail, ArrowRight, ChevronDown, ChevronUp, TrendingUp, TrendingDown, Minus, BarChart2, Search, X, RefreshCw, Zap } from 'lucide-svelte';
  import { onMount } from 'svelte';
  import DonutChart from './DonutChart.svelte';
  import RadarChart from './RadarChart.svelte';

  export let onBack;
  export let onPortfolio;
  export let onCoach;
  export let accessToken = null;

  let status = 'analyzing';
  let stageText = '이메일 목록 불러오는 중...';
  let progress = 0;
  let summary = null;
  let topEmails = [];
  let allEmails = [];
  let error = null;
  let growthTrend = null;
  let expandedEmail = null;
  let selectedCategory = null;
  let emailSearchQuery = '';

  const categoryDonutColors = {
    Work: '#111827', Project: '#6d28d9', Newsletter: '#059669',
    Finance: '#d97706', Social: '#db2777', Spam: '#9ca3af',
  };
  const categoryKoFull = {
    Work: '업무', Project: '프로젝트', Newsletter: '뉴스레터',
    Finance: '금융', Social: '소셜', Spam: '스팸',
  };

  // 시간대별 히트맵 데이터 생성 (0~23h, 카테고리별)
  function buildHeatmap(emails) {
    const hours = Array.from({ length: 24 }, () => ({ Work: 0, Project: 0, Newsletter: 0, Finance: 0, Social: 0, Spam: 0, total: 0 }));
    for (const e of emails) {
      const ts = e.timestamp || '';
      const match = ts.match(/(\d{2}):(\d{2})/);
      if (!match) continue;
      const h = parseInt(match[1], 10);
      const cat = e.category || 'Work';
      if (hours[h][cat] !== undefined) hours[h][cat]++;
      hours[h].total++;
    }
    return hours;
  }

  function heatmapColor(count, max) {
    if (!max || count === 0) return '#f3f4f6';
    const intensity = count / max;
    if (intensity > 0.7) return '#111827';
    if (intensity > 0.4) return '#6b7280';
    if (intensity > 0.1) return '#d1d5db';
    return '#f3f4f6';
  }

  $: categoryDonutData = (() => {
    const counts = {};
    for (const e of allEmails) {
      const c = e.category || 'Work';
      counts[c] = (counts[c] || 0) + 1;
    }
    return Object.entries(counts)
      .filter(([, v]) => v > 0)
      .map(([k, v]) => ({ label: categoryKoFull[k] || k, value: v, color: categoryDonutColors[k] || '#9ca3af' }))
      .sort((a, b) => b.value - a.value);
  })();

  $: heatmapData = buildHeatmap(allEmails);
  $: heatmapMax = Math.max(...heatmapData.map(h => h.total), 1);

  $: careerTimeline = summary?.career_timeline || [];
  $: keywordWeights = summary?.keyword_weights || {};

  const DOW_LABELS = ['일', '월', '화', '수', '목', '금', '토'];

  function buildDowData(emails) {
    const counts = [0, 0, 0, 0, 0, 0, 0];
    for (const e of emails) {
      const ts = e.timestamp || '';
      const dateMatch = ts.match(/(\d{4})-(\d{2})-(\d{2})/);
      if (!dateMatch) continue;
      const [, y, m, d] = dateMatch;
      const dow = new Date(`${y}-${m}-${d}`).getDay();
      if (!isNaN(dow)) counts[dow]++;
    }
    return counts;
  }

  $: dowData = buildDowData(allEmails);
  $: dowMax = Math.max(...dowData, 1);

  function buildActivityCalendar(emails) {
    const counts = {};
    for (const e of emails) {
      const ts = e.timestamp || '';
      const dateMatch = ts.match(/(\d{4}-\d{2}-\d{2})/);
      if (dateMatch) counts[dateMatch[1]] = (counts[dateMatch[1]] || 0) + 1;
    }
    // Build last 52 weeks (364 days)
    const today = new Date();
    const weeks = [];
    let weekStart = new Date(today);
    weekStart.setDate(weekStart.getDate() - weekStart.getDay()); // Sunday
    weekStart.setDate(weekStart.getDate() - 51 * 7); // Go back 51 weeks
    for (let w = 0; w < 52; w++) {
      const days = [];
      for (let d = 0; d < 7; d++) {
        const date = new Date(weekStart);
        date.setDate(weekStart.getDate() + d);
        const key = date.toISOString().split('T')[0];
        days.push({ date: key, count: counts[key] || 0 });
      }
      weeks.push(days);
      weekStart.setDate(weekStart.getDate() + 7);
    }
    return weeks;
  }

  function calendarColor(count, max) {
    if (!count) return '#f3f4f6';
    const pct = count / max;
    if (pct > 0.75) return '#111827';
    if (pct > 0.5) return '#374151';
    if (pct > 0.25) return '#6b7280';
    return '#d1d5db';
  }

  $: activityCalendar = buildActivityCalendar(allEmails);
  $: calMax = Math.max(...activityCalendar.flatMap(w => w.map(d => d.count)), 1);

  $: importanceHistogram = (() => {
    const bins = [0, 0, 0, 0, 0]; // [0-0.2), [0.2-0.4), [0.4-0.6), [0.6-0.8), [0.8-1.0]
    for (const e of allEmails) {
      const s = e.importance_score || 0;
      const idx = Math.min(4, Math.floor(s / 0.2));
      bins[idx]++;
    }
    return bins;
  })();
  $: histMax = Math.max(...importanceHistogram, 1);

  $: topSenders = (() => {
    const counts = {};
    for (const e of allEmails) {
      const s = e.sender || '(unknown)';
      counts[s] = (counts[s] || 0) + 1;
    }
    return Object.entries(counts)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 6)
      .map(([sender, count]) => ({ sender, count }));
  })();
  $: topSenderMax = topSenders.length ? topSenders[0].count : 1;

  const stages = [
    { at: 10, text: '이메일 제목 수집 중... (Prompt 1/5)' },
    { at: 28, text: 'Groq AI: 카테고리와 중요도 분류 중... (Prompt 1/5)' },
    { at: 45, text: 'Groq AI: 핵심 역량 및 포트폴리오 점수 분석 중... (Prompt 2/5)' },
    { at: 62, text: 'Groq AI: 포트폴리오 섹션 및 타임라인 생성 중... (Prompt 3/5)' },
    { at: 78, text: 'Groq AI: 직무 추천 및 스킬갭 분석 중... (Prompt 4/5)' },
    { at: 90, text: 'Groq AI: GitHub README · LinkedIn · 자기소개서 생성 중... (Prompt 5/5)' },
    { at: 97, text: '성장 트렌드 통계 계산 중...' },
  ];

  const categoryColors = {
    Work: 'bg-blue-100 text-blue-700',
    Project: 'bg-violet-100 text-violet-700',
    Newsletter: 'bg-green-100 text-green-700',
    Finance: 'bg-yellow-100 text-yellow-700',
    Social: 'bg-pink-100 text-pink-700',
    Spam: 'bg-gray-100 text-gray-500',
  };

  const categoryKo = {
    Work: '업무', Project: '프로젝트', Newsletter: '뉴스레터',
    Finance: '금융', Social: '소셜', Spam: '스팸',
  };

  async function loadResults() {
    const emailRes = await fetch('http://localhost:8000/analyze/emails');
    allEmails = await emailRes.json();
    const important = allEmails.filter(e => (e.importance_score || 0) >= 0.4);
    topEmails = important.length > 0 ? important.slice(0, 30) : allEmails.slice(0, 20);
    try {
      const trendRes = await fetch('http://localhost:8000/growth/trend');
      if (trendRes.ok) growthTrend = await trendRes.json();
    } catch (_) {}
  }

  async function runAnalysis() {
    status = 'analyzing';
    progress = 0;
    stageText = '이메일 목록 불러오는 중...';
    expandedEmail = null;
    selectedCategory = null;
    emailSearchQuery = '';

    // Progress speed: faster at start, slows near 90% to avoid looking stuck
    let pInterval = setInterval(() => {
      if (progress < 70) {
        progress += 1.2;
      } else if (progress < 88) {
        progress += 0.4;
      } else if (progress < 95) {
        progress += 0.08;  // very slow near end — avoids "stuck at 93%" feel
      }
      const stage = stages.filter(s => s.at <= progress).pop();
      if (stage) stageText = stage.text;
    }, 300);

    try {
      const url = accessToken
        ? `http://localhost:8000/analyze/start?access_token=${accessToken}`
        : 'http://localhost:8000/analyze/start';

      const res = await fetch(url, { method: 'POST' });
      if (!res.ok) throw new Error(`서버 오류 ${res.status}`);
      const data = await res.json();
      summary = data.summary;

      await loadResults();

      clearInterval(pInterval);
      progress = 100;
      stageText = '분석 완료!';
      status = 'completed';
    } catch (e) {
      clearInterval(pInterval);
      error = e.message;
      status = 'error';
    }
  }

  onMount(async () => {
    // Use cached results if available — don't re-analyze on every page visit
    try {
      const res = await fetch('http://localhost:8000/analyze/status');
      if (res.ok) {
        const data = await res.json();
        if (data.status === 'completed' && data.summary) {
          summary = data.summary;
          await loadResults();
          progress = 100;
          status = 'completed';
          return;
        }
      }
    } catch (_) {}
    // No cached results → run fresh analysis
    await runAnalysis();
  });

  function toggleEmail(idx) {
    expandedEmail = expandedEmail === idx ? null : idx;
  }

  $: filteredEmails = topEmails.filter(e => {
    const catMatch = !selectedCategory || e.category === selectedCategory;
    const q = emailSearchQuery.trim().toLowerCase();
    const searchMatch = !q || e.subject?.toLowerCase().includes(q) || e.sender?.toLowerCase().includes(q);
    return catMatch && searchMatch;
  });

  function getEmailAnalysis(subject) {
    if (!summary?.email_analysis) return null;
    return summary.email_analysis.find(a => a.subject === subject) || null;
  }

  function getBarHeight(count, maxCount) {
    if (!maxCount) return '20%';
    return `${Math.max(10, Math.min(100, (count / maxCount) * 100))}%`;
  }

  function getTrendIcon(pct) {
    if (pct > 5) return 'up';
    if (pct < -5) return 'down';
    return 'flat';
  }

  $: trendIcon = growthTrend ? getTrendIcon(growthTrend.growth_pct) : 'flat';

  function getStrengthTitle(s) {
    return typeof s === 'string' ? s : s.title || '';
  }
  function getStrengthDesc(s) {
    return typeof s === 'string' ? '' : s.description || '';
  }
  function getStrengthEvidence(s) {
    return typeof s === 'string' ? '' : s.evidence || '';
  }
</script>

<div class="max-w-5xl mx-auto px-6 py-12">
  <button on:click={onBack} class="text-gray-400 flex items-center gap-1 mb-8 hover:text-black transition-colors text-[14px]">
    <ArrowRight class="w-4 h-4 rotate-180" /> 홈으로
  </button>

  <!-- ─── Analyzing ─── -->
  {#if status === 'analyzing'}
    <div class="text-center py-20">
      <div class="inline-block p-5 bg-gray-50 rounded-full mb-6">
        <Mail class="w-12 h-12 text-black animate-pulse" />
      </div>
      <h2 class="text-[28px] font-bold mb-3">이메일을 분석하고 있습니다</h2>
      <p class="text-gray-500 text-[16px] mb-2">{stageText}</p>
      <p class="text-[13px] text-gray-400 mb-10">최근 60개 이메일을 Groq AI가 5단계 프롬프트로 심층 분석합니다</p>
      <div class="w-full max-w-md mx-auto bg-gray-100 h-2 rounded-full overflow-hidden mb-3">
        <div
          class="h-full rounded-full transition-all duration-700 {progress >= 88 ? 'animate-pulse bg-gray-600' : 'bg-black'}"
          style="width: {progress}%"
        ></div>
      </div>
      <p class="text-[13px] {progress >= 88 ? 'text-gray-500' : 'text-gray-400'}">
        {progress >= 88 ? 'AI 응답 대기 중...' : Math.round(progress) + '%'}
      </p>
      <div class="mt-12 space-y-3 text-left max-w-lg mx-auto">
        {#each [1,2,3] as _}
          <div class="border border-gray-100 rounded-[16px] p-4 flex items-center gap-4 animate-pulse">
            <div class="w-10 h-10 bg-gray-100 rounded-full shrink-0"></div>
            <div class="flex-1 space-y-2">
              <div class="h-3 bg-gray-100 rounded w-3/4"></div>
              <div class="h-2 bg-gray-100 rounded w-1/2"></div>
            </div>
          </div>
        {/each}
      </div>
    </div>

  <!-- ─── Error ─── -->
  {:else if status === 'error'}
    <div class="text-center py-20">
      <p class="text-red-500 text-[17px] mb-4">{error}</p>
      <button on:click={onBack} class="bg-black text-white px-6 py-3 rounded-[12px] font-bold">다시 시도</button>
    </div>

  <!-- ─── Completed ─── -->
  {:else if status === 'completed'}
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">

      <!-- 헤더 -->
      <header class="flex items-start justify-between gap-4">
        <div>
          <div class="flex items-center gap-2 mb-2">
            <p class="text-[12px] font-bold text-gray-400 tracking-widest">분석 완료</p>
            {#if !accessToken}
              <span class="text-[10px] px-2 py-0.5 bg-amber-50 border border-amber-200 text-amber-700 rounded-full font-medium">샘플 데이터</span>
            {:else}
              <span class="text-[10px] px-2 py-0.5 bg-green-50 border border-green-200 text-green-700 rounded-full font-medium">Gmail 연동</span>
            {/if}
          </div>
          <h1 class="text-[30px] font-bold tracking-tight mb-2">이메일에서 발견한 당신의 강점</h1>
          <p class="text-[14px] text-gray-500">Groq AI 5-Prompt 파이프라인 · 상위 {summary?.analyzed_count || 6}개 심층 분석</p>
        </div>
        <button
          on:click={runAnalysis}
          class="shrink-0 flex items-center gap-1.5 bg-gray-100 text-gray-600 px-3 py-2 rounded-[10px] text-[13px] font-medium hover:bg-gray-200 transition-colors mt-2"
        >
          <RefreshCw class="w-4 h-4" /> 재분석
        </button>
      </header>

      <!-- TLDR 핵심 요약 -->
      {#if summary?.strengths?.length || summary?.top_keywords?.length}
        <section class="bg-black text-white rounded-[24px] p-6">
          <p class="text-[11px] font-mono text-gray-400 mb-4 tracking-widest">핵심 요약 TL;DR</p>
          <div class="grid sm:grid-cols-3 gap-4">
            {#if summary.strengths?.[0]}
              {@const s0 = summary.strengths[0]}
              <div class="bg-white/5 rounded-[14px] p-4">
                <p class="text-[10px] font-mono text-gray-500 mb-2">01 · 최고 강점</p>
                <p class="text-[14px] font-bold leading-tight">{typeof s0 === 'string' ? s0 : s0.title}</p>
                {#if typeof s0 !== 'string' && s0.description}
                  <p class="text-[11px] text-gray-400 mt-2 leading-[1.4] line-clamp-2">{s0.description}</p>
                {/if}
              </div>
            {/if}
            {#if summary.communication_patterns?.dominant_type}
              <div class="bg-white/5 rounded-[14px] p-4">
                <p class="text-[10px] font-mono text-gray-500 mb-2">02 · 소통 유형</p>
                <p class="text-[14px] font-bold leading-tight">{summary.communication_patterns.dominant_type}</p>
                {#if summary.communication_patterns.content_focus}
                  <p class="text-[11px] text-gray-400 mt-2 leading-[1.4] line-clamp-2">{summary.communication_patterns.content_focus}</p>
                {/if}
              </div>
            {/if}
            {#if summary.growth_opportunities?.[0]}
              <div class="bg-white/5 rounded-[14px] p-4">
                <p class="text-[10px] font-mono text-gray-500 mb-2">03 · 성장 기회</p>
                <p class="text-[14px] font-bold leading-tight">{summary.growth_opportunities[0].area}</p>
                <p class="text-[11px] text-gray-400 mt-2 leading-[1.4] line-clamp-2">{summary.growth_opportunities[0].action}</p>
              </div>
            {/if}
          </div>
        </section>
      {/if}

      <!-- 내러티브 -->
      {#if summary?.narrative}
        <section class="bg-black text-white rounded-[24px] p-8">
          <p class="text-[11px] font-mono text-gray-400 mb-4 tracking-widest">AI 포트폴리오 내러티브</p>
          <p class="text-[18px] leading-[1.7] font-medium">{summary.narrative}</p>
          {#if summary.communication_style}
            <p class="text-[13px] text-gray-400 mt-4 pt-4 border-t border-gray-700">{summary.communication_style}</p>
          {/if}
        </section>
      {/if}

      <!-- 오늘의 액션 (Top Quick Win) -->
      {#if summary?.growth_opportunities?.[0] || summary?.portfolio_checklist?.find(c => c.status === 'missing')}
        {@const quickWin = summary.growth_opportunities?.[0]}
        {@const missingItem = summary.portfolio_checklist?.find(c => c.status === 'missing')}
        <section class="bg-black text-white rounded-[24px] p-6">
          <div class="flex items-center gap-2 mb-3">
            <Zap class="w-4 h-4 text-yellow-400" />
            <p class="text-[11px] font-mono text-yellow-400 tracking-widest">오늘 할 일 1가지</p>
          </div>
          {#if quickWin}
            <h3 class="text-[18px] font-bold mb-2">{quickWin.area}</h3>
            <p class="text-[15px] text-gray-200 leading-[1.6] mb-3">→ {quickWin.action}</p>
            <div class="flex items-center gap-2 flex-wrap">
              <span class="text-[11px] px-3 py-1 rounded-full bg-white/10 {quickWin.timeline?.includes('단기') ? 'text-green-300' : 'text-blue-300'}">{quickWin.timeline || '단기'}</span>
              {#if missingItem}
                <span class="text-[11px] px-3 py-1 rounded-full bg-red-500/20 text-red-300">누락: {missingItem.item} — {missingItem.tip}</span>
              {/if}
            </div>
          {/if}
        </section>
      {/if}

      <!-- 핵심 역량 키워드 (가중치 버블) -->
      {#if summary?.top_keywords?.length}
        {@const kwMap = summary.keyword_weights || {}}
        {@const maxKw = Math.max(...Object.values(kwMap), 60)}
        <section class="bg-white border border-gray-100 rounded-[24px] p-6 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-4 tracking-widest">핵심 역량 키워드</p>
          <div class="flex flex-wrap gap-2 items-center">
            {#each summary.top_keywords as kw}
              {@const w = kwMap[kw] || 60}
              {@const pct = w / maxKw}
              {@const sz = Math.round(12 + pct * 6)}
              {@const pad = pct > 0.7 ? 'px-5 py-2.5' : pct > 0.4 ? 'px-4 py-2' : 'px-3 py-1.5'}
              {@const bg = pct > 0.7 ? 'bg-black text-white' : pct > 0.4 ? 'bg-gray-800 text-white' : 'bg-gray-100 text-gray-700'}
              <span class="{pad} {bg} border border-gray-200 rounded-full font-semibold" style="font-size:{sz}px">{kw}</span>
            {/each}
          </div>
          {#if Object.keys(kwMap).length > 0}
            <p class="text-[11px] text-gray-400 mt-3">크기 = 이메일에서 감지된 역량 강도</p>
          {/if}
        </section>
      {/if}

      <!-- 강점 3개 -->
      {#if summary?.strengths?.length}
        <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-6 tracking-widest">발견된 강점</p>
          <div class="grid md:grid-cols-3 gap-4">
            {#each summary.strengths.slice(0, 3) as s, i}
              <div class="bg-gray-50 rounded-[16px] p-5">
                <span class="text-[10px] font-mono text-gray-400 block mb-2">{String(i+1).padStart(2,'0')}</span>
                <h3 class="font-bold text-[15px] mb-2">{getStrengthTitle(s)}</h3>
                {#if getStrengthDesc(s)}
                  <p class="text-[13px] text-gray-600 leading-[1.6] mb-3">{getStrengthDesc(s)}</p>
                {/if}
                {#if getStrengthEvidence(s)}
                  <div class="bg-white border border-gray-200 rounded-[10px] p-3">
                    <p class="text-[11px] font-mono text-gray-400 mb-1">근거</p>
                    <p class="text-[12px] text-gray-600 leading-[1.5]">{getStrengthEvidence(s)}</p>
                  </div>
                {/if}
              </div>
            {/each}
          </div>
        </section>
      {/if}

      <!-- 종합 평가 -->
      {#if summary?.overall_assessment}
        <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-4 tracking-widest">전문가 종합 평가</p>
          <p class="text-[16px] text-gray-800 leading-[1.8]">{summary.overall_assessment}</p>
        </section>
      {/if}

      <!-- 이메일 목록 + 상세보기 -->
      <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
        <div class="flex items-center justify-between mb-4">
          <div>
            <p class="text-[11px] font-mono text-gray-400 mb-1 tracking-widest">중요 이메일 분석</p>
            <h2 class="text-[20px] font-bold">근거가 된 이메일들</h2>
          </div>
          <span class="text-[12px] text-gray-400">{filteredEmails.length}개 표시</span>
        </div>

        <!-- 검색바 -->
        <div class="relative mb-3">
          <Search class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            type="text"
            placeholder="제목 또는 발신자 검색..."
            bind:value={emailSearchQuery}
            class="w-full pl-9 pr-9 py-2.5 bg-gray-50 border border-gray-200 rounded-[12px] text-[13px] placeholder-gray-400 focus:outline-none focus:border-gray-400 transition-colors"
          />
          {#if emailSearchQuery}
            <button on:click={() => emailSearchQuery = ''} class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600">
              <X class="w-4 h-4" />
            </button>
          {/if}
        </div>

        <!-- 카테고리 필터 -->
        <div class="flex flex-wrap gap-2 mb-5">
          <button
            on:click={() => selectedCategory = null}
            class="px-3 py-1 rounded-full text-[12px] font-medium transition-colors {!selectedCategory ? 'bg-black text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}"
          >전체</button>
          {#each Object.keys(categoryColors) as cat}
            {#if topEmails.some(e => e.category === cat)}
              <button
                on:click={() => selectedCategory = selectedCategory === cat ? null : cat}
                class="px-3 py-1 rounded-full text-[12px] font-medium transition-colors {selectedCategory === cat ? 'bg-black text-white' : 'bg-gray-100 text-gray-600 hover:bg-gray-200'}"
              >{categoryKo[cat] || cat}</button>
            {/if}
          {/each}
        </div>

        {#if filteredEmails.length === 0}
          <div class="text-center py-12 text-gray-400">
            <Search class="w-8 h-8 mx-auto mb-3 opacity-40" />
            <p class="text-[14px]">검색 결과가 없습니다</p>
            <button on:click={() => { emailSearchQuery = ''; selectedCategory = null; }} class="mt-3 text-[12px] underline hover:text-gray-600">필터 초기화</button>
          </div>
        {:else}
        <div class="space-y-3">
          {#each filteredEmails as email, i}
            {@const analysis = getEmailAnalysis(email.subject)}
            {@const emailKey = email.subject + i}
            <div class="border border-gray-100 rounded-[16px] overflow-hidden">
              <!-- 이메일 헤더 행 -->
              <button
                class="w-full text-left p-4 flex items-center gap-3 hover:bg-gray-50 transition-colors"
                on:click={() => expandedEmail = expandedEmail === emailKey ? null : emailKey}
              >
                <div class="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center shrink-0 text-[12px] font-bold text-gray-500">
                  {Math.round((email.importance_score || 0) * 100)}
                </div>
                <div class="flex-1 min-w-0">
                  <div class="flex items-center gap-2 mb-0.5">
                    <span class="text-[13px] font-semibold text-black truncate">{email.subject}</span>
                    <span class="text-[10px] px-2 py-0.5 rounded-full shrink-0 {categoryColors[email.category] || 'bg-gray-100 text-gray-500'}">
                      {categoryKo[email.category] || email.category}
                    </span>
                  </div>
                  <p class="text-[12px] text-gray-400">{email.sender}</p>
                  {#if email.brief_reason && expandedEmail !== emailKey}
                    <p class="text-[12px] text-gray-500 mt-1 truncate">{email.brief_reason}</p>
                  {/if}
                </div>
                <div class="shrink-0 text-gray-400">
                  {#if expandedEmail === emailKey}
                    <ChevronUp class="w-4 h-4" />
                  {:else}
                    <ChevronDown class="w-4 h-4" />
                  {/if}
                </div>
              </button>

              <!-- 상세보기 확장 영역 -->
              {#if expandedEmail === emailKey}
                <div class="border-t border-gray-100 bg-gray-50 p-5 space-y-4">
                  {#if email.brief_reason}
                    <div>
                      <p class="text-[10px] font-mono text-gray-400 mb-1 tracking-wide">분류 이유</p>
                      <p class="text-[13px] text-gray-700">{email.brief_reason}</p>
                    </div>
                  {/if}

                  {#if analysis}
                    <div>
                      <p class="text-[10px] font-mono text-gray-400 mb-1 tracking-wide">포트폴리오 중요성</p>
                      <p class="text-[14px] text-gray-800 leading-[1.6]">{analysis.importance_reason}</p>
                    </div>

                    {#if analysis.skills_shown?.length}
                      <div>
                        <p class="text-[10px] font-mono text-gray-400 mb-2 tracking-wide">드러나는 역량</p>
                        <div class="flex flex-wrap gap-2">
                          {#each analysis.skills_shown as skill}
                            <span class="px-3 py-1 bg-white border border-gray-200 rounded-full text-[12px] font-medium text-black">{skill}</span>
                          {/each}
                        </div>
                      </div>
                    {/if}

                    <div class="grid sm:grid-cols-2 gap-3">
                      {#if analysis.portfolio_value}
                        <div class="bg-white border border-gray-200 rounded-[12px] p-4">
                          <p class="text-[10px] font-mono text-gray-400 mb-1">포트폴리오 활용법</p>
                          <p class="text-[13px] text-gray-700 leading-[1.5]">{analysis.portfolio_value}</p>
                        </div>
                      {/if}
                      {#if analysis.career_signal}
                        <div class="bg-white border border-gray-200 rounded-[12px] p-4">
                          <p class="text-[10px] font-mono text-gray-400 mb-1">커리어 신호</p>
                          <p class="text-[13px] text-gray-700 leading-[1.5]">{analysis.career_signal}</p>
                        </div>
                      {/if}
                    </div>
                  {:else}
                    <div class="text-center py-4">
                      <p class="text-[13px] text-gray-400">이 이메일은 기본 분류만 수행되었습니다.</p>
                    </div>
                  {/if}
                </div>
              {/if}
            </div>
          {/each}
        </div>
        {/if}
      </section>

      <!-- 하단: 성장 트렌드 + 성장 기회 -->
      <div class="grid md:grid-cols-2 gap-6">

        <!-- 성장 트렌드 -->
        <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
          <div class="flex items-center justify-between mb-2">
            <p class="text-[11px] font-mono text-gray-400 tracking-widest">성장 트렌드</p>
            {#if growthTrend}
              <span class="flex items-center gap-1 text-[13px] font-bold {growthTrend.growth_pct > 0 ? 'text-green-600' : growthTrend.growth_pct < 0 ? 'text-red-500' : 'text-gray-500'}">
                {#if trendIcon === 'up'}<TrendingUp class="w-4 h-4" />{:else if trendIcon === 'down'}<TrendingDown class="w-4 h-4" />{:else}<Minus class="w-4 h-4" />{/if}
                {growthTrend.growth_pct > 0 ? '+' : ''}{growthTrend.growth_pct}%
              </span>
            {/if}
          </div>
          <h2 class="text-[18px] font-bold mb-6">월별 이메일 활동</h2>

          {#if growthTrend?.monthly_volumes?.length}
            {@const volumes = growthTrend.monthly_volumes}
            {@const maxCount = Math.max(...volumes.map(v => v.count))}
            <div class="flex items-end gap-2 h-[96px] mb-4">
              {#each volumes as v, vi}
                {@const isLast = vi === volumes.length - 1}
                <div class="flex-1 flex flex-col items-center gap-1">
                  <span class="text-[10px] font-mono {isLast ? 'text-black font-bold' : 'text-gray-400'}">{v.count}</span>
                  <div
                    class="w-full rounded-t-[8px] transition-all duration-700"
                    style="height: {getBarHeight(v.count, maxCount)}; background: {isLast ? '#000' : '#e5e7eb'}"
                  ></div>
                  <span class="text-[10px] font-mono text-gray-400">{v.month.split('-')[1]}월</span>
                </div>
              {/each}
            </div>
          {/if}

          {#if growthTrend?.highlight}
            <div class="bg-gray-50 rounded-[12px] p-4 mb-3">
              <p class="text-[12px] font-semibold text-black">{growthTrend.highlight}</p>
            </div>
          {/if}
          {#if growthTrend?.insight}
            <p class="text-[13px] text-gray-600 leading-[1.6] mb-2">{growthTrend.insight}</p>
          {/if}
          {#if growthTrend?.recommendation}
            <p class="text-[12px] text-gray-500 leading-[1.5] pt-3 border-t border-gray-100">{growthTrend.recommendation}</p>
          {/if}
        </section>

        <!-- 성장 기회 -->
        <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-2 tracking-widest">성장 기회</p>
          <h2 class="text-[18px] font-bold mb-6">다음 단계 제안</h2>
          <div class="space-y-3">
            {#if summary?.growth_opportunities?.length}
              {#each summary.growth_opportunities.slice(0, 3) as opp}
                <div class="border border-gray-100 rounded-[12px] p-4">
                  <div class="flex items-center justify-between mb-2">
                    <span class="font-semibold text-[14px]">{opp.area}</span>
                    <span class="text-[10px] px-2 py-0.5 rounded-full {opp.timeline?.includes('단기') ? 'bg-green-100 text-green-700' : opp.timeline?.includes('중기') ? 'bg-blue-100 text-blue-700' : 'bg-purple-100 text-purple-700'}">{opp.timeline}</span>
                  </div>
                  {#if opp.description}
                    <p class="text-[12px] text-gray-500 mb-2">{opp.description}</p>
                  {/if}
                  <p class="text-[13px] text-gray-700">→ {opp.action}</p>
                </div>
              {/each}
            {:else}
              {#each ['기술 문서화', '오픈소스 기여', '커뮤니티 참여'] as item}
                <div class="border border-gray-100 rounded-[12px] p-4">
                  <span class="font-semibold text-[14px]">{item}</span>
                </div>
              {/each}
            {/if}
          </div>
        </section>
      </div>

      <!-- 통계 요약 카드 -->
      <div class="grid grid-cols-3 gap-4">
        <div class="bg-white border border-gray-100 rounded-[16px] p-5 shadow-sm text-center">
          <p class="text-[28px] font-bold text-black">{allEmails.length}</p>
          <p class="text-[11px] font-mono text-gray-400 mt-1">분류된 이메일</p>
        </div>
        <div class="bg-white border border-gray-100 rounded-[16px] p-5 shadow-sm text-center">
          <p class="text-[28px] font-bold text-black">{summary?.analyzed_count || 0}</p>
          <p class="text-[11px] font-mono text-gray-400 mt-1">심층 분석</p>
        </div>
        <div class="bg-white border border-gray-100 rounded-[16px] p-5 shadow-sm text-center">
          <p class="text-[28px] font-bold text-black">{categoryDonutData[0]?.label || '-'}</p>
          <p class="text-[11px] font-mono text-gray-400 mt-1">최다 카테고리</p>
        </div>
      </div>

      <!-- GitHub 스타일 활동 캘린더 -->
      {#if activityCalendar.length > 0}
        <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-2 tracking-widest">활동 캘린더</p>
          <h2 class="text-[18px] font-bold mb-5">연간 이메일 활동</h2>
          <div class="overflow-x-auto">
            <div class="flex gap-[3px] min-w-max">
              {#each activityCalendar as week}
                <div class="flex flex-col gap-[3px]">
                  {#each week as day}
                    <div
                      class="w-[10px] h-[10px] rounded-[2px] transition-colors group relative cursor-default"
                      style="background:{calendarColor(day.count, calMax)}"
                      title="{day.date}: {day.count}건"
                    ></div>
                  {/each}
                </div>
              {/each}
            </div>
          </div>
          <div class="flex items-center gap-2 mt-4 pt-3 border-t border-gray-100">
            <span class="text-[11px] text-gray-400">적음</span>
            {#each [0.1, 0.35, 0.6, 0.85] as pct}
              <div class="w-[10px] h-[10px] rounded-[2px]" style="background:{calendarColor(Math.ceil(pct * calMax), calMax)}"></div>
            {/each}
            <span class="text-[11px] text-gray-400">많음</span>
            <span class="ml-auto text-[12px] text-gray-500">최고 활동일: <strong class="text-black">{calMax}건</strong></span>
          </div>
        </section>
      {/if}

      <!-- 카테고리 분포 + 시간대 히트맵 -->
      <div class="grid md:grid-cols-2 gap-6">

        <!-- 도넛: 카테고리 분포 -->
        <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-2 tracking-widest">카테고리 분포</p>
          <h2 class="text-[18px] font-bold mb-6">이메일 유형 비율</h2>
          {#if categoryDonutData.length > 0}
            <div class="flex items-center gap-6">
              <DonutChart data={categoryDonutData} size={140} />
              <div class="flex-1 space-y-2">
                {#each categoryDonutData as d}
                  <div class="flex items-center gap-2">
                    <div class="w-3 h-3 rounded-full shrink-0" style="background:{d.color}"></div>
                    <span class="text-[13px] text-gray-700 flex-1">{d.label}</span>
                    <span class="text-[12px] font-mono font-bold text-gray-500">{d.value}건</span>
                  </div>
                {/each}
              </div>
            </div>
          {:else}
            <p class="text-[13px] text-gray-400 text-center py-8">이메일 분류 데이터 없음</p>
          {/if}
        </section>

        <!-- 히트맵: 시간대별 활동 -->
        <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-2 tracking-widest">활동 패턴</p>
          <h2 class="text-[18px] font-bold mb-4">시간대별 이메일 활동</h2>
          <div class="flex items-end gap-0.5 h-[80px]">
            {#each heatmapData as h, i}
              <div class="flex-1 flex flex-col-reverse gap-0.5 group relative">
                <div
                  class="w-full rounded-sm transition-all duration-300"
                  style="height:{Math.max(4, (h.total / heatmapMax) * 72)}px; background:{heatmapColor(h.total, heatmapMax)}"
                ></div>
                <!-- tooltip -->
                {#if h.total > 0}
                  <div class="absolute bottom-full left-1/2 -translate-x-1/2 mb-1 hidden group-hover:block z-10">
                    <div class="bg-black text-white text-[10px] rounded px-2 py-1 whitespace-nowrap">
                      {i}시 · {h.total}건
                    </div>
                  </div>
                {/if}
              </div>
            {/each}
          </div>
          <div class="flex justify-between mt-2 text-[10px] font-mono text-gray-400">
            <span>0시</span><span>6시</span><span>12시</span><span>18시</span><span>23시</span>
          </div>
          <!-- 가장 활발한 시간대 -->
          {#if heatmapMax > 0}
            {@const peakHour = heatmapData.reduce((best, h, i) => h.total > heatmapData[best].total ? i : best, 0)}
            <p class="text-[12px] text-gray-500 mt-4 pt-3 border-t border-gray-100">
              가장 활발한 시간대: <strong class="text-black">{peakHour}시</strong> ({heatmapData[peakHour].total}건)
            </p>
          {/if}

          <!-- 요일별 패턴 -->
          <div class="mt-6 pt-4 border-t border-gray-100">
            <p class="text-[11px] font-mono text-gray-400 mb-3 tracking-widest">요일별 패턴</p>
            <div class="flex items-end gap-1.5 h-[48px]">
              {#each dowData as count, i}
                <div class="flex-1 flex flex-col items-center gap-1">
                  <div
                    class="w-full rounded-t-[4px] transition-all duration-700 {i === 0 || i === 6 ? 'bg-gray-300' : 'bg-gray-800'}"
                    style="height:{Math.max(4, Math.round((count / dowMax) * 44))}px"
                  ></div>
                  <span class="text-[10px] font-mono {i === 0 || i === 6 ? 'text-gray-300' : 'text-gray-400'}">{DOW_LABELS[i]}</span>
                </div>
              {/each}
            </div>
            {#if dowMax > 0}
              {@const peakDow = dowData.reduce((best, c, i) => c > dowData[best] ? i : best, 0)}
              <p class="text-[12px] text-gray-500 mt-3">가장 바쁜 요일: <strong class="text-black">{DOW_LABELS[peakDow]}요일</strong> ({dowData[peakDow]}건)</p>
            {/if}
          </div>
        </section>
      </div>

      <!-- 이메일 중요도 분포 히스토그램 -->
      {#if allEmails.length > 0}
        <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-2 tracking-widest">중요도 분포</p>
          <h2 class="text-[18px] font-bold mb-6">이메일 중요도 히스토그램</h2>
          <div class="flex items-end gap-3 h-[72px] mb-3">
            {#each importanceHistogram as count, i}
              {@const barColor = ['bg-gray-200', 'bg-gray-300', 'bg-gray-400', 'bg-gray-600', 'bg-black'][i]}
              <div class="flex-1 flex flex-col items-center gap-1">
                <span class="text-[10px] font-mono text-gray-400">{count}</span>
                <div class="w-full {barColor} rounded-t-[6px] transition-all duration-700" style="height:{Math.max(4, Math.round((count / histMax) * 60))}px"></div>
              </div>
            {/each}
          </div>
          <div class="flex gap-3 text-[10px] font-mono text-gray-400">
            {#each ['0.0–0.2', '0.2–0.4', '0.4–0.6', '0.6–0.8', '0.8–1.0'] as range}
              <span class="flex-1 text-center">{range}</span>
            {/each}
          </div>
          <p class="text-[12px] text-gray-500 mt-4 pt-3 border-t border-gray-100">
            포트폴리오 적합 이메일 (중요도 0.6+): <strong class="text-black">{importanceHistogram[3] + importanceHistogram[4]}건</strong>
            ({Math.round(((importanceHistogram[3] + importanceHistogram[4]) / Math.max(1, allEmails.length)) * 100)}%)
          </p>
        </section>
      {/if}

      <!-- 주요 발신자 분석 -->
      {#if topSenders.length > 0}
        <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-2 tracking-widest">발신자 분석</p>
          <h2 class="text-[18px] font-bold mb-6">주요 이메일 발신자</h2>
          <div class="space-y-3">
            {#each topSenders as sender, i}
              <div class="flex items-center gap-3">
                <span class="w-5 h-5 rounded-full bg-gray-100 text-gray-500 flex items-center justify-center text-[10px] font-bold shrink-0">{i+1}</span>
                <div class="flex-1 min-w-0">
                  <div class="flex items-center justify-between mb-1">
                    <span class="text-[13px] font-medium text-gray-800 truncate">{sender.sender}</span>
                    <span class="text-[12px] font-mono text-gray-400 ml-2 shrink-0">{sender.count}건</span>
                  </div>
                  <div class="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                    <div
                      class="h-full rounded-full transition-all duration-700 {i === 0 ? 'bg-black' : 'bg-gray-400'}"
                      style="width:{Math.round((sender.count / topSenderMax) * 100)}%"
                    ></div>
                  </div>
                </div>
              </div>
            {/each}
          </div>
        </section>
      {/if}

      <!-- SWOT 매트릭스 -->
      {#if summary?.swot?.strengths?.length}
        {@const swot = summary.swot}
        <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-2 tracking-widest">SWOT 분석</p>
          <h2 class="text-[18px] font-bold mb-6">강점·약점·기회·위협</h2>
          <div class="grid grid-cols-2 gap-3">
            <div class="bg-green-50 border border-green-100 rounded-[16px] p-5">
              <p class="text-[10px] font-mono text-green-600 mb-3 font-bold tracking-wider">S · 강점</p>
              <ul class="space-y-1.5">
                {#each (swot.strengths || []).slice(0, 3) as item}
                  <li class="text-[13px] text-green-900 leading-[1.5] flex items-start gap-2"><span class="mt-1 shrink-0 w-1.5 h-1.5 rounded-full bg-green-500"></span>{item}</li>
                {/each}
              </ul>
            </div>
            <div class="bg-red-50 border border-red-100 rounded-[16px] p-5">
              <p class="text-[10px] font-mono text-red-600 mb-3 font-bold tracking-wider">W · 약점</p>
              <ul class="space-y-1.5">
                {#each (swot.weaknesses || []).slice(0, 3) as item}
                  <li class="text-[13px] text-red-900 leading-[1.5] flex items-start gap-2"><span class="mt-1 shrink-0 w-1.5 h-1.5 rounded-full bg-red-400"></span>{item}</li>
                {/each}
              </ul>
            </div>
            <div class="bg-blue-50 border border-blue-100 rounded-[16px] p-5">
              <p class="text-[10px] font-mono text-blue-600 mb-3 font-bold tracking-wider">O · 기회</p>
              <ul class="space-y-1.5">
                {#each (swot.opportunities || []).slice(0, 3) as item}
                  <li class="text-[13px] text-blue-900 leading-[1.5] flex items-start gap-2"><span class="mt-1 shrink-0 w-1.5 h-1.5 rounded-full bg-blue-500"></span>{item}</li>
                {/each}
              </ul>
            </div>
            <div class="bg-yellow-50 border border-yellow-100 rounded-[16px] p-5">
              <p class="text-[10px] font-mono text-yellow-700 mb-3 font-bold tracking-wider">T · 위협</p>
              <ul class="space-y-1.5">
                {#each (swot.threats || []).slice(0, 3) as item}
                  <li class="text-[13px] text-yellow-900 leading-[1.5] flex items-start gap-2"><span class="mt-1 shrink-0 w-1.5 h-1.5 rounded-full bg-yellow-500"></span>{item}</li>
                {/each}
              </ul>
            </div>
          </div>
        </section>
      {/if}

      <!-- 포트폴리오 점수 레이더 차트 -->
      {#if summary?.portfolio_score?.total}
        {@const ps = summary.portfolio_score}
        <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-2 tracking-widest">역량 레이더</p>
          <h2 class="text-[18px] font-bold mb-6">포트폴리오 역량 분포</h2>
          <div class="flex flex-col sm:flex-row items-center gap-8">
            <RadarChart scores={ps} size={200} />
            <div class="flex-1 space-y-3">
              {#each [['collaboration','협업'],['technical_depth','기술 깊이'],['communication','소통'],['growth_trajectory','성장성'],['diversity','다양성']] as [key, label]}
                {@const val = ps[key] ?? 60}
                <div>
                  <div class="flex items-center justify-between mb-1">
                    <span class="text-[13px] text-gray-700">{label}</span>
                    <span class="text-[12px] font-mono font-bold {val >= 80 ? 'text-green-600' : val >= 60 ? 'text-blue-600' : 'text-yellow-600'}">{val}</span>
                  </div>
                  <div class="h-1.5 bg-gray-100 rounded-full overflow-hidden">
                    <div class="h-full rounded-full transition-all duration-700 {val >= 80 ? 'bg-green-500' : val >= 60 ? 'bg-blue-500' : 'bg-yellow-400'}" style="width:{val}%"></div>
                  </div>
                </div>
              {/each}
              {#if ps.rationale}
                <p class="text-[12px] text-gray-500 pt-2 leading-[1.5] border-t border-gray-100">{ps.rationale}</p>
              {/if}
            </div>
          </div>
          <div class="mt-6 pt-4 border-t border-gray-100 text-center">
            <span class="text-[42px] font-bold text-black">{ps.total}</span>
            <span class="text-[16px] text-gray-400 font-mono">/100</span>
            <p class="text-[12px] text-gray-400 mt-1">종합 포트폴리오 점수</p>
          </div>
        </section>
      {/if}

      <!-- 핵심 인사이트 요약 -->
      {#if summary?.narrative}
        <section class="bg-black text-white rounded-[24px] p-8">
          <p class="text-[11px] font-mono text-gray-400 mb-3 tracking-widest">핵심 인사이트</p>
          <div class="grid sm:grid-cols-3 gap-4">
            {#if summary.strengths?.length}
              <div class="bg-white/10 rounded-[14px] p-4">
                <p class="text-[10px] font-mono text-gray-400 mb-2">최고 강점</p>
                <p class="text-[14px] font-bold">{typeof summary.strengths[0] === 'string' ? summary.strengths[0] : summary.strengths[0]?.title || '-'}</p>
              </div>
            {/if}
            {#if summary.communication_patterns?.dominant_type}
              <div class="bg-white/10 rounded-[14px] p-4">
                <p class="text-[10px] font-mono text-gray-400 mb-2">소통 유형</p>
                <p class="text-[14px] font-bold">{summary.communication_patterns.dominant_type}</p>
              </div>
            {/if}
            {#if summary.portfolio_score?.total}
              <div class="bg-white/10 rounded-[14px] p-4">
                <p class="text-[10px] font-mono text-gray-400 mb-2">포트폴리오 점수</p>
                <p class="text-[14px] font-bold">{summary.portfolio_score.total} / 100</p>
              </div>
            {/if}
          </div>
        </section>
      {/if}

      <!-- 커리어 타임라인 -->
      {#if careerTimeline.length > 0}
        <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-2 tracking-widest">커리어 타임라인</p>
          <h2 class="text-[18px] font-bold mb-6">이메일로 보는 성장 발자취</h2>
          <div class="relative">
            <div class="absolute left-[19px] top-2 bottom-2 w-px bg-gray-200"></div>
            <div class="space-y-5">
              {#each careerTimeline as item, i}
                {@const typeColors = {
                  project: { dot: 'bg-violet-500', badge: 'bg-violet-50 text-violet-700', label: '프로젝트' },
                  collaboration: { dot: 'bg-blue-500', badge: 'bg-blue-50 text-blue-700', label: '협업' },
                  learning: { dot: 'bg-green-500', badge: 'bg-green-50 text-green-700', label: '학습' },
                  achievement: { dot: 'bg-yellow-500', badge: 'bg-yellow-50 text-yellow-700', label: '성과' },
                }}
                {@const tc = typeColors[item.type] || typeColors.project}
                <div class="flex items-start gap-4">
                  <div class="relative z-10 w-10 h-10 rounded-full {tc.dot} flex items-center justify-center shrink-0 shadow-sm">
                    <span class="text-white text-[11px] font-bold">{i + 1}</span>
                  </div>
                  <div class="flex-1 pt-1.5">
                    <div class="flex items-center gap-2 mb-1 flex-wrap">
                      <span class="text-[11px] font-mono text-gray-400">{item.period}</span>
                      <span class="text-[10px] px-2 py-0.5 rounded-full {tc.badge}">{tc.label}</span>
                      <span class="text-[14px] font-bold text-gray-900">{item.milestone}</span>
                    </div>
                    <p class="text-[13px] text-gray-500 leading-[1.5]">{item.description}</p>
                  </div>
                </div>
              {/each}
            </div>
          </div>
        </section>
      {/if}

      <!-- CTA 버튼 -->
      <div class="flex gap-4 pb-20">
        <button
          on:click={() => onPortfolio(summary, growthTrend)}
          class="flex-1 bg-black text-white py-4 rounded-[14px] font-bold text-[16px] hover:bg-gray-800 transition-colors flex items-center justify-center gap-2"
        >
          포트폴리오 보기 <ArrowRight class="w-5 h-5" />
        </button>
        <button
          on:click={onCoach}
          class="flex-1 bg-white border border-gray-200 text-black py-4 rounded-[14px] font-bold text-[16px] hover:bg-gray-50 transition-colors"
        >
          AI 커리어 코칭
        </button>
      </div>

    </div>
  {/if}
</div>
