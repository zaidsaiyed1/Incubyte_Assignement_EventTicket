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

describe('AdminPage Event CRUD, Add Seats, and Categories', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
    localStorage.setItem('access_token', 'acc-admin');
    localStorage.setItem('refresh_token', 'ref-admin');
  });

  it('allows admin to create an event, add seats, delete event, and manage categories', async () => {
    const user = userEvent.setup();
    let events = [
      {
        id: 1,
        event_code: 'EVT-EXIST',
        name: 'Existing Gala',
        venue: 'City Hall',
        category: 'concert',
        date_time: FUTURE_DATE,
        event_startdate: FUTURE_DATE,
        event_enddate: FUTURE_DATE,
        ticket_price: '60.00',
        seats_available: 10,
      },
    ];
    let categories = [{ id: 1, name: 'concert' }];

    vi.stubGlobal(
      'fetch',
      vi.fn((url, options) => {
        if (url === '/api/auth/me') {
          return Promise.resolve(jsonResponse({ id: 9, username: 'admin', role: 'admin' }));
        }
        if (url === '/api/events' && (!options?.method || options.method === 'GET')) {
          return Promise.resolve(jsonResponse(events));
        }
        if (url === '/api/events' && options?.method === 'POST') {
          const payload = JSON.parse(options.body);
          const created = { id: 2, ...payload, event_startdate: payload.date_time };
          events = [...events, created];
          return Promise.resolve(jsonResponse(created, 201));
        }
        if (url === '/api/events/1/add-seats' && options?.method === 'POST') {
          const { seats } = JSON.parse(options.body);
          events = events.map((ev) =>
            ev.id === 1 ? { ...ev, seats_available: ev.seats_available + seats } : ev
          );
          return Promise.resolve(jsonResponse(events[0]));
        }
        if (url === '/api/events/1' && options?.method === 'DELETE') {
          events = events.filter((ev) => ev.id !== 1);
          return Promise.resolve(jsonResponse({ detail: 'Deleted' }));
        }
        if (url === '/api/categories' && (!options?.method || options.method === 'GET')) {
          return Promise.resolve(jsonResponse(categories));
        }
        if (url === '/api/categories' && options?.method === 'POST') {
          const payload = JSON.parse(options.body);
          const created = { id: 2, name: payload.name };
          categories = [...categories, created];
          return Promise.resolve(jsonResponse(created, 201));
        }
        if (url === '/api/categories/1' && options?.method === 'DELETE') {
          categories = categories.filter((c) => c.id !== 1);
          return Promise.resolve(jsonResponse({ detail: 'Deleted' }));
        }
        return Promise.resolve(jsonResponse({}, 404));
      })
    );

    render(
      <MemoryRouter initialEntries={['/admin']}>
        <App />
      </MemoryRouter>
    );

    expect(await screen.findByText('Existing Gala')).toBeInTheDocument();

    // Add seats to existing event
    const existingRow = screen.getByTestId('admin-event-1');
    const seatsInput = within(existingRow).getByLabelText(/add seats/i);
    await user.clear(seatsInput);
    await user.type(seatsInput, '25');
    await user.click(within(existingRow).getByRole('button', { name: /add seats/i }));
    expect(await within(existingRow).findByText(/35 seats/i)).toBeInTheDocument();

    // Create new event
    await user.type(screen.getByLabelText(/event code/i), 'EVT-NEW');
    await user.type(screen.getByLabelText(/event name/i), 'Indie Fest');
    await user.type(screen.getByLabelText(/^venue/i), 'Open Park');
    await user.type(screen.getByLabelText(/^category/i), 'concert');
    await user.type(screen.getByLabelText(/start date/i), '2027-05-10T18:00');
    await user.type(screen.getByLabelText(/ticket price/i), '45.00');
    await user.type(screen.getByLabelText(/initial seats/i), '100');
    await user.click(screen.getByRole('button', { name: /create event/i }));

    expect(await screen.findByText('Indie Fest')).toBeInTheDocument();

    // Delete existing event
    await user.click(within(existingRow).getByRole('button', { name: /delete/i }));
    await waitFor(() => {
      expect(screen.queryByText('Existing Gala')).not.toBeInTheDocument();
    });

    // Add category
    await user.type(screen.getByLabelText(/new category name/i), 'Workshop');
    await user.click(screen.getByRole('button', { name: /add category/i }));
    expect(await screen.findByText('Workshop')).toBeInTheDocument();
  });
});
