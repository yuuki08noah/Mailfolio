<script>
  import { Mail, LayoutDashboard, TrendingUp, Sparkles, ChevronDown } from 'lucide-svelte';
  export let page = 'dashboard';
  export let userInfo = null;
  export let changePage;
</script>

<div class="flex h-screen overflow-hidden bg-[#f9fafb]">
  <!-- Sidebar -->
  <aside class="w-[260px] bg-[#f9fafb] border-r border-gray-200 flex flex-col justify-between py-8 px-4 flex-shrink-0 z-10">
    <div>
      <div class="flex items-center gap-2 mb-10 px-4">
        <div class="w-7 h-7 bg-black rounded-md flex items-center justify-center">
          <Mail class="text-white w-4 h-4" />
        </div>
        <span class="text-[16px] font-bold tracking-tight font-mono">MAILFOLIO</span>
      </div>

      <div class="mb-6 px-4">
        <div class="text-[11px] font-bold text-gray-400 mb-4 tracking-widest">리포트</div>
        <nav class="space-y-1">
          <button on:click={() => changePage('dashboard')} class="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-[14px] font-medium {page === 'dashboard' ? 'bg-[#e5e8eb] text-black font-bold' : 'text-gray-500 hover:bg-gray-100'} transition-colors">
            <LayoutDashboard class="w-4 h-4" /> 개요
          </button>
          <button on:click={() => changePage('portfolio')} class="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-[14px] font-medium {page === 'portfolio' ? 'bg-[#e5e8eb] text-black font-bold' : 'text-gray-500 hover:bg-gray-100'} transition-colors">
            <TrendingUp class="w-4 h-4" /> 성장 리포트
          </button>
          <button on:click={() => changePage('career')} class="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-[14px] font-medium {page === 'career' ? 'bg-[#e5e8eb] text-black font-bold' : 'text-gray-500 hover:bg-gray-100'} transition-colors">
            <Sparkles class="w-4 h-4" /> 추천
          </button>
        </nav>
      </div>
    </div>

    {#if userInfo}
    <div class="px-3">
      <button class="w-full flex items-center justify-between p-2 hover:bg-gray-100 rounded-xl transition-colors text-left">
        <div class="flex items-center gap-2 overflow-hidden">
          {#if userInfo.picture}
            <img src={userInfo.picture} class="w-8 h-8 rounded-full flex-shrink-0" alt="profile" />
          {:else}
            <div class="w-8 h-8 bg-gray-200 rounded-full flex-shrink-0"></div>
          {/if}
          <div class="truncate">
            <div class="text-[13px] font-medium text-black truncate">{userInfo.name}</div>
            <div class="text-[11px] text-gray-400 truncate">리포트가 방금 동기화됨</div>
          </div>
        </div>
        <ChevronDown class="w-4 h-4 text-gray-400 flex-shrink-0" />
      </button>
    </div>
    {/if}
  </aside>

  <!-- Main Content Area -->
  <main class="flex-1 overflow-auto bg-[#f9fafb]">
    <div class="min-h-full">
      <slot />
    </div>
  </main>
</div>
