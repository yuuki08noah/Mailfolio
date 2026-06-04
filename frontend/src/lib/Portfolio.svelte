<script>
  import { ArrowRight, TrendingUp, X, ChevronRight, Download, Copy, Check, History } from 'lucide-svelte';
  import { onMount } from 'svelte';
  import RadarChart from './RadarChart.svelte';
  export let summary;
  export let onBack;
  export let growthTrend = null;

  let activeSection = null;

  onMount(async () => {
    if (!summary) {
      try {
        const res = await fetch('http://localhost:8000/analyze/status');
        if (res.ok) {
          const data = await res.json();
          if (data.status === 'completed' && data.summary) summary = data.summary;
        }
      } catch (_) {}
    }
    if (!growthTrend) {
      try {
        const res = await fetch('http://localhost:8000/growth/trend');
        if (res.ok) growthTrend = await res.json();
      } catch (_) {}
    }
  });

  // localStorage score history
  const HISTORY_KEY = 'mailfolio_score_history';
  let scoreHistory = [];

  function loadHistory() {
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      scoreHistory = raw ? JSON.parse(raw) : [];
    } catch { scoreHistory = []; }
  }

  function saveCurrentToHistory() {
    if (!pScore.total) return;
    const entry = {
      date: new Date().toLocaleDateString('ko-KR', { month: 'short', day: 'numeric' }),
      total: pScore.total,
      collaboration: pScore.collaboration,
      technical_depth: pScore.technical_depth,
      communication: pScore.communication,
      growth_trajectory: pScore.growth_trajectory,
      diversity: pScore.diversity,
    };
    const filtered = scoreHistory.filter(h => h.date !== entry.date);
    const updated = [...filtered, entry].slice(-10);
    try { localStorage.setItem(HISTORY_KEY, JSON.stringify(updated)); } catch {}
    scoreHistory = updated;
  }

  loadHistory();

  function openSection(section) {
    activeSection = section;
  }
  function closeSection() {
    activeSection = null;
  }

  function getGrowthLabel() {
    if (!growthTrend) return '+18%';
    const pct = growthTrend.growth_pct;
    return (pct > 0 ? '+' : '') + pct + '%';
  }

  function getStrengthTitle(s) {
    return typeof s === 'string' ? s : s?.title || '';
  }
  function getStrengthDesc(s) {
    return typeof s === 'string' ? '' : s?.description || '';
  }
  function getStrengthEvidence(s) {
    return typeof s === 'string' ? '' : s?.evidence || '';
  }

  $: sections = summary?.portfolio_sections || [];
  $: strengths = summary?.strengths || [];
  $: growthOpps = summary?.growth_opportunities || [];
  $: growthLabel = getGrowthLabel();
  $: swot = summary?.swot || {};
  $: pScore = summary?.portfolio_score || {};
  $: commPattern = summary?.communication_patterns || {};
  $: checklist = summary?.portfolio_checklist || [];
  $: keywordWeights = summary?.keyword_weights || {};
  $: careerTimeline = summary?.career_timeline || [];

  function portfolioGrade(score) {
    if (score >= 85) return { grade: 'S', color: 'text-violet-700', bg: 'bg-violet-50 border-violet-200', desc: '최상' };
    if (score >= 70) return { grade: 'A', color: 'text-green-700', bg: 'bg-green-50 border-green-200', desc: '우수' };
    if (score >= 55) return { grade: 'B', color: 'text-blue-700', bg: 'bg-blue-50 border-blue-200', desc: '양호' };
    if (score >= 40) return { grade: 'C', color: 'text-yellow-700', bg: 'bg-yellow-50 border-yellow-200', desc: '보통' };
    return { grade: 'D', color: 'text-red-700', bg: 'bg-red-50 border-red-200', desc: '개선 필요' };
  }
  $: grade = pScore.total ? portfolioGrade(pScore.total) : null;
  $: if (pScore.total) saveCurrentToHistory();

  $: growthProjection = (() => {
    if (!pScore.total) return null;
    const base = pScore.total;
    const weakCount = checklist.filter(c => c.status === 'weak').length;
    const missingCount = checklist.filter(c => c.status === 'missing').length;
    // Each weak fixed: +3pts, each missing filled: +5pts
    const minimal = Math.min(100, base + weakCount * 3);
    const medium = Math.min(100, base + weakCount * 3 + Math.ceil(missingCount / 2) * 5);
    const ambitious = Math.min(100, base + weakCount * 3 + missingCount * 5);
    return { base, minimal, medium, ambitious };
  })();

  $: nextGradeTarget = (() => {
    if (!grade) return null;
    const targets = { D: 'C', C: 'B', B: 'A', A: 'S', S: null };
    const nextG = targets[grade.grade];
    if (!nextG) return null;
    const nextScores = { C: 40, B: 55, A: 70, S: 85 };
    const needed = nextScores[nextG] - (pScore.total || 0);
    const fixes = checklist.filter(c => c.status !== 'strong').slice(0, 3);
    return { grade: nextG, needed, fixes };
  })();

  $: keywordList = (() => {
    const kws = summary?.top_keywords || [];
    return kws.map(kw => ({ label: kw, weight: keywordWeights[kw] || 60 }))
      .sort((a, b) => b.weight - a.weight);
  })();

  const checklistStatusMeta = {
    strong:  { icon: '✓', bg: 'bg-green-50', border: 'border-green-200', iconBg: 'bg-green-500', text: 'text-green-700', label: '충분' },
    weak:    { icon: '△', bg: 'bg-yellow-50', border: 'border-yellow-200', iconBg: 'bg-yellow-400', text: 'text-yellow-700', label: '보완 필요' },
    missing: { icon: '✕', bg: 'bg-red-50', border: 'border-red-200', iconBg: 'bg-red-400', text: 'text-red-700', label: '누락' },
  };

  $: checklistSummary = {
    strong: checklist.filter(c => c.status === 'strong').length,
    weak: checklist.filter(c => c.status === 'weak').length,
    missing: checklist.filter(c => c.status === 'missing').length,
    total: checklist.length,
  };

  const scoreCategories = [
    { key: 'collaboration', label: '협업' },
    { key: 'technical_depth', label: '기술 깊이' },
    { key: 'communication', label: '소통' },
    { key: 'growth_trajectory', label: '성장성' },
    { key: 'diversity', label: '다양성' },
  ];

  function scoreColor(v) {
    if (v >= 80) return 'bg-green-500';
    if (v >= 60) return 'bg-blue-500';
    if (v >= 40) return 'bg-yellow-400';
    return 'bg-red-400';
  }

  function scoreTextColor(v) {
    if (v >= 80) return 'text-green-700';
    if (v >= 60) return 'text-blue-700';
    if (v >= 40) return 'text-yellow-700';
    return 'text-red-700';
  }

  const sectionColors = [
    'border-l-black',
    'border-l-blue-500',
    'border-l-violet-500',
    'border-l-green-500',
    'border-l-orange-500',
  ];

  let copied = false;
  let copiedSig = false;

  function buildEmailSignature() {
    const kws = keywordList.slice(0, 3).map(k => k.label).join(' · ');
    const gradeText = grade ? `${grade.grade}등급 (${pScore.total}점)` : '';
    return `${kws}\n${gradeText ? `포트폴리오 점수: ${gradeText}` : ''}\n${'─'.repeat(40)}\n분석: Mailfolio (이메일 기반 포트폴리오 자동 생성)`;
  }

  let copiedMetrics = false;

  $: resumeMetrics = (() => {
    const lines = [];
    if (summary?.analyzed_count) lines.push(`• ${summary.analyzed_count}개 이메일 심층 분석을 통해 검증된 역량 보유`);
    if (pScore.total) lines.push(`• 포트폴리오 강도: ${pScore.total}/100점 (${grade?.desc || ''})`);
    if (pScore.collaboration >= 70) lines.push(`• 협업 역량 ${pScore.collaboration}점: 팀 기반 프로젝트 주도 경험 다수`);
    if (pScore.technical_depth >= 60) lines.push(`• 기술 깊이 ${pScore.technical_depth}점: 코드 리뷰 및 아키텍처 논의 리딩`);
    if (commPattern.collaboration_score) lines.push(`• 협업 소통 점수 ${commPattern.collaboration_score}점: ${commPattern.dominant_type || ''} 유형`);
    if (keywordList.length >= 3) lines.push(`• 핵심 역량: ${keywordList.slice(0, 3).map(k => k.label).join(', ')}`);
    if (checklistSummary.strong > 0) lines.push(`• 포트폴리오 완성도 ${Math.round((checklistSummary.strong / checklistSummary.total) * 100)}% (${checklistSummary.strong}/${checklistSummary.total}개 충족)`);
    return lines.join('\n');
  })();

  async function copyMetrics() {
    await navigator.clipboard.writeText(resumeMetrics);
    copiedMetrics = true;
    setTimeout(() => copiedMetrics = false, 2000);
  }

  $: oneLinerBio = (() => {
    const type = commPattern.dominant_type || '개발자';
    const kw1 = keywordList[0]?.label || '기술 협업';
    const kw2 = keywordList[1]?.label || '프로젝트 관리';
    const s = sections[0]?.title || '';
    return `${type} | ${kw1} · ${kw2}${s ? ` | ${s} 전문` : ''}`;
  })();

  async function copySignature() {
    await navigator.clipboard.writeText(buildEmailSignature());
    copiedSig = true;
    setTimeout(() => copiedSig = false, 2000);
  }

  function buildExportText() {
    const lines = [];
    lines.push(`# 포트폴리오 — Mailfolio 분석 결과`);
    lines.push('');
    if (summary?.narrative) {
      lines.push('## 소개');
      lines.push(summary.narrative);
      lines.push('');
    }
    if (summary?.overall_assessment) {
      lines.push('## 종합 평가');
      lines.push(summary.overall_assessment);
      lines.push('');
    }
    if (summary?.top_keywords?.length) {
      lines.push('## 핵심 역량');
      lines.push(summary.top_keywords.join(', '));
      lines.push('');
    }
    if (sections.length) {
      lines.push('## 포트폴리오 섹션');
      for (const s of sections) {
        lines.push(`### ${s.title}`);
        lines.push(s.description || '');
        if (s.evidence) lines.push(`\n근거: ${s.evidence}`);
        if (s.action_items?.length) {
          lines.push('\n할 일:');
          s.action_items.forEach((a, i) => lines.push(`  ${i+1}. ${a}`));
        }
        lines.push('');
      }
    }
    if (swot.strengths?.length) {
      lines.push('## SWOT 분석');
      lines.push('**강점:** ' + swot.strengths.join(' / '));
      lines.push('**약점:** ' + (swot.weaknesses || []).join(' / '));
      lines.push('**기회:** ' + (swot.opportunities || []).join(' / '));
      lines.push('**위협:** ' + (swot.threats || []).join(' / '));
      lines.push('');
    }
    if (growthOpps.length) {
      lines.push('## 성장 기회');
      for (const o of growthOpps) {
        lines.push(`- [${o.timeline}] ${o.area}: ${o.action}`);
      }
      lines.push('');
    }
    if (checklist.length) {
      lines.push('## 포트폴리오 완성도 체크리스트');
      for (const c of checklist) {
        const icon = c.status === 'strong' ? '✅' : c.status === 'weak' ? '⚠️' : '❌';
        lines.push(`- ${icon} **${c.item}** — ${c.tip}`);
      }
      lines.push('');
    }
    if (careerTimeline.length) {
      lines.push('## 커리어 타임라인');
      for (const t of careerTimeline) {
        lines.push(`- **${t.period}** ${t.milestone}: ${t.description}`);
      }
    }
    return lines.join('\n');
  }

  async function copyPortfolio() {
    const text = buildExportText();
    await navigator.clipboard.writeText(text);
    copied = true;
    setTimeout(() => copied = false, 2000);
  }

  function downloadPortfolio() {
    const text = buildExportText();
    const blob = new Blob([text], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'mailfolio-portfolio.md';
    a.click();
    URL.revokeObjectURL(url);
  }

  function buildHtmlExport() {
    const g = grade || { grade: '-', desc: '-', color: 'text-gray-700' };
    const kws = keywordList.map(k => `<span style="font-size:${k.weight >= 85 ? 20 : k.weight >= 70 ? 16 : k.weight >= 55 ? 13 : 11}px;opacity:${k.weight >= 85 ? 1 : k.weight >= 70 ? 0.8 : k.weight >= 55 ? 0.6 : 0.4};font-weight:700;color:#111;margin:4px">${k.label}</span>`).join('');
    const sectionItems = sections.map((s, i) => `
      <div style="border:1px solid #e5e7eb;border-radius:16px;padding:20px;margin-bottom:12px;border-left:4px solid ${['#111','#8b5cf6','#7c3aed','#16a34a','#d97706'][i%5]}">
        <h3 style="margin:0 0 8px;font-size:16px">${s.title}</h3>
        <p style="color:#6b7280;margin:0 0 8px;font-size:13px">${s.description}</p>
        ${s.skill_signals?.length ? `<div>${s.skill_signals.map(sk => `<span style="background:#f3f4f6;padding:2px 8px;border-radius:999px;font-size:11px;margin:2px">${sk}</span>`).join('')}</div>` : ''}
      </div>`).join('');
    const swotHtml = swot.strengths?.length ? `
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:16px">
        <div style="background:#f0fdf4;border:1px solid #bbf7d0;border-radius:12px;padding:16px"><b style="color:#16a34a;font-size:11px">S — 강점</b><ul style="margin:8px 0 0;padding-left:16px">${(swot.strengths||[]).map(i=>`<li style="font-size:12px;color:#14532d;margin-bottom:4px">${i}</li>`).join('')}</ul></div>
        <div style="background:#fef2f2;border:1px solid #fecaca;border-radius:12px;padding:16px"><b style="color:#dc2626;font-size:11px">W — 약점</b><ul style="margin:8px 0 0;padding-left:16px">${(swot.weaknesses||[]).map(i=>`<li style="font-size:12px;color:#7f1d1d;margin-bottom:4px">${i}</li>`).join('')}</ul></div>
        <div style="background:#eff6ff;border:1px solid #bfdbfe;border-radius:12px;padding:16px"><b style="color:#2563eb;font-size:11px">O — 기회</b><ul style="margin:8px 0 0;padding-left:16px">${(swot.opportunities||[]).map(i=>`<li style="font-size:12px;color:#1e3a8a;margin-bottom:4px">${i}</li>`).join('')}</ul></div>
        <div style="background:#fefce8;border:1px solid #fef08a;border-radius:12px;padding:16px"><b style="color:#b45309;font-size:11px">T — 위협</b><ul style="margin:8px 0 0;padding-left:16px">${(swot.threats||[]).map(i=>`<li style="font-size:12px;color:#713f12;margin-bottom:4px">${i}</li>`).join('')}</ul></div>
      </div>` : '';

    return `<!DOCTYPE html>
<html lang="ko"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mailfolio 포트폴리오</title>
<style>*{box-sizing:border-box;margin:0;padding:0}body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#f9fafb;color:#111;line-height:1.6}
.page{max-width:860px;margin:0 auto;padding:48px 24px}.card{background:#fff;border:1px solid #e5e7eb;border-radius:20px;padding:32px;margin-bottom:24px;box-shadow:0 1px 4px rgba(0,0,0,.04)}</style></head>
<body><div class="page">
  <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:40px">
    <div><p style="font-size:11px;color:#9ca3af;font-family:monospace;margin-bottom:4px">MAILFOLIO PORTFOLIO</p>
    <h1 style="font-size:28px;font-weight:800">이메일이 증명하는 당신의 역량</h1></div>
    <div style="text-align:right"><div style="font-size:36px;font-weight:900;line-height:1">${g.grade}</div><div style="font-size:12px;color:#6b7280">${g.desc} · ${pScore.total || '-'}점</div></div>
  </div>
  ${summary?.narrative ? `<div class="card" style="background:#111;color:#fff"><p style="font-size:11px;color:#6b7280;font-family:monospace;margin-bottom:16px">포트폴리오 소개</p><p style="font-size:17px;line-height:1.8;font-weight:500">${summary.narrative}</p>${summary.overall_assessment ? `<p style="font-size:13px;color:#9ca3af;margin-top:16px;padding-top:16px;border-top:1px solid #374151">${summary.overall_assessment}</p>` : ''}</div>` : ''}
  <div class="card"><p style="font-size:11px;color:#9ca3af;font-family:monospace;margin-bottom:16px">핵심 역량</p><div style="display:flex;flex-wrap:wrap;align-items:center">${kws}</div></div>
  ${sectionItems ? `<div class="card"><p style="font-size:11px;color:#9ca3af;font-family:monospace;margin-bottom:16px">포트폴리오 섹션</p>${sectionItems}</div>` : ''}
  ${swot.strengths?.length ? `<div class="card"><p style="font-size:11px;color:#9ca3af;font-family:monospace;margin-bottom:8px">SWOT 분석</p>${swotHtml}</div>` : ''}
  ${checklist.length ? `<div class="card"><p style="font-size:11px;color:#9ca3af;font-family:monospace;margin-bottom:16px">포트폴리오 완성도</p>${checklist.map(c=>`<div style="display:flex;align-items:flex-start;gap:12px;margin-bottom:10px"><span style="color:${c.status==='strong'?'#16a34a':c.status==='weak'?'#d97706':'#dc2626'};font-weight:700;flex-shrink:0">${c.status==='strong'?'✓':c.status==='weak'?'△':'✕'}</span><div><b style="font-size:13px">${c.item}</b><p style="font-size:12px;color:#6b7280;margin-top:2px">${c.tip}</p></div></div>`).join('')}</div>` : ''}
  <div style="text-align:center;padding:32px;color:#9ca3af;font-size:12px;font-family:monospace">Generated by Mailfolio · ${new Date().toLocaleDateString('ko-KR')}</div>
</div></body></html>`;
  }

  function downloadHtml() {
    const html = buildHtmlExport();
    const blob = new Blob([html], { type: 'text/html;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'mailfolio-portfolio.html';
    a.click();
    URL.revokeObjectURL(url);
  }
</script>

<!-- 상세 모달 -->
{#if activeSection}
  <div class="fixed inset-0 z-50 flex items-center justify-center p-4">
    <button class="absolute inset-0 bg-black/60 backdrop-blur-sm" aria-label="닫기" on:click={closeSection}></button>
    <div class="relative bg-white rounded-[24px] w-full max-w-2xl max-h-[85vh] overflow-y-auto shadow-2xl">
      <div class="p-8">
        <!-- 모달 헤더 -->
        <div class="flex items-start justify-between mb-6">
          <div>
            <p class="text-[11px] font-mono text-gray-400 mb-1 tracking-widest">포트폴리오 섹션 상세</p>
            <h2 class="text-[22px] font-bold">{activeSection.title}</h2>
          </div>
          <button on:click={closeSection} class="p-2 hover:bg-gray-100 rounded-full transition-colors">
            <X class="w-5 h-5" />
          </button>
        </div>

        <!-- 섹션 설명 -->
        <div class="bg-gray-50 rounded-[16px] p-5 mb-5">
          <p class="text-[14px] text-gray-800 leading-[1.7]">{activeSection.description}</p>
        </div>

        <!-- 근거 -->
        {#if activeSection.evidence}
          <div class="mb-5">
            <p class="text-[11px] font-mono text-gray-400 mb-3 tracking-widest">이 섹션의 근거</p>
            <div class="border-l-4 border-black pl-4">
              <p class="text-[14px] text-gray-700 leading-[1.7]">{activeSection.evidence}</p>
            </div>
          </div>
        {/if}

        <!-- 왜 중요한가 -->
        {#if activeSection.why_important}
          <div class="mb-5">
            <p class="text-[11px] font-mono text-gray-400 mb-3 tracking-widest">채용 담당자 관점</p>
            <div class="bg-blue-50 border border-blue-100 rounded-[12px] p-4">
              <p class="text-[13px] text-blue-800 leading-[1.6]">{activeSection.why_important}</p>
            </div>
          </div>
        {/if}

        <!-- 스킬 신호 -->
        {#if activeSection.skill_signals?.length}
          <div class="mb-5">
            <p class="text-[11px] font-mono text-gray-400 mb-3 tracking-widest">관련 스킬</p>
            <div class="flex flex-wrap gap-2">
              {#each activeSection.skill_signals as skill}
                <span class="px-3 py-1.5 bg-gray-100 rounded-full text-[13px] font-medium text-black">{skill}</span>
              {/each}
            </div>
          </div>
        {/if}

        <!-- 근거 이메일 -->
        {#if activeSection.emails?.length}
          <div class="mb-5">
            <p class="text-[11px] font-mono text-gray-400 mb-3 tracking-widest">근거 이메일</p>
            <div class="space-y-2">
              {#each activeSection.emails as email}
                <div class="flex items-center gap-3 bg-gray-50 rounded-[10px] p-3">
                  <div class="w-2 h-2 rounded-full bg-black shrink-0"></div>
                  <p class="text-[13px] text-gray-700">{email}</p>
                </div>
              {/each}
            </div>
          </div>
        {/if}

        <!-- 바로 할 수 있는 것 -->
        {#if activeSection.action_items?.length}
          <div>
            <p class="text-[11px] font-mono text-gray-400 mb-3 tracking-widest">포트폴리오에 바로 추가하기</p>
            <div class="space-y-2">
              {#each activeSection.action_items as item, i}
                <div class="flex items-start gap-3 border border-gray-100 rounded-[12px] p-4">
                  <span class="w-6 h-6 rounded-full bg-black text-white flex items-center justify-center text-[11px] font-bold shrink-0 mt-0.5">{i+1}</span>
                  <p class="text-[13px] text-gray-700 leading-[1.5]">{item}</p>
                </div>
              {/each}
            </div>
          </div>
        {/if}
      </div>
    </div>
  </div>
{/if}

<div class="max-w-[960px] mx-auto px-6 py-12 animate-in fade-in duration-500">

  <!-- 헤더 -->
  <header class="mb-10 flex justify-between items-start gap-4">
    <div>
      <p class="text-[12px] font-bold text-gray-400 mb-1 tracking-widest">포트폴리오</p>
      <h1 class="text-[30px] font-bold tracking-tight mb-2">이메일이 증명하는 당신의 역량</h1>
      <p class="text-[14px] text-gray-500">각 섹션의 상세보기를 눌러 근거와 활용 방법을 확인하세요.</p>
    </div>
    <div class="flex flex-col items-end gap-2 shrink-0">
      <div class="flex items-center gap-2">
        <div class="inline-flex items-center gap-1.5 bg-gray-100 text-black px-3 py-1.5 rounded-full text-[13px] font-bold">
          <TrendingUp class="w-4 h-4 text-green-600" /> {growthLabel}
        </div>
        {#if grade}
          <div class="inline-flex items-center gap-2 {grade.bg} border px-3 py-1.5 rounded-full">
            <span class="text-[18px] font-black {grade.color}">{grade.grade}</span>
            <span class="text-[12px] font-bold {grade.color}">{grade.desc} · {pScore.total}점</span>
          </div>
        {/if}
      </div>
      <div class="flex gap-2">
        <button on:click={copyPortfolio}
          class="flex items-center gap-1.5 bg-gray-100 text-black px-3 py-1.5 rounded-full text-[12px] font-bold hover:bg-gray-200 transition-colors">
          {#if copied}<Check class="w-3 h-3 text-green-600" /> 복사됨{:else}<Copy class="w-3 h-3" /> 복사{/if}
        </button>
        <button on:click={downloadPortfolio}
          class="flex items-center gap-1.5 bg-gray-100 text-black px-3 py-1.5 rounded-full text-[12px] font-bold hover:bg-gray-200 transition-colors">
          <Download class="w-3 h-3" /> .md
        </button>
        <button on:click={downloadHtml}
          class="flex items-center gap-1.5 bg-black text-white px-3 py-1.5 rounded-full text-[12px] font-bold hover:bg-gray-800 transition-colors">
          <Download class="w-3 h-3" /> .html
        </button>
        <button on:click={() => window.print()}
          class="flex items-center gap-1.5 bg-gray-700 text-white px-3 py-1.5 rounded-full text-[12px] font-bold hover:bg-gray-600 transition-colors print:hidden">
          🖨 인쇄
        </button>
      </div>
    </div>
  </header>

  <!-- 내러티브 -->
  {#if summary?.narrative}
    <section class="bg-black text-white rounded-[24px] p-8 mb-8">
      <div class="flex items-center justify-between mb-4">
        <p class="text-[11px] font-mono text-gray-400 tracking-widest">포트폴리오 소개</p>
        {#if oneLinerBio}
          <span class="text-[11px] font-mono text-gray-500 border border-gray-700 px-3 py-1 rounded-full">{oneLinerBio}</span>
        {/if}
      </div>
      <p class="text-[17px] leading-[1.8] font-medium">{summary.narrative}</p>
      {#if summary.overall_assessment}
        <p class="text-[13px] text-gray-400 mt-5 pt-5 border-t border-gray-700 leading-[1.7]">{summary.overall_assessment}</p>
      {/if}
    </section>
  {/if}

  <!-- 포트폴리오 강도 점수 + 레이더 차트 -->
  {#if pScore.total}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-6">
      <p class="text-[11px] font-mono text-gray-400 mb-6 tracking-widest">포트폴리오 강도</p>
      <div class="flex items-start gap-8">
        <!-- 레이더 차트 -->
        <div class="shrink-0">
          <RadarChart scores={pScore} size={200} />
        </div>
        <!-- 점수 breakdown -->
        <div class="flex-1">
          <div class="flex items-baseline gap-2 mb-5">
            <span class="text-[52px] font-bold leading-none {scoreTextColor(pScore.total)}">{pScore.total}</span>
            <span class="text-[20px] text-gray-300 font-bold">/100</span>
          </div>
          <div class="space-y-3">
            {#each scoreCategories as cat}
              {@const val = pScore[cat.key] || 0}
              <div class="flex items-center gap-3">
                <span class="w-[72px] text-[12px] text-gray-500 shrink-0">{cat.label}</span>
                <div class="flex-1 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                  <div class="h-full rounded-full {scoreColor(val)}" style="width:{val}%"></div>
                </div>
                <span class="w-7 text-right text-[12px] font-mono {scoreTextColor(val)}">{val}</span>
              </div>
            {/each}
          </div>
          {#if pScore.rationale}
            <p class="text-[12px] text-gray-400 leading-[1.5] mt-4 pt-4 border-t border-gray-100">{pScore.rationale}</p>
          {/if}
        </div>
      </div>
    </section>
  {/if}

  <!-- 성장 예측 시뮬레이션 -->
  {#if growthProjection && growthProjection.ambitious > growthProjection.base}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-6">
      <p class="text-[11px] font-mono text-gray-400 mb-2 tracking-widest">성장 시뮬레이션</p>
      <h2 class="text-[18px] font-bold mb-6">포트폴리오 점수 향상 예측</h2>
      <div class="space-y-4">
        {#each [
          { label: '현재', score: growthProjection.base, color: 'bg-gray-400', desc: '현재 포트폴리오 상태' },
          { label: '최소', score: growthProjection.minimal, color: 'bg-blue-400', desc: '보완 필요 항목만 개선 시' },
          { label: '권장', score: growthProjection.medium, color: 'bg-green-500', desc: '보완 + 누락 절반 해결 시' },
          { label: '최대', score: growthProjection.ambitious, color: 'bg-black', desc: '모든 개선 항목 완료 시' },
        ] as scenario}
          <div class="flex items-center gap-4">
            <span class="w-10 text-[12px] font-bold text-gray-600 shrink-0">{scenario.label}</span>
            <div class="flex-1 relative">
              <div class="h-4 bg-gray-100 rounded-full overflow-hidden">
                <div
                  class="h-full {scenario.color} rounded-full transition-all duration-1000"
                  style="width:{scenario.score}%"
                ></div>
              </div>
            </div>
            <div class="flex items-center gap-2 shrink-0">
              <span class="text-[16px] font-black w-8 text-right {scenario.score >= 85 ? 'text-green-600' : scenario.score >= 70 ? 'text-blue-600' : 'text-gray-600'}">{scenario.score}</span>
              <span class="text-[10px] text-gray-400 w-[130px]">{scenario.desc}</span>
            </div>
          </div>
        {/each}
      </div>
      <p class="text-[12px] text-gray-400 mt-5 pt-4 border-t border-gray-100">
        권장 개선 시 최대 <strong class="text-black">+{growthProjection.ambitious - growthProjection.base}점</strong> 향상 가능합니다.
      </p>
    </section>
  {/if}

  <!-- 점수 히스토리 -->
  {#if scoreHistory.length >= 2}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-6">
      <div class="flex items-center gap-2 mb-6">
        <History class="w-4 h-4 text-gray-400" />
        <p class="text-[11px] font-mono text-gray-400 tracking-widest">점수 변화 기록</p>
      </div>
      <div class="flex items-end gap-2 h-[80px]">
        {#each scoreHistory as h, i}
          {@const maxH = Math.max(...scoreHistory.map(x => x.total))}
          {@const minH = Math.min(...scoreHistory.map(x => x.total))}
          {@const barH = maxH === minH ? 60 : Math.round(20 + ((h.total - minH) / (maxH - minH)) * 60)}
          {@const isLast = i === scoreHistory.length - 1}
          <div class="flex flex-col items-center gap-1 flex-1">
            <span class="text-[10px] font-mono {isLast ? 'text-black font-bold' : 'text-gray-400'}">{h.total}</span>
            <div class="w-full rounded-t-[4px] {isLast ? 'bg-black' : 'bg-gray-200'} transition-all" style="height:{barH}px"></div>
            <span class="text-[9px] text-gray-400 whitespace-nowrap">{h.date}</span>
          </div>
        {/each}
      </div>
      {#if scoreHistory.length >= 2 && scoreHistory[scoreHistory.length-1].total !== scoreHistory[scoreHistory.length-2].total}
        {@const delta = scoreHistory[scoreHistory.length-1].total - scoreHistory[scoreHistory.length-2].total}
        <p class="text-[12px] text-gray-500 mt-3 pt-3 border-t border-gray-100">
          직전 분석 대비 <strong class="{delta > 0 ? 'text-green-600' : 'text-red-500'}">{delta > 0 ? '+' : ''}{delta}점</strong>
        </p>
      {/if}
    </section>
  {/if}

  <!-- SWOT 분석 -->
  {#if swot.strengths?.length || swot.weaknesses?.length}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-6">
      <p class="text-[11px] font-mono text-gray-400 mb-6 tracking-widest">SWOT 분석</p>
      <div class="grid grid-cols-2 gap-4">
        <div class="bg-green-50 border border-green-100 rounded-[16px] p-5">
          <p class="text-[11px] font-mono text-green-600 mb-3 font-bold tracking-wide">S — 강점</p>
          <ul class="space-y-2">
            {#each (swot.strengths || []) as item}
              <li class="text-[13px] text-green-900 flex items-start gap-2"><span class="mt-1 shrink-0 w-1.5 h-1.5 rounded-full bg-green-500"></span>{item}</li>
            {/each}
          </ul>
        </div>
        <div class="bg-red-50 border border-red-100 rounded-[16px] p-5">
          <p class="text-[11px] font-mono text-red-600 mb-3 font-bold tracking-wide">W — 약점</p>
          <ul class="space-y-2">
            {#each (swot.weaknesses || []) as item}
              <li class="text-[13px] text-red-900 flex items-start gap-2"><span class="mt-1 shrink-0 w-1.5 h-1.5 rounded-full bg-red-400"></span>{item}</li>
            {/each}
          </ul>
        </div>
        <div class="bg-blue-50 border border-blue-100 rounded-[16px] p-5">
          <p class="text-[11px] font-mono text-blue-600 mb-3 font-bold tracking-wide">O — 기회</p>
          <ul class="space-y-2">
            {#each (swot.opportunities || []) as item}
              <li class="text-[13px] text-blue-900 flex items-start gap-2"><span class="mt-1 shrink-0 w-1.5 h-1.5 rounded-full bg-blue-500"></span>{item}</li>
            {/each}
          </ul>
        </div>
        <div class="bg-yellow-50 border border-yellow-100 rounded-[16px] p-5">
          <p class="text-[11px] font-mono text-yellow-700 mb-3 font-bold tracking-wide">T — 위협</p>
          <ul class="space-y-2">
            {#each (swot.threats || []) as item}
              <li class="text-[13px] text-yellow-900 flex items-start gap-2"><span class="mt-1 shrink-0 w-1.5 h-1.5 rounded-full bg-yellow-500"></span>{item}</li>
            {/each}
          </ul>
        </div>
      </div>
    </section>
  {/if}

  <!-- 커뮤니케이션 패턴 -->
  {#if commPattern.dominant_type}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-6">
      <p class="text-[11px] font-mono text-gray-400 mb-4 tracking-widest">커뮤니케이션 패턴</p>
      <div class="flex items-center gap-4 mb-5">
        <div class="w-14 h-14 rounded-full bg-black text-white flex items-center justify-center text-[22px] font-bold shrink-0">
          {commPattern.dominant_type?.[0] || '?'}
        </div>
        <div>
          <h3 class="text-[18px] font-bold">{commPattern.dominant_type}</h3>
          <p class="text-[13px] text-gray-500">{commPattern.content_focus || ''}</p>
        </div>
        {#if commPattern.collaboration_score}
          <div class="ml-auto text-right">
            <span class="text-[28px] font-bold text-black">{commPattern.collaboration_score}</span>
            <p class="text-[11px] text-gray-400">협업 점수</p>
          </div>
        {/if}
      </div>
      {#if commPattern.response_style}
        <p class="text-[14px] text-gray-700 leading-[1.6] mb-4">{commPattern.response_style}</p>
      {/if}
      {#if commPattern.key_collaborators?.length}
        <div>
          <p class="text-[11px] font-mono text-gray-400 mb-2">주요 협업 영역</p>
          <div class="flex flex-wrap gap-2">
            {#each commPattern.key_collaborators as collab}
              <span class="px-3 py-1 bg-gray-100 rounded-full text-[12px] font-medium">{collab}</span>
            {/each}
          </div>
        </div>
      {/if}
    </section>
  {/if}

  <!-- 포트폴리오 완성도 체크리스트 -->
  {#if checklist.length > 0}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-6">
      <div class="flex items-start justify-between mb-6">
        <div>
          <p class="text-[11px] font-mono text-gray-400 mb-1 tracking-widest">포트폴리오 완성도</p>
          <h2 class="text-[18px] font-bold">체크리스트</h2>
        </div>
        <!-- 요약 badges -->
        <div class="flex gap-2">
          <span class="flex items-center gap-1 px-3 py-1 bg-green-50 border border-green-200 rounded-full text-[12px] font-bold text-green-700">
            ✓ {checklistSummary.strong}
          </span>
          {#if checklistSummary.weak > 0}
            <span class="flex items-center gap-1 px-3 py-1 bg-yellow-50 border border-yellow-200 rounded-full text-[12px] font-bold text-yellow-700">
              △ {checklistSummary.weak}
            </span>
          {/if}
          {#if checklistSummary.missing > 0}
            <span class="flex items-center gap-1 px-3 py-1 bg-red-50 border border-red-200 rounded-full text-[12px] font-bold text-red-700">
              ✕ {checklistSummary.missing}
            </span>
          {/if}
        </div>
      </div>

      <!-- 완성도 프로그레스바 -->
      <div class="mb-6">
        <div class="flex items-center gap-2 mb-2">
          <div class="flex-1 h-2 bg-gray-100 rounded-full overflow-hidden flex">
            <div class="h-full bg-green-500 transition-all duration-700" style="width:{(checklistSummary.strong / checklistSummary.total) * 100}%"></div>
            <div class="h-full bg-yellow-400 transition-all duration-700" style="width:{(checklistSummary.weak / checklistSummary.total) * 100}%"></div>
            <div class="h-full bg-red-400 transition-all duration-700" style="width:{(checklistSummary.missing / checklistSummary.total) * 100}%"></div>
          </div>
          <span class="text-[13px] font-bold text-gray-700">{Math.round((checklistSummary.strong / checklistSummary.total) * 100)}%</span>
        </div>
        <p class="text-[12px] text-gray-400">{checklistSummary.total}개 항목 중 {checklistSummary.strong}개 충족</p>
      </div>

      <div class="grid sm:grid-cols-2 gap-3">
        {#each checklist as item}
          {@const meta = checklistStatusMeta[item.status] || checklistStatusMeta.weak}
          <div class="flex items-start gap-3 {meta.bg} border {meta.border} rounded-[14px] p-4">
            <span class="w-6 h-6 {meta.iconBg} text-white rounded-full flex items-center justify-center text-[12px] font-bold shrink-0 mt-0.5">
              {meta.icon}
            </span>
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2 mb-1">
                <span class="text-[13px] font-bold text-gray-900">{item.item}</span>
                <span class="text-[10px] {meta.text} font-medium">{meta.label}</span>
              </div>
              <p class="text-[12px] text-gray-600 leading-[1.4]">{item.tip}</p>
            </div>
          </div>
        {/each}
      </div>
    </section>
  {/if}

  <!-- 다음 등급 달성 로드맵 -->
  {#if nextGradeTarget && nextGradeTarget.fixes.length > 0}
    <section class="bg-black text-white rounded-[24px] p-8 mb-6">
      <div class="flex items-start justify-between mb-4">
        <div>
          <p class="text-[11px] font-mono text-gray-400 mb-1 tracking-widest">성장 로드맵</p>
          <h2 class="text-[18px] font-bold">등급 {grade.grade} → {nextGradeTarget.grade} 달성하기</h2>
        </div>
        <div class="text-right">
          <span class="text-[32px] font-black text-white leading-none">+{nextGradeTarget.needed}</span>
          <p class="text-[11px] text-gray-400 mt-1">점 필요</p>
        </div>
      </div>
      <div class="space-y-3 mt-5">
        {#each nextGradeTarget.fixes as fix, i}
          <div class="flex items-start gap-3 bg-white/10 rounded-[12px] p-4">
            <span class="w-6 h-6 rounded-full bg-white text-black flex items-center justify-center text-[11px] font-black shrink-0 mt-0.5">{i+1}</span>
            <div>
              <p class="text-[13px] font-bold text-white mb-0.5">{fix.item}</p>
              <p class="text-[12px] text-gray-300 leading-[1.4]">{fix.tip}</p>
            </div>
          </div>
        {/each}
      </div>
    </section>
  {/if}

  <div class="grid md:grid-cols-[1fr_300px] gap-6">

    <!-- 왼쪽: 포트폴리오 섹션들 -->
    <div class="space-y-4">
      <p class="text-[11px] font-mono text-gray-400 tracking-widest mb-2">포트폴리오 섹션</p>

      {#if sections.length > 0}
        {#each sections as section, i}
          <div class="bg-white border border-gray-100 rounded-[20px] p-6 shadow-sm hover:shadow-md transition-shadow border-l-4 {sectionColors[i % sectionColors.length]}">
            <div class="flex items-start justify-between gap-4">
              <div class="flex-1">
                <h3 class="text-[17px] font-bold mb-2">{section.title}</h3>
                <p class="text-[13px] text-gray-600 leading-[1.6] mb-3">{section.description}</p>

                <!-- 스킬 태그 -->
                {#if section.skill_signals?.length}
                  <div class="flex flex-wrap gap-1.5 mb-3">
                    {#each section.skill_signals.slice(0, 4) as skill}
                      <span class="px-2 py-0.5 bg-gray-100 rounded-full text-[11px] text-gray-600">{skill}</span>
                    {/each}
                  </div>
                {/if}

                <!-- 근거 미리보기 -->
                {#if section.evidence}
                  <p class="text-[12px] text-gray-400 leading-[1.5] line-clamp-2">{section.evidence}</p>
                {/if}
              </div>
              <button
                on:click={() => openSection(section)}
                class="shrink-0 flex items-center gap-1 bg-black text-white px-4 py-2 rounded-full text-[12px] font-bold hover:bg-gray-800 transition-colors"
              >
                상세보기 <ChevronRight class="w-3 h-3" />
              </button>
            </div>
          </div>
        {/each}
      {:else}
        <div class="bg-gray-50 border border-gray-100 rounded-[20px] p-8 text-center">
          <p class="text-[14px] text-gray-500">분석 결과에서 포트폴리오 섹션을 불러오지 못했습니다.</p>
          <button on:click={onBack} class="mt-4 text-[13px] text-black underline">다시 분석하기</button>
        </div>
      {/if}

      <!-- 성장 기회 -->
      {#if growthOpps.length > 0}
        <div class="bg-white border border-gray-100 rounded-[20px] p-6 shadow-sm mt-6">
          <p class="text-[11px] font-mono text-gray-400 mb-4 tracking-widest">성장 기회</p>
          <div class="space-y-3">
            {#each growthOpps as opp}
              <div class="border border-gray-100 rounded-[12px] p-4">
                <div class="flex items-center justify-between mb-1">
                  <span class="font-semibold text-[14px]">{opp.area}</span>
                  <span class="text-[10px] px-2 py-0.5 rounded-full {opp.timeline?.includes('단기') ? 'bg-green-100 text-green-700' : opp.timeline?.includes('중기') ? 'bg-blue-100 text-blue-700' : 'bg-purple-100 text-purple-700'}">{opp.timeline}</span>
                </div>
                {#if opp.description}
                  <p class="text-[12px] text-gray-500 mb-1">{opp.description}</p>
                {/if}
                <p class="text-[13px] text-gray-700">→ {opp.action}</p>
              </div>
            {/each}
          </div>
        </div>
      {/if}
    </div>

    <!-- 오른쪽: 강점 + 키워드 -->
    <div class="space-y-4">

      <!-- 이력서용 수치 요약 -->
      {#if resumeMetrics}
        <section class="bg-white border border-gray-100 rounded-[20px] p-6 shadow-sm">
          <div class="flex items-center justify-between mb-3">
            <p class="text-[11px] font-mono text-gray-400 tracking-widest">이력서 수치</p>
            <button on:click={copyMetrics} class="text-[11px] text-gray-500 hover:text-black flex items-center gap-1">
              {#if copiedMetrics}<Check class="w-3 h-3 text-green-500" /> 복사됨{:else}<Copy class="w-3 h-3" /> 복사{/if}
            </button>
          </div>
          <pre class="text-[12px] text-gray-700 bg-gray-50 rounded-[10px] p-3 whitespace-pre-wrap leading-[1.6] font-sans">{resumeMetrics}</pre>
        </section>
      {/if}

      <!-- 핵심 역량 (워드 클라우드 + 바) -->
      {#if keywordList.length}
        <section class="bg-white border border-gray-100 rounded-[20px] p-6 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-4 tracking-widest">핵심 역량</p>
          <!-- 워드 클라우드 -->
          <div class="flex flex-wrap gap-2 items-center mb-5 min-h-[60px]">
            {#each keywordList as kw, i}
              {@const sz = kw.weight >= 85 ? 'text-[20px]' : kw.weight >= 70 ? 'text-[16px]' : kw.weight >= 55 ? 'text-[13px]' : 'text-[11px]'}
              {@const op = kw.weight >= 85 ? 'opacity-100' : kw.weight >= 70 ? 'opacity-80' : kw.weight >= 55 ? 'opacity-60' : 'opacity-40'}
              <span class="{sz} {op} font-bold text-black cursor-default select-none tracking-tight">{kw.label}</span>
            {/each}
          </div>
          <!-- 강도 바 -->
          <div class="space-y-2 pt-4 border-t border-gray-100">
            {#each keywordList as kw}
              <div class="flex items-center gap-3">
                <span class="w-[90px] text-[11px] text-gray-500 truncate shrink-0">{kw.label}</span>
                <div class="flex-1 h-1 bg-gray-100 rounded-full overflow-hidden">
                  <div class="h-full bg-black rounded-full" style="width:{kw.weight}%"></div>
                </div>
                <span class="w-7 text-right text-[10px] font-mono text-gray-400">{kw.weight}</span>
              </div>
            {/each}
          </div>
        </section>
      {/if}

      <!-- 강점 -->
      {#if strengths.length > 0}
        <section class="bg-white border border-gray-100 rounded-[20px] p-6 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-4 tracking-widest">발견된 강점</p>
          <div class="space-y-4">
            {#each strengths as s, i}
              <div>
                <div class="flex items-center gap-2 mb-1">
                  <span class="w-5 h-5 rounded-full bg-black text-white flex items-center justify-center text-[10px] font-bold">{i+1}</span>
                  <h4 class="font-bold text-[14px]">{getStrengthTitle(s)}</h4>
                </div>
                {#if getStrengthDesc(s)}
                  <p class="text-[12px] text-gray-600 leading-[1.5] ml-7 mb-1">{getStrengthDesc(s)}</p>
                {/if}
                {#if getStrengthEvidence(s)}
                  <p class="text-[11px] text-gray-400 leading-[1.4] ml-7">근거: {getStrengthEvidence(s)}</p>
                {/if}
                {#if i < strengths.length - 1}
                  <div class="border-b border-gray-100 mt-4"></div>
                {/if}
              </div>
            {/each}
          </div>
        </section>
      {/if}

      <!-- 성장 트렌드 요약 -->
      {#if growthTrend}
        <section class="bg-white border border-gray-100 rounded-[20px] p-6 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-3 tracking-widest">이달 하이라이트</p>
          {#if growthTrend.highlight}
            <p class="text-[14px] font-semibold text-black mb-3">{growthTrend.highlight}</p>
          {/if}
          {#if growthTrend.recommendation}
            <p class="text-[12px] text-gray-500 leading-[1.5]">{growthTrend.recommendation}</p>
          {/if}
        </section>
      {/if}

      <!-- 이메일 서명 -->
      {#if keywordList.length > 0}
        <section class="bg-white border border-gray-100 rounded-[20px] p-6 shadow-sm">
          <div class="flex items-center justify-between mb-3">
            <p class="text-[11px] font-mono text-gray-400 tracking-widest">이메일 서명</p>
            <button on:click={copySignature} class="text-[11px] text-gray-500 hover:text-black flex items-center gap-1">
              {#if copiedSig}<Check class="w-3 h-3 text-green-500" /> 복사됨{:else}<Copy class="w-3 h-3" /> 복사{/if}
            </button>
          </div>
          <pre class="text-[11px] font-mono text-gray-600 bg-gray-50 rounded-[10px] p-3 whitespace-pre-wrap leading-[1.5]">{buildEmailSignature()}</pre>
        </section>
      {/if}

      <!-- 커리어 타임라인 (미니) -->
      {#if careerTimeline.length > 0}
        <section class="bg-white border border-gray-100 rounded-[20px] p-6 shadow-sm">
          <p class="text-[11px] font-mono text-gray-400 mb-4 tracking-widest">커리어 타임라인</p>
          <div class="relative">
            <div class="absolute left-2 top-1 bottom-1 w-px bg-gray-200"></div>
            <div class="space-y-4 pl-7">
              {#each careerTimeline as item}
                {@const dotColors = { project: 'bg-violet-500', collaboration: 'bg-blue-500', learning: 'bg-green-500', achievement: 'bg-yellow-500' }}
                <div class="relative">
                  <div class="absolute -left-[22px] top-1 w-3 h-3 rounded-full {dotColors[item.type] || 'bg-gray-400'} ring-2 ring-white"></div>
                  <p class="text-[10px] font-mono text-gray-400 mb-0.5">{item.period}</p>
                  <p class="text-[13px] font-bold text-gray-900 leading-tight">{item.milestone}</p>
                </div>
              {/each}
            </div>
          </div>
        </section>
      {/if}

    </div>
  </div>

  <!-- 하단 버튼 -->
  <div class="flex gap-4 mt-8 pb-20 print:hidden">
    <button on:click={onBack} class="flex items-center gap-2 text-[14px] text-gray-500 hover:text-black transition-colors">
      <ArrowRight class="w-4 h-4 rotate-180" /> 대시보드로
    </button>
  </div>

</div>

<style>
  @media print {
    :global(aside) { display: none !important; }
    :global(.print\:hidden) { display: none !important; }
    :global(body) { background: white !important; }
    :global(.bg-\[#f9fafb\]) { background: white !important; }
    :global(.overflow-auto) { overflow: visible !important; }
    :global(.flex-1) { width: 100% !important; }
    :global(main) { width: 100% !important; }
    :global(section) { break-inside: avoid; }
    :global(.shadow-sm), :global(.shadow-2xl) { box-shadow: none !important; }
  }
</style>
