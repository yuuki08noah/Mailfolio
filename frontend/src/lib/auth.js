import { writable } from 'svelte/store';

// URL에서 access_token / has_gmail 파싱 (OAuth 콜백 후)
function parseTokenFromUrl() {
  if (typeof window === 'undefined') return { token: null, hasGmail: null };
  const params = new URLSearchParams(window.location.search);
  const token = params.get('access_token');
  const hasGmailParam = params.get('has_gmail');
  if (token) {
    const url = new URL(window.location.href);
    url.searchParams.delete('access_token');
    url.searchParams.delete('has_gmail');
    window.history.replaceState({}, '', url.toString());
    localStorage.setItem('mailfolio_token', token);
    if (hasGmailParam !== null) {
      localStorage.setItem('mailfolio_has_gmail', hasGmailParam);
    }
  }
  return {
    token: token || localStorage.getItem('mailfolio_token'),
    hasGmail: hasGmailParam !== null
      ? hasGmailParam === 'true'
      : localStorage.getItem('mailfolio_has_gmail') === 'true',
  };
}

const { token: _token, hasGmail: _hasGmail } = parseTokenFromUrl();
export const accessToken = writable(_token);
export const hasGmailAccess = writable(_hasGmail);
export const user = writable(null);

export function logout() {
  localStorage.removeItem('mailfolio_token');
  accessToken.set(null);
  user.set(null);
}
