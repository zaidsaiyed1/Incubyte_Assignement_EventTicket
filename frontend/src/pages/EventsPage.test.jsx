import { render, screen, waitFor, within } from '@testing-library/react';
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

const FUTURE_DATE = new Date(Date.now() + 7 * 86400_000).toISOString();
const PAST_DATE = new Date(Date.now() - 2 * 86400_000).toISOString();

const SAMPLE_EVENTS = [
  {
    id: 1,
    event_code: 'EVT-101',
    name: 'Jazz Night Live',
    venue: 'Blue Note Hall',
    category: 'concert',
    date_time: FUTURE_DATE,
    event_startdate: FUTURE_DATE,
    event_enddate: FUTURE_DATE,
    ticket_price: '45.00',
    seats_available: 12,
  },
  {
    id: 2,
    event_code: 'EVT-102',
    name: 'Sold Out Tech Expo',
    venue: 'Metro Center',
    category: 'conference',
    date_time: FUTURE_DATE,
    event_startdate: FUTURE_DATE,
    event_enddate: FUTURE_DATE,
    ticket_price: '90.00',
    seats_available: 0,
  },
  {
    id: 3,
    event_code: 'EVT-103',
    name: 'Started Workshop',
    venue: 'Studio A',
    category: 'theatre',
    date_time: PAST_DATE,
    event_startdate: PAST_DATE,
    event_enddate: FUTURE_DATE,
    ticket_price: '20.00',
    seats_available: 5,
  },
];

function setupAuthenticatedFetch(events = SAMPLE_EVENTS, extraHandler) {
  localStorage.setItem('access_token', 'acc-user');
  localStorage.setItem('refresh_token', 'ref-user');

  return vi.fn((url, options) => {
    if (url === '/api/auth/me') {
      return Promise.resolve(
        jsonResponse({ id: 10, username: 'alice', email: 'alice@example.com', role: 'user' })
      );
    }
    if (url === '/api/categories') {
      return Promise.resolve(
        jsonResponse([
          { id: 1, name: 'concert' },
          { id: 2, name: 'conference' },
        ])
      );
    }
    if (url === '/api/events') {
      return Promise.resolve(jsonResponse(events));
    }
    if (extraHandler) {
      return extraHandler(url, options);
    }
    return Promise.resolve(jsonResponse({}, 404));
  });
}

describe('EventsPage dashboard, search, and booking modal', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
  });

  it('displays events and disables Book button when sold out or already started', async () => {
    vi.stubGlobal('fetch', setupAuthenticatedFetch());

    render(
      <MemoryRouter initialEntries={['/']}>
        <App />
      </MemoryRouter>
    );

    expect(await screen.findByText('Jazz Night Live')).toBeInTheDocument();

    const jazzCard = screen.getByTestId('event-card-1');
    expect(within(jazzCard).getByRole('button', { name: /book/i })).toBeEnabled();

    const soldOutCard = screen.getByTestId('event-card-2');
    expect(within(soldOutCard).getByRole('button', { name: /sold out/i })).toBeDisabled();

    const startedCard = screen.getByTestId('event-card-3');
    expect(within(startedCard).getByRole('button', { name: /started/i })).toBeDisabled();
  });

  it('searches events via /api/events/search with filters and supports reset', async () => {
    const user = userEvent.setup();
    const fetchMock = setupAuthenticatedFetch(SAMPLE_EVENTS, (url) => {
      if (url.startsWith('/api/events/search')) {
        return Promise.resolve(jsonResponse([SAMPLE_EVENTS[0]]));
      }
      return Promise.resolve(jsonResponse({}, 404));
    });
    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter initialEntries={['/']}>
        <App />
      </MemoryRouter>
    );

    expect(await screen.findByText('Sold Out Tech Expo')).toBeInTheDocument();

    await user.type(screen.getByLabelText(/search name/i), 'Jazz');
    await user.type(screen.getByLabelText(/venue/i), 'Blue Note');
    await user.type(screen.getByLabelText(/max price/i), '60');
    await user.click(screen.getByRole('button', { name: /apply filters/i }));

    await waitFor(() => {
      expect(screen.queryByText('Sold Out Tech Expo')).not.toBeInTheDocument();
    });
    expect(screen.getByText('Jazz Night Live')).toBeInTheDocument();
    const searchCall = fetchMock.mock.calls.find(([u]) =>
      u.startsWith('/api/events/search')
    );
    expect(searchCall[0]).toContain('name=Jazz');
    expect(searchCall[0]).toContain('venue=Blue+Note');
    expect(searchCall[0]).toContain('max_price=60');

    await user.click(screen.getByRole('button', { name: /reset/i }));
    expect(await screen.findByText('Sold Out Tech Expo')).toBeInTheDocument();
  });

  it('books tickets through modal, sends POST /api/events/:id/book, and updates seats', async () => {
    const user = userEvent.setup();
    const fetchMock = setupAuthenticatedFetch(SAMPLE_EVENTS, (url, options) => {
      if (url === '/api/events/1/book' && options?.method === 'POST') {
        expect(JSON.parse(options.body)).toEqual({ tickets: 3 });
        return Promise.resolve(
          jsonResponse(
            {
              id: 99,
              event_id: 1,
              event_code: 'EVT-101',
              event_name: 'Jazz Night Live',
              tickets: 3,
              total_price: '135.00',
              status: 'confirmed',
            },
            201
          )
        );
      }
      return Promise.resolve(jsonResponse({}, 404));
    });
    vi.stubGlobal('fetch', fetchMock);

    render(
      <MemoryRouter initialEntries={['/']}>
        <App />
      </MemoryRouter>
    );

    await screen.findByText('Jazz Night Live');
    await user.click(within(screen.getByTestId('event-card-1')).getByRole('button', { name: /book/i }));

    const dialog = await screen.findByRole('dialog');
    const ticketInput = within(dialog).getByLabelText(/number of tickets/i);
    await user.clear(ticketInput);
    await user.type(ticketInput, '3');
    expect(within(dialog).getByText(/\$135\.00/)).toBeInTheDocument();

    await user.click(within(dialog).getByRole('button', { name: /confirm booking/i }));

    expect(
      await screen.findByText(/booking confirmed.*evt-101/i)
    ).toBeInTheDocument();
    expect(within(screen.getByTestId('event-card-1')).getByText(/9 seats left/i)).toBeInTheDocument();
  });
});
