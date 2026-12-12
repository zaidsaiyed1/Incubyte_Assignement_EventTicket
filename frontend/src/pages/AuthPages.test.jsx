import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from '../App';

function jsonResponse(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('Auth routing, Login, and Register flows', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it('redirects unauthenticated visitors on / to the login screen', async () => {
    vi.stubGlobal('fetch', vi.fn());

    render(
      <MemoryRouter initialEntries={['/']}>
        <App />
      </MemoryRouter>
    );

    expect(
      await screen.findByRole('heading', { name: /sign in/i })
    ).toBeInTheDocument();
  });

  it('logs in a user, stores tokens, and shows upcoming events dashboard', async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn((url) => {
      if (url === '/api/auth/login') {
        return Promise.resolve(
          jsonResponse({
            access: 'acc-jwt',
            refresh: 'ref-jwt',
            user: { id: 1, username: 'alice', email: 'alice@example.com', role: 'user' },
          })
        );
      }
      if (url === '/api/events') {
        return Promise.resolve(jsonResponse([]));
      }
      if (url === '/api/categories') {
        return Promise.resolve(jsonResponse([]));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });
    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter initialEntries={['/login']}>
        <App />
      </MemoryRouter>
    );

    await user.type(screen.getByLabelText(/username/i), 'alice');
    await user.type(screen.getByLabelText(/password/i), 'StrongPass123!');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    expect(
      await screen.findByRole('heading', { name: /upcoming events/i })
    ).toBeInTheDocument();
    expect(localStorage.getItem('access_token')).toBe('acc-jwt');
    expect(screen.getByText(/alice/i)).toBeInTheDocument();
  });

  it('registers a user with selectable role and logs them in', async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn((url, options) => {
      if (url === '/api/auth/register') {
        const parsed = JSON.parse(options.body);
        expect(parsed.role).toBe('admin');
        return Promise.resolve(
          jsonResponse(
            {
              access: 'admin-acc',
              refresh: 'admin-ref',
              user: { id: 2, username: 'org_admin', email: 'admin@example.com', role: 'admin' },
            },
            201
          )
        );
      }
      if (url === '/api/events' || url === '/api/categories') {
        return Promise.resolve(jsonResponse([]));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });
    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter initialEntries={['/register']}>
        <App />
      </MemoryRouter>
    );

    await user.type(screen.getByLabelText(/username/i), 'org_admin');
    await user.type(screen.getByLabelText(/email/i), 'admin@example.com');
    await user.type(screen.getByLabelText(/password/i), 'AdminPass123!');
    await user.selectOptions(screen.getByLabelText(/account role/i), 'admin');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    await waitFor(() => {
      expect(
        screen.getByRole('heading', { name: /upcoming events/i })
      ).toBeInTheDocument();
    });
    expect(screen.getByRole('link', { name: /admin/i })).toBeInTheDocument();
  });

  it('blocks non-admin users from accessing /admin page', async () => {
    localStorage.setItem('access_token', 'user-acc');
    localStorage.setItem('refresh_token', 'user-ref');
    vi.stubGlobal(
      'fetch',
      vi.fn((url) => {
        if (url === '/api/auth/me') {
          return Promise.resolve(
            jsonResponse({ id: 1, username: 'bob', email: '', role: 'user' })
          );
        }
        return Promise.resolve(jsonResponse([]));
      })
    );

    render(
      <MemoryRouter initialEntries={['/admin']}>
        <App />
      </MemoryRouter>
    );

    expect(
      await screen.findByText(/admin access required/i)
    ).toBeInTheDocument();
  });
});
