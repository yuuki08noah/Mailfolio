// background.js — MV3 service worker
// Receives Gmail extraction signals, forwards them to the backend, and keeps sync state in storage.

const BACKEND_URL = 'http://localhost:8000';
const SIGNAL_ENDPOINT = `${BACKEND_URL}/extension/signal`;

const DEFAULT_STATE = {
  analysisStatus: 'idle',
  signalsByTab: {},
  recentSignals: [],
  lastUpdatedAt: null,
};

async function getAccessToken() {
  return new Promise((resolve, reject) => {
    chrome.identity.getAuthToken({ interactive: true }, (token) => {
      if (chrome.runtime.lastError) {
        reject(chrome.runtime.lastError.message);
      } else {
        resolve(token);
      }
    });
  });
}

async function readState() {
  const state = await chrome.storage.local.get(Object.keys(DEFAULT_STATE));
  return {
    ...DEFAULT_STATE,
    ...state,
    signalsByTab: state.signalsByTab || {},
    recentSignals: state.recentSignals || [],
  };
}

async function writeState(patch) {
  const current = await readState();
  const next = {
    ...current,
    ...patch,
    lastUpdatedAt: new Date().toISOString(),
  };
  await chrome.storage.local.set(next);
  return next;
}

async function forwardSignalToBackend(signal) {
  try {
    const response = await fetch(SIGNAL_ENDPOINT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(signal),
    });

    if (!response.ok) {
      console.log('[Mailfolio] /extension/signal unavailable, logging signal locally.', response.status);
      return { forwarded: false, status: response.status };
    }

    let data = null;
    try {
      data = await response.json();
    } catch (_err) {
      data = null;
    }

    return { forwarded: true, data };
  } catch (error) {
    console.log('[Mailfolio] Backend signal forwarding failed, logging locally.', error);
    return { forwarded: false, error: String(error) };
  }
}

async function storeSignal(tabId, payload, backendResult) {
  const signal = {
    id: `${tabId || 'tab'}-${Date.now()}`,
    tabId,
    payload,
    backendResult,
    receivedAt: new Date().toISOString(),
  };

  const state = await readState();
  const tabKey = String(tabId || 'unknown');
  const signalsForTab = [...(state.signalsByTab[tabKey] || []), signal].slice(-20);
  const recentSignals = [signal, ...state.recentSignals].slice(0, 10);

  await writeState({
    analysisStatus: 'signal-received',
    signalsByTab: {
      ...state.signalsByTab,
      [tabKey]: signalsForTab,
    },
    recentSignals,
  });

  return signal;
}

async function startAnalysis() {
  const token = await getAccessToken();
  const response = await fetch(`${BACKEND_URL}/analyze/start?access_token=${encodeURIComponent(token)}`, {
    method: 'POST',
  });

  if (!response.ok) {
    throw new Error(`Analysis request failed (${response.status})`);
  }

  const data = await response.json();
  await writeState({
    analysisStatus: 'completed',
    analysisResult: data.summary || null,
  });

  return data;
}

async function getCoaching() {
  const response = await fetch(`${BACKEND_URL}/career/coaching`);
  if (!response.ok) {
    throw new Error(`Coaching request failed (${response.status})`);
  }
  return response.json();
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  if (msg.type === 'GET_TOKEN') {
    getAccessToken()
      .then(token => {
        chrome.storage.local.set({ access_token: token });
        sendResponse({ token });
      })
      .catch(err => sendResponse({ error: err }));
    return true;
  }

  if (msg.type === 'START_ANALYSIS') {
    writeState({ analysisStatus: 'analyzing' })
      .then(() => startAnalysis())
      .then(data => sendResponse({ success: true, summary: data.summary }))
      .catch(err => sendResponse({ error: String(err?.message || err) }));
    return true;
  }

  if (msg.type === 'GET_COACHING') {
    getCoaching()
      .then(data => sendResponse({ coaching: data }))
      .catch(err => sendResponse({ error: String(err) }));
    return true;
  }

  if (msg.type === 'REFRESH_EXTENSION_STATE') {
    readState().then(state => sendResponse({ state })).catch(err => sendResponse({ error: String(err) }));
    return true;
  }

  if (msg.type === 'GMAIL_CONTENT_STATUS') {
    const tabId = sender?.tab?.id;
    writeState({
      activeTabId: tabId || null,
      activeTabInfo: msg.payload || null,
    }).then(() => sendResponse({ ok: true })).catch(err => sendResponse({ error: String(err) }));
    return true;
  }

  if (msg.type === 'GMAIL_EMAIL_OPENED') {
    const tabId = sender?.tab?.id || null;
    forwardSignalToBackend({
      ...msg.payload,
      source: 'gmail-content-script',
      tabId,
    })
      .then(async (backendResult) => {
        const signal = await storeSignal(tabId, msg.payload, backendResult);
        sendResponse({ ok: true, signal, backendResult });
      })
      .catch(async (err) => {
        const signal = await storeSignal(tabId, msg.payload, { forwarded: false, error: String(err) });
        sendResponse({ ok: true, signal, backendResult: { forwarded: false, error: String(err) } });
      });
    return true;
  }

  if (msg.type === 'GET_EXTENSION_STATE') {
    readState()
      .then(state => sendResponse({ state }))
      .catch(err => sendResponse({ error: String(err) }));
    return true;
  }

  if (msg.type === 'ANALYZE_INBOX') {
    writeState({ analysisStatus: 'analyzing' })
      .then(() => startAnalysis())
      .then(data => sendResponse({ ok: true, summary: data.summary }))
      .catch(err => sendResponse({ error: String(err?.message || err) }));
    return true;
  }
});
