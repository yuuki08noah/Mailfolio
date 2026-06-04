// content.js — Gmail page content script
// Watches for opened Gmail threads, extracts visible email metadata, and sends it to the background worker.

(function () {
  'use strict';

  if (window.__mailfolioContentScriptLoaded) return;
  window.__mailfolioContentScriptLoaded = true;

  const STATE = {
    lastThreadId: null,
    lastSignature: null,
    scanTimer: null,
    observer: null,
  };

  function isGmailPage() {
    return location.hostname === 'mail.google.com';
  }

  function safeText(node) {
    return (node?.textContent || '').replace(/\s+/g, ' ').trim();
  }

  function findVisibleThreadRoot() {
    return document.querySelector('div[role="main"] div[role="main"] [data-legacy-thread-id]') ||
      document.querySelector('div[role="main"] [data-legacy-thread-id]') ||
      document.querySelector('[data-legacy-thread-id]');
  }

  function getThreadId(root) {
    return root?.getAttribute('data-legacy-thread-id') ||
      root?.closest('[data-legacy-thread-id]')?.getAttribute('data-legacy-thread-id') ||
      null;
  }

  function extractSubject(root) {
    const subjectCandidates = [
      root.querySelector('h2 span'),
      root.querySelector('[role="heading"]'),
      document.querySelector('h2[data-thread-perm-id]'),
      document.querySelector('h2'),
    ].filter(Boolean);

    for (const candidate of subjectCandidates) {
      const text = safeText(candidate);
      if (text) return text;
    }
    return '';
  }

  function extractSender(root) {
    const senderNodes = [
      root.querySelector('[email]'),
      root.querySelector('[role="button"][email]'),
      root.querySelector('span[gmail="sender"]'),
      root.querySelector('.gD'),
      root.querySelector('[class*="go"]'),
    ].filter(Boolean);

    for (const node of senderNodes) {
      const name = safeText(node);
      const email = node.getAttribute?.('email') || node.getAttribute?.('aria-label') || '';
      if (name || email) {
        return {
          name,
          email: email.replace(/^from\s+/i, '').trim(),
        };
      }
    }

    return { name: '', email: '' };
  }

  function extractRecipients(root) {
    const recipients = [];
    const recipientSelectors = [
      '[data-hovercard-id][email]',
      '[email][role="link"]',
      '[aria-label*="to:" i]',
      '[aria-label*="cc:" i]',
      '[aria-label*="bcc:" i]',
      '.g2',
      '.go',
    ];

    const seen = new Set();
    recipientSelectors.forEach((selector) => {
      root.querySelectorAll(selector).forEach((node) => {
        const text = safeText(node);
        const email = node.getAttribute?.('email') || node.getAttribute?.('aria-label') || text;
        const key = `${text}|${email}`;
        if (!text && !email) return;
        if (seen.has(key)) return;
        seen.add(key);
        recipients.push({
          name: text,
          email: email.replace(/^(to|cc|bcc):\s*/i, '').trim(),
        });
      });
    });

    return recipients;
  }

  function extractSnippet(root) {
    const candidates = [
      root.querySelector('[role="listitem"] [data-tooltip]'),
      root.querySelector('[aria-label*="message body" i]'),
      root.querySelector('.ii.gt div:nth-child(2)'),
      root.querySelector('.a3s'),
      root.querySelector('[data-message-id] .a3s'),
      root.querySelector('.quote'),
    ].filter(Boolean);

    for (const candidate of candidates) {
      const text = safeText(candidate);
      if (text) return text.slice(0, 280);
    }
    return '';
  }

  function extractTimestamp(root) {
    const candidates = [
      root.querySelector('time'),
      root.querySelector('[title*="AM"], [title*="PM"]'),
      root.querySelector('[aria-label*="timestamp" i]'),
      root.querySelector('.g3'),
      root.querySelector('.gK'),
    ].filter(Boolean);

    for (const candidate of candidates) {
      const timestamp = candidate.getAttribute?.('datetime') || candidate.getAttribute?.('title') || safeText(candidate);
      if (timestamp) return timestamp;
    }
    return '';
  }

  function extractLabels(root) {
    const labels = new Set();
    root.querySelectorAll('[aria-label*="label" i], [data-label-name], .ar5, .av').forEach((node) => {
      const label = node.getAttribute?.('data-label-name') || node.getAttribute?.('aria-label') || safeText(node);
      if (label) labels.add(label.replace(/^label:\s*/i, '').trim());
    });
    return Array.from(labels).filter(Boolean);
  }

  function inferImportance(payload) {
    const signal = `${payload.subject} ${payload.snippet} ${payload.sender?.name || ''} ${payload.labels.join(' ')}`.toLowerCase();
    if (/urgent|asap|action required|invoice|deadline|important/.test(signal)) return 'high';
    if (/follow up|reply|meeting|schedule|interview/.test(signal)) return 'medium';
    return 'normal';
  }

  function buildEmailPayload(root) {
    const threadId = getThreadId(root);
    const subject = extractSubject(root);
    const sender = extractSender(root);
    const recipients = extractRecipients(root);
    const snippet = extractSnippet(root);
    const timestamp = extractTimestamp(root);
    const labels = extractLabels(root);

    return {
      threadId,
      subject,
      sender,
      recipients,
      snippet,
      timestamp,
      labels,
      importance: inferImportance({ subject, sender, snippet, labels }),
      url: location.href,
      extractedAt: new Date().toISOString(),
    };
  }

  function signatureFor(payload) {
    return [
      payload.threadId,
      payload.subject,
      payload.sender?.email,
      payload.timestamp,
      payload.snippet,
    ].join('|');
  }

  function sendToBackground(payload) {
    chrome.runtime.sendMessage({
      type: 'GMAIL_EMAIL_OPENED',
      payload,
    }, () => {
      if (chrome.runtime.lastError) {
        // No-op: popup/background may be unavailable if extension is reloading.
      }
    });
  }

  function scanForOpenEmail() {
    if (!isGmailPage()) return;

    const root = findVisibleThreadRoot();
    if (!root) return;

    const payload = buildEmailPayload(root);
    const signature = signatureFor(payload);

    if (!payload.threadId) return;
    if (STATE.lastSignature === signature) return;

    STATE.lastThreadId = payload.threadId;
    STATE.lastSignature = signature;
    sendToBackground(payload);
  }

  function startWatching() {
    if (STATE.observer) STATE.observer.disconnect();
    if (STATE.scanTimer) clearInterval(STATE.scanTimer);

    STATE.scanTimer = setInterval(scanForOpenEmail, 1200);
    STATE.observer = new MutationObserver(() => {
      window.requestAnimationFrame(scanForOpenEmail);
    });

    if (document.body) {
      STATE.observer.observe(document.body, { childList: true, subtree: true });
    }

    scanForOpenEmail();
  }

  function reportStatus() {
    chrome.runtime.sendMessage({
      type: 'GMAIL_CONTENT_STATUS',
      payload: {
        isGmail: isGmailPage(),
        href: location.href,
        title: document.title,
      },
    });
  }

  const observerReady = new MutationObserver(() => {
    if (document.body) {
      observerReady.disconnect();
      startWatching();
      reportStatus();
    }
  });

  if (document.body) {
    startWatching();
    reportStatus();
  } else {
    observerReady.observe(document.documentElement, { childList: true, subtree: true });
  }

  window.addEventListener('hashchange', () => setTimeout(scanForOpenEmail, 500));
  window.addEventListener('popstate', () => setTimeout(scanForOpenEmail, 500));
})();
