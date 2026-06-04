<script>
  import { ArrowRight, ExternalLink, BookOpen, Newspaper, Briefcase, Sparkles, ChevronRight, Calendar, Zap, TrendingUp, Copy, Check, Github, Linkedin, MessageSquare, FileText } from 'lucide-svelte';

  export let coaching;
  export let onBack;

  const levelColor = {
    '입문': 'bg-green-50 text-green-700 border-green-200',
    '중급': 'bg-blue-50 text-blue-700 border-blue-200',
    '고급': 'bg-purple-50 text-purple-700 border-purple-200',
  };

  const weekLabel = { 1: '1주차', 2: '2주차', 4: '1개월', 8: '2개월', 12: '3개월' };

  let copiedReadme = false;
  let copiedLinkedin = false;
  let copiedCoverLetter = false;

  async function copyText(text, which) {
    await navigator.clipboard.writeText(text);
    if (which === 'readme') { copiedReadme = true; setTimeout(() => copiedReadme = false, 2000); }
    else if (which === 'linkedin') { copiedLinkedin = true; setTimeout(() => copiedLinkedin = false, 2000); }
    else if (which === 'cover') { copiedCoverLetter = true; setTimeout(() => copiedCoverLetter = false, 2000); }
  }

  function buildCoverLetterText(cl) {
    if (!cl) return '';
    return [cl.opening, '', cl.strengths_paragraph, '', cl.growth_paragraph, '', cl.closing].join('\n');
  }

  const AP_KEY = 'mailfolio_action_plan';
  const SK_KEY = 'mailfolio_skills';

  function loadSet(key) {
    try { return new Set(JSON.parse(localStorage.getItem(key) || '[]')); } catch { return new Set(); }
  }
  function saveSet(key, s) {
    try { localStorage.setItem(key, JSON.stringify([...s])); } catch {}
  }

  let checkedActionPlan = loadSet(AP_KEY);
  let checkedSkills = loadSet(SK_KEY);

  function toggleActionPlan(i) {
    const next = new Set(checkedActionPlan);
    if (next.has(i)) next.delete(i); else next.add(i);
    checkedActionPlan = next;
    saveSet(AP_KEY, next);
  }

  function toggleSkill(skill) {
    const next = new Set(checkedSkills);
    if (next.has(skill)) next.delete(skill); else next.add(skill);
    checkedSkills = next;
    saveSet(SK_KEY, next);
  }

  $: actionPlanProgress = coaching.action_plan?.length
    ? Math.round((checkedActionPlan.size / coaching.action_plan.length) * 100) : 0;

  $: careerReadiness = (() => {
    const gaps = coaching.skill_gap || [];
    if (!gaps.length) return null;
    const avg = gaps.reduce((s, g) => s + Math.round((g.current / g.required) * 100), 0) / gaps.length;
    return Math.round(avg);
  })();

  $: commPattern = coaching._summary?.communication_patterns || {};
  $: commTips = (() => {
    const type = commPattern.dominant_type || '';
    const tips = {
      '협업자': [
        '이메일 제목에 액션 아이템을 명확히 포함하세요: "[결정 필요] ..." 형식',
        '협업 이메일은 항상 다음 단계(Next Steps)를 명시하세요',
        '주요 결정 사항은 이메일로 정리하여 문서화 습관을 만드세요',
      ],
      '독립실행형': [
        '팀과의 공유 포인트를 정기적으로 설정해 보이는 기여를 만드세요',
        '진행 상황을 주간 업데이트 이메일로 공유하면 가시성이 높아집니다',
        '협업 프로젝트에서 명확한 책임 분담을 이메일로 확인하세요',
      ],
      '학습자': [
        '학습한 내용을 팀 뉴스레터나 TIL(Today I Learned) 이메일로 공유하세요',
        '질문 이메일 작성 시 이미 시도한 것을 먼저 언급하면 전문성이 드러납니다',
        '관련 링크나 자료를 정리하여 공유하는 습관이 팀에서 신뢰를 높입니다',
      ],
      '관리자': [
        '팀원에게 구체적인 인정(Recognition)을 이메일로 표현하세요',
        '의사결정 배경을 이메일에 포함하면 팀의 이해도가 높아집니다',
        '회의 전 안건을 이메일로 공유하여 준비된 팀 문화를 만드세요',
      ],
    };
    return tips[type] || tips['협업자'];
  })();
</script>

