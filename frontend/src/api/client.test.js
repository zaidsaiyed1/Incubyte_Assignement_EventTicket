import { beforeEach, describe, expect, it, vi } from 'vitest';
import { apiRequest, clearStoredTokens, setStoredTokens } from './client';

describe('API client & JWT refresh', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it('attaches Authorization Bearer header when access token exists', async () => {
    setStoredTokens({ access: 'acc-123', refresh: 'ref-123' });
    const fetchMock = vi.fn().mockResolvedValueOnce(
      new Response(JSON.stringify([{ id: 1 }]), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      })
    );
    vi.stubGlobal('fetch', fetchMock);

    const data = await apiRequest('/api/events');

    expect(data).toEqual([{ id: 1 }]);
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [, options] = fetchMock.mock.calls[0];
    expect(options.headers.get('Authorization')).toBe('Bearer acc-123');
  });

  it('refreshes expired access token on 401 and retries original request', async () => {
    setStoredTokens({ access: 'expired-access', refresh: 'valid-refresh' });
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ detail: 'Token expired' }), { status: 401 })
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ access: 'fresh-access' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ username: 'alice', role: 'user' }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      );
    vi.stubGlobal('fetch', fetchMock);

    const data = await apiRequest('/api/auth/me');

    expect(data).toEqual({ username: 'alice', role: 'user' });
    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(fetchMock.mock.calls[1][0]).toBe('/api/auth/refresh');
    expect(fetchMock.mock.calls[2][1].headers.get('Authorization')).toBe(
      'Bearer fresh-access'
    );
  });

  it('clears stored tokens and calls onUnauthorized when refresh fails', async () => {
    setStoredTokens({ access: 'expired-access', refresh: 'bad-refresh' });
    const onUnauthorized = vi.fn();
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response('{}', { status: 401 }))
      .mockResolvedValueOnce(new Response('{}', { status: 401 }));
    vi.stubGlobal('fetch', fetchMock);

    await expect(
      apiRequest('/api/auth/me', {}, { onUnauthorized })
    ).rejects.toThrow(/session expired|unauthorized/i);

    expect(onUnauthorized).toHaveBeenCalledTimes(1);
    expect(localStorage.getItem('access_token')).toBeNull();
    expect(localStorage.getItem('refresh_token')).toBeNull();
    clearStoredTokens();
  });
});
