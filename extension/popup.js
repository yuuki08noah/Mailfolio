// popup.js — Popup UI logic

const BACKEND_URL = 'http://localhost:8000';
const WEB_APP_URL = 'http://localhost:5173';

const elements = {
  statusText: document.getElementById('status-text'),
  analysisStateText: document.getElementById('analysis-state-text'),
  stateChipText: document.getElementById('state-chip-text'),
  refreshBtn: document.getElementById('refresh-btn'),
  analyzeBtn: document.getElementById('analyze-btn'),
  webAppBtn: document.getElementById('webapp-btn'),
  signalsList: document.getElementById('signals-list'),
  badgesContainer: document.getElementById('badges-container'),
  currentTabText: document.getElementById('current-tab-text'),
  backendText: document.getElementById('backend-text'),
  emptyState: document.getElementById('empty-state'),
  errorBanner: document.getElementById('error-banner'),
  errorText: document.getElementById('error-text'),
  analysisSummary: document.getElementById('analysis-summary'),
};

let currentState = null;

function setError(message) {
  if (!message) {
    elements.errorBanner.hidden = true;
    elements.errorText.textContent = '';
    return;
  }

  elements.errorBanner.hidden = false;
  elements.errorText.textContent = message;
}

function categoryForSignal(signal) {
  const text = `${signal?.subject || ''} ${signal?.snippet || ''} ${(signal?.labels || []).join(' ')}`.toLowerCase();
  if (/invoice|billing|payment|receipt/.test(text)) return 'Finance';
  if (/meeting|calendar|schedule|invite/.test(text)) return 'Meeting';
  if (/urgent|asap|important/.test(text)) return 'Urgent';
  return 'Inbox';
}

function importanceLabel(importance) {
  if (importance === 'high') return 'High';
  if (importance === 'medium') return 'Medium';
  return 'Normal';
}

function renderBadges(signal) {
  const badges = [
    categoryForSignal(signal),
    importanceLabel(signal?.payload?.importance || signal?.importance),
    ...(signal?.payload?.labels || signal?.labels || []),
  ].filter(Boolean).slice(0, 4);

  elements.badgesContainer.innerHTML = '';
  badges.forEach((label) => {
    const span = document.createElement('span');
    span.className = 'badge';
    span.textContent = label;
    elements.badgesContainer.appendChild(span);
  });
}

function renderSignals(state) {
  const signals = state?.recentSignals || [];
  elements.signalsList.innerHTML = '';
  elements.emptyState.hidden = signals.length > 0;

  if (!signals.length) {
    elements.currentTabText.textContent = 'No Gmail thread detected yet';
    return;
  }

  const activeSignal = signals[0];
  elements.currentTabText.textContent = activeSignal?.payload?.subject || activeSignal?.payload?.snippet || 'Opened email';
  renderBadges(activeSignal);

  signals.forEach((signal) => {
    const payload = signal.payload || signal;
    const item = document.createElement('div');
    item.className = 'signal-card';

    const sender = payload?.sender?.name || payload?.sender?.email || 'Unknown sender';
    const recipients = (payload?.recipients || []).slice(0, 2).map((r) => r.name || r.email).filter(Boolean).join(', ');
    const timestamp = payload?.timestamp || signal.receivedAt || '';

    item.innerHTML = `
      <div class="signal-toprow">
        <div>
          <div class="signal-subject">${escapeHtml(payload?.subject || 'Untitled email')}</div>
          <div class="signal-meta">${escapeHtml(sender)}${recipients ? ` · ${escapeHtml(recipients)}` : ''}</div>
        </div>
        <span class="importance importance-${(payload?.importance || signal?.importance || 'normal').toLowerCase()}">${escapeHtml(importanceLabel(payload?.importance || signal?.importance))}</span>
      </div>
      <div class="signal-snippet">${escapeHtml(payload?.snippet || 'No preview available')}</div>
      <div class="signal-footer">
        <span>${escapeHtml(timestamp)}</span>
        <span>${escapeHtml(categoryForSignal(payload))}</span>
      </div>
    `;

    elements.signalsList.appendChild(item);
  });
}

function escapeHtml(value) {
  return String(value || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function updateSummary(state) {
  const status = state?.analysisStatus || 'idle';
  const statusLabel = status === 'completed' ? 'Analysis ready' : status === 'analyzing' ? 'Analyzing inbox…' : status === 'signal-received' ? 'Signal received' : 'Waiting for Gmail';
  elements.analysisStateText.textContent = statusLabel;
  elements.stateChipText.textContent = statusLabel;
  elements.backendText.textContent = state?.lastUpdatedAt ? `Synced ${new Date(state.lastUpdatedAt).toLocaleTimeString()}` : 'Backend idle';
  elements.analysisSummary.textContent = state?.analysisResult?.narrative || 'Analyze your inbox to generate a summary.';
}

async function refreshState() {
  setError('');
  elements.refreshBtn.disabled = true;
  elements.refreshBtn.textContent = 'Refreshing…';

  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab?.url || !tab.url.startsWith('https://mail.google.com/')) {
      updateFromState({
        analysisStatus: 'not-gmail',
        recentSignals: [],
        analysisResult: null,
      });
      setError('Open Gmail to capture email signals.');
      return;
    }

    const response = await sendMessage({ type: 'GET_EXTENSION_STATE' });
    currentState = response?.state || {};
    updateFromState(currentState, tab);
  } catch (error) {
    setError(`Unable to load extension state: ${String(error?.message || error)}`);
  } finally {
    elements.refreshBtn.disabled = false;
    elements.refreshBtn.textContent = 'Refresh';
  }
}

function updateFromState(state, tab) {
  updateSummary(state);
  renderSignals(state);

  if (tab) {
    elements.currentTabText.textContent = tab.title || 'Current Gmail tab';
  }
}

function sendMessage(message) {
  return new Promise((resolve, reject) => {
    chrome.runtime.sendMessage(message, (response) => {
      if (chrome.runtime.lastError) {
        reject(new Error(chrome.runtime.lastError.message));
        return;
      }
      resolve(response);
    });
  });
}

elements.refreshBtn.addEventListener('click', () => {
  refreshState();
});

elements.analyzeBtn.addEventListener('click', async () => {
  setError('');
  elements.analyzeBtn.disabled = true;
  elements.analyzeBtn.textContent = 'Analyzing…';

  try {
    const response = await sendMessage({ type: 'ANALYZE_INBOX' });
    if (response?.error) throw new Error(response.error);
    await refreshState();
  } catch (error) {
    setError(`Analyze Inbox failed: ${String(error?.message || error)}`);
  } finally {
    elements.analyzeBtn.disabled = false;
    elements.analyzeBtn.textContent = 'Analyze Inbox';
  }
});

elements.webAppBtn.addEventListener('click', () => {
  chrome.tabs.create({ url: WEB_APP_URL });
});

chrome.storage.onChanged.addListener((changes, areaName) => {
  if (areaName !== 'local') return;
  if (changes.analysisStatus || changes.recentSignals || changes.analysisResult) {
    refreshState();
  }
});

refreshState().catch((error) => {
  setError(`Unable to initialize popup: ${String(error?.message || error)}`);
});