<div class="max-w-4xl mx-auto px-6 py-12">
  <button on:click={onBack} class="text-gray-400 flex items-center gap-1 mb-8 hover:text-black transition-colors text-[14px]">
    <ArrowRight class="w-4 h-4 rotate-180" /> 대시보드로
  </button>

  <header class="mb-10 flex items-start justify-between gap-6">
    <div>
      <div class="inline-flex items-center gap-2 bg-black text-white px-4 py-1.5 rounded-full text-[13px] font-medium mb-4">
        <Sparkles class="w-4 h-4" /> AI 커리어 코칭
      </div>
      <h1 class="text-[32px] font-bold leading-tight mb-2">맞춤 커리어 가이드</h1>
      <p class="text-gray-500 text-[16px]">이메일 분석을 바탕으로 AI가 설계한 성장 로드맵입니다.</p>
    </div>
    {#if careerReadiness !== null}
      <div class="shrink-0 bg-white border border-gray-100 rounded-[20px] p-5 shadow-sm text-center min-w-[110px]">
        <p class="text-[40px] font-black leading-none {careerReadiness >= 70 ? 'text-green-600' : careerReadiness >= 50 ? 'text-yellow-600' : 'text-red-500'}">{careerReadiness}%</p>
        <p class="text-[11px] font-mono text-gray-400 mt-1">커리어 준비도</p>
      </div>
    {/if}
  </header>

  <!-- 성장 메시지 -->
  {#if coaching.growth_message}
    <div class="bg-black text-white rounded-[24px] p-8 mb-10">
      <p class="text-[11px] font-mono text-gray-400 mb-4 tracking-widest">AI 메시지</p>
      <p class="text-[17px] leading-[1.7] font-medium">{coaching.growth_message}</p>
    </div>
  {/if}

  <!-- 액션 플랜 -->
  {#if coaching.action_plan?.length}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-8">
      <div class="flex items-center justify-between mb-6">
        <div class="flex items-center gap-2">
          <Calendar class="w-5 h-5" />
          <h2 class="text-[20px] font-bold">단계별 액션 플랜</h2>
        </div>
        <div class="flex items-center gap-2">
          <div class="w-[80px] h-1.5 bg-gray-100 rounded-full overflow-hidden">
            <div class="h-full bg-green-500 rounded-full transition-all duration-500" style="width:{actionPlanProgress}%"></div>
          </div>
          <span class="text-[12px] font-mono text-gray-500">{checkedActionPlan.size}/{coaching.action_plan.length}</span>
        </div>
      </div>
      <div class="relative">
        <div class="absolute left-4 top-0 bottom-0 w-px bg-gray-200"></div>
        <div class="space-y-6 pl-10">
          {#each coaching.action_plan as step, i}
            <div class="relative">
              <button
                on:click={() => toggleActionPlan(i)}
                class="absolute -left-[34px] w-7 h-7 rounded-full transition-colors {checkedActionPlan.has(i) ? 'bg-green-500' : 'bg-black'} text-white flex items-center justify-center text-[11px] font-bold"
              >{checkedActionPlan.has(i) ? '✓' : i + 1}</button>
              <div class="border border-gray-100 rounded-[14px] p-4 transition-opacity {checkedActionPlan.has(i) ? 'opacity-50' : ''}">
                <div class="flex items-center gap-2 mb-1">
                  <span class="text-[11px] font-mono text-gray-400">{weekLabel[step.week] || step.week + '주차'}</span>
                  {#if step.goal}
                    <span class="text-[11px] px-2 py-0.5 bg-gray-100 rounded-full text-gray-600">{step.goal}</span>
                  {/if}
                </div>
                <p class="text-[14px] font-semibold {checkedActionPlan.has(i) ? 'line-through text-gray-400' : 'text-black'}">{step.action}</p>
              </div>
            </div>
          {/each}
        </div>
      </div>
    </section>
  {/if}

  <!-- 스킬 갭 분석 -->
  {#if coaching.skill_gap?.length}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-8">
      <div class="flex items-center gap-2 mb-2">
        <TrendingUp class="w-5 h-5" />
        <h2 class="text-[20px] font-bold">스킬 갭 분석</h2>
      </div>
      <p class="text-[13px] text-gray-500 mb-6">현재 수준과 목표 직무 요구 수준 비교</p>
      <div class="space-y-5">
        {#each coaching.skill_gap as gap}
          {@const pct = Math.round((gap.current / gap.required) * 100)}
          <div>
            <div class="flex items-center justify-between mb-1.5">
              <div>
                <span class="text-[14px] font-bold text-gray-900">{gap.skill}</span>
                <span class="ml-2 text-[11px] text-gray-400 font-mono">← {gap.for_role}</span>
              </div>
              <span class="text-[12px] font-mono text-gray-500">{gap.current} / {gap.required}</span>
            </div>
            <!-- 이중 바: 회색=목표, 색상=현재 -->
            <div class="relative h-3 bg-gray-100 rounded-full overflow-hidden mb-1.5">
              <div
                class="absolute inset-y-0 left-0 rounded-full transition-all duration-700 {pct >= 80 ? 'bg-green-500' : pct >= 55 ? 'bg-yellow-400' : 'bg-red-400'}"
                style="width:{gap.current}%"
              ></div>
              <!-- 목표선 -->
              <div class="absolute inset-y-0 w-0.5 bg-gray-600 opacity-50" style="left:{gap.required}%"></div>
            </div>
            <p class="text-[12px] text-gray-500 leading-[1.4]">→ {gap.how_to_close}</p>
          </div>
        {/each}
      </div>
    </section>
  {/if}

  <!-- 추천 직무 -->
  <section class="mb-8">
    <div class="flex items-center gap-2 mb-6">
      <Briefcase class="w-5 h-5" />
      <h2 class="text-[20px] font-bold">추천 직무</h2>
    </div>
    <div class="space-y-4">
      {#each coaching.job_recommendations || [] as job, i}
        <div class="bg-white border border-gray-100 rounded-[20px] p-6 shadow-sm">
          <div class="flex items-start gap-4">
            <div class="w-10 h-10 rounded-full bg-black text-white flex items-center justify-center font-bold text-[15px] shrink-0">
              {i + 1}
            </div>
            <div class="flex-1">
              <div class="flex items-center justify-between mb-2">
                <h3 class="text-[17px] font-bold">{job.title}</h3>
                <span class="text-[14px] font-bold text-black">{job.match_score}%</span>
              </div>
              <div class="w-full bg-gray-100 h-1.5 rounded-full mb-3">
                <div class="bg-black h-full rounded-full" style="width:{job.match_score}%"></div>
              </div>
              <p class="text-[13px] text-gray-600 leading-[1.6] mb-2">{job.reason}</p>
              {#if job.key_fit}
                <div class="flex items-center gap-2 mt-2 pt-2 border-t border-gray-100">
                  <Zap class="w-3.5 h-3.5 text-yellow-500 shrink-0" />
                  <p class="text-[12px] text-gray-500 font-medium">{job.key_fit}</p>
                </div>
              {/if}
              {#if job.matching_skills?.length || job.missing_skills?.length}
                <div class="grid grid-cols-2 gap-3 mt-3 pt-3 border-t border-gray-100">
                  {#if job.matching_skills?.length}
                    <div>
                      <p class="text-[10px] font-mono text-green-600 mb-1.5">보유 스킬</p>
                      <div class="flex flex-wrap gap-1">
                        {#each job.matching_skills as s}
                          <span class="text-[10px] px-2 py-0.5 bg-green-50 text-green-700 rounded-full">{s}</span>
                        {/each}
                      </div>
                    </div>
                  {/if}
                  {#if job.missing_skills?.length}
                    <div>
                      <p class="text-[10px] font-mono text-red-500 mb-1.5">보완 필요</p>
                      <div class="flex flex-wrap gap-1">
                        {#each job.missing_skills as s}
                          <span class="text-[10px] px-2 py-0.5 bg-red-50 text-red-600 rounded-full">{s}</span>
                        {/each}
                      </div>
                    </div>
                  {/if}
                </div>
              {/if}
            </div>
          </div>
        </div>
      {/each}
    </div>
  </section>

  <!-- 학습 추천 스킬 -->
  <section class="mb-8">
    <div class="flex items-center gap-2 mb-6">
      <BookOpen class="w-5 h-5" />
      <h2 class="text-[20px] font-bold">추천 학습 스킬</h2>
    </div>
    <div class="grid md:grid-cols-2 gap-4">
      {#each coaching.skill_recommendations || [] as skill}
        <div class="bg-white border border-gray-100 rounded-[20px] p-6 shadow-sm {checkedSkills.has(skill.skill) ? 'opacity-60' : ''}">
          <div class="flex items-start justify-between mb-3">
            <div class="flex items-center gap-2">
              <button
                on:click={() => toggleSkill(skill.skill)}
                class="w-5 h-5 rounded border-2 flex items-center justify-center text-[11px] transition-colors shrink-0 {checkedSkills.has(skill.skill) ? 'bg-green-500 border-green-500 text-white' : 'border-gray-300 hover:border-gray-500'}"
              >{checkedSkills.has(skill.skill) ? '✓' : ''}</button>
              <h3 class="text-[16px] font-bold {checkedSkills.has(skill.skill) ? 'line-through text-gray-400' : ''}">{skill.skill}</h3>
            </div>
            <span class="text-[11px] font-semibold px-2 py-0.5 rounded-full border {levelColor[skill.level] || 'bg-gray-50 text-gray-600 border-gray-200'}">
              {skill.level}
            </span>
          </div>
          <p class="text-[13px] text-gray-600 leading-[1.6] mb-3">{skill.reason}</p>
          {#if skill.expected_impact}
            <div class="bg-gray-50 rounded-[10px] p-3 mb-3">
              <p class="text-[11px] font-mono text-gray-400 mb-1">기대 효과</p>
              <p class="text-[12px] text-gray-700">{skill.expected_impact}</p>
            </div>
          {/if}
          {#if skill.resource}
            <div class="flex items-center gap-1.5 text-[12px] font-medium text-black">
              <ChevronRight class="w-3 h-3 shrink-0" />
              <span>{skill.resource}</span>
            </div>
          {/if}
        </div>
      {/each}
    </div>
  </section>

  <!-- GitHub README 초안 -->
  {#if coaching.github_readme}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-8">
      <div class="flex items-center justify-between mb-4">
        <div class="flex items-center gap-2">
          <Github class="w-5 h-5" />
          <h2 class="text-[20px] font-bold">GitHub 프로필 README 초안</h2>
        </div>
        <button
          on:click={() => copyText(coaching.github_readme, 'readme')}
          class="flex items-center gap-1.5 bg-gray-100 text-black px-3 py-1.5 rounded-full text-[12px] font-bold hover:bg-gray-200 transition-colors"
        >
          {#if copiedReadme}<Check class="w-3 h-3 text-green-600" /> 복사됨{:else}<Copy class="w-3 h-3" /> 복사{/if}
        </button>
      </div>
      <p class="text-[12px] text-gray-400 mb-4">GitHub 프로필 저장소(username/username)의 README.md에 붙여넣기하세요.</p>
      <pre class="bg-gray-50 border border-gray-200 rounded-[14px] p-5 text-[12px] font-mono text-gray-700 leading-[1.6] overflow-x-auto whitespace-pre-wrap">{coaching.github_readme}</pre>
    </section>
  {/if}

  <!-- LinkedIn 자기소개 초안 -->
  {#if coaching.linkedin_about}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-8">
      <div class="flex items-center justify-between mb-4">
        <div class="flex items-center gap-2">
          <Linkedin class="w-5 h-5" />
          <h2 class="text-[20px] font-bold">LinkedIn 자기소개 초안</h2>
        </div>
        <button
          on:click={() => copyText(coaching.linkedin_about, 'linkedin')}
          class="flex items-center gap-1.5 bg-gray-100 text-black px-3 py-1.5 rounded-full text-[12px] font-bold hover:bg-gray-200 transition-colors"
        >
          {#if copiedLinkedin}<Check class="w-3 h-3 text-green-600" /> 복사됨{:else}<Copy class="w-3 h-3" /> 복사{/if}
        </button>
      </div>
      <p class="text-[12px] text-gray-400 mb-4">LinkedIn 프로필 편집 → 자기 소개 섹션에 붙여넣기하세요.</p>
      <div class="bg-blue-50 border border-blue-100 rounded-[14px] p-5 text-[14px] text-blue-900 leading-[1.7] whitespace-pre-line">{coaching.linkedin_about}</div>
    </section>
  {/if}

  <!-- 예상 인터뷰 질문 -->
  {#if coaching.interview_questions?.length}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-8">
      <div class="flex items-center gap-2 mb-2">
        <MessageSquare class="w-5 h-5" />
        <h2 class="text-[20px] font-bold">예상 인터뷰 질문</h2>
      </div>
      <p class="text-[13px] text-gray-500 mb-6">포트폴리오 분석을 바탕으로 예상되는 면접 질문과 답변 힌트입니다.</p>
      <div class="space-y-4">
        {#each coaching.interview_questions as q, i}
          <div class="border border-gray-100 rounded-[16px] p-5">
            <div class="flex items-start gap-3">
              <span class="w-7 h-7 rounded-full bg-black text-white flex items-center justify-center text-[12px] font-bold shrink-0 mt-0.5">Q</span>
              <div>
                <p class="text-[15px] font-semibold text-gray-900 mb-3">{q.question}</p>
                <div class="bg-gray-50 border border-gray-100 rounded-[10px] p-4">
                  <p class="text-[11px] font-mono text-gray-400 mb-1">답변 힌트</p>
                  <p class="text-[13px] text-gray-600 leading-[1.5]">{q.hint}</p>
                </div>
              </div>
            </div>
          </div>
        {/each}
      </div>
    </section>
  {/if}

  <!-- 자기소개서 아웃라인 -->
  {#if coaching.cover_letter_outline}
    {@const cl = coaching.cover_letter_outline}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-8">
      <div class="flex items-center justify-between mb-4">
        <div class="flex items-center gap-2">
          <FileText class="w-5 h-5" />
          <h2 class="text-[20px] font-bold">자기소개서 초안</h2>
        </div>
        <button
          on:click={() => copyText(buildCoverLetterText(cl), 'cover')}
          class="flex items-center gap-1.5 bg-gray-100 text-black px-3 py-1.5 rounded-full text-[12px] font-bold hover:bg-gray-200 transition-colors"
        >
          {#if copiedCoverLetter}<Check class="w-3 h-3 text-green-600" /> 복사됨{:else}<Copy class="w-3 h-3" /> 복사{/if}
        </button>
      </div>
      <p class="text-[12px] text-gray-400 mb-6">이메일 분석을 바탕으로 생성된 자기소개서 단락입니다. 각 단락을 수정하여 활용하세요.</p>
      <div class="space-y-4">
        {#each [['도입', cl.opening], ['강점 및 경험', cl.strengths_paragraph], ['성장 의지', cl.growth_paragraph], ['마무리', cl.closing]] as [label, text]}
          {#if text}
            <div class="border border-gray-100 rounded-[14px] p-5">
              <p class="text-[10px] font-mono text-gray-400 mb-2 tracking-widest">{label}</p>
              <p class="text-[14px] text-gray-800 leading-[1.7]">{text}</p>
            </div>
          {/if}
        {/each}
      </div>
    </section>
  {/if}

  <!-- 커뮤니케이션 코칭 팁 -->
  {#if commTips.length > 0 && commPattern.dominant_type}
    <section class="bg-white border border-gray-100 rounded-[24px] p-8 shadow-sm mb-8">
      <div class="flex items-center gap-2 mb-2">
        <MessageSquare class="w-5 h-5" />
        <h2 class="text-[20px] font-bold">이메일 소통 개선 팁</h2>
      </div>
      <p class="text-[13px] text-gray-500 mb-6"><span class="font-semibold text-black">{commPattern.dominant_type}</span> 유형에 맞춘 이메일 커뮤니케이션 개선 방법입니다.</p>
      <div class="space-y-3">
        {#each commTips as tip, i}
          <div class="flex items-start gap-3 border border-gray-100 rounded-[14px] p-4">
            <span class="w-6 h-6 rounded-full bg-gray-100 text-gray-600 flex items-center justify-center text-[11px] font-bold shrink-0 mt-0.5">{i+1}</span>
            <p class="text-[14px] text-gray-700 leading-[1.5]">{tip}</p>
          </div>
        {/each}
      </div>
    </section>
  {/if}

  <!-- 구독 추천 뉴스레터 -->
  <section class="mb-12">
    <div class="flex items-center gap-2 mb-6">
      <Newspaper class="w-5 h-5" />
      <h2 class="text-[20px] font-bold">추천 뉴스레터</h2>
    </div>
    <div class="space-y-3">
      {#each coaching.newsletter_recommendations || [] as nl}
        <div class="bg-white border border-gray-100 rounded-[16px] p-5 shadow-sm flex items-center justify-between">
          <div class="flex items-center gap-4">
            <div class="w-10 h-10 bg-gray-100 rounded-[10px] flex items-center justify-center font-bold text-[16px]">
              {nl.name?.[0] || '?'}
            </div>
            <div>
              <h3 class="font-bold text-[15px]">{nl.name}</h3>
              <p class="text-[12px] text-gray-500">{nl.topic} · {nl.reason}</p>
            </div>
          </div>
          {#if nl.url && nl.url !== 'https://...'}
            <a href={nl.url} target="_blank" rel="noopener" class="p-2 text-gray-400 hover:text-black transition-colors">
              <ExternalLink class="w-4 h-4" />
            </a>
          {/if}
        </div>
      {/each}
    </div>
  </section>
</div>
