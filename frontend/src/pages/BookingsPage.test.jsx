import { render, screen, within } from '@testing-library/react';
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

describe('BookingsPage list and cancellation', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
    localStorage.setItem('access_token', 'acc-user');
    localStorage.setItem('refresh_token', 'ref-user');
  });

  it('lists bookings and cancels only eligible future confirmed bookings', async () => {
    const user = userEvent.setup();
    const bookings = [
      {
        id: 11,
        event_id: 1,
        event_code: 'EVT-FUT',
        event_name: 'Future Concert',
        event_venue: 'Grand Hall',
        event_startdate: FUTURE_DATE,
        tickets: 2,
        total_price: '80.00',
        status: 'confirmed',
        created_at: FUTURE_DATE,
      },
      {
        id: 12,
        event_id: 2,
        event_code: 'EVT-CANC',
        event_name: 'Cancelled Play',
        event_venue: 'West Theatre',
        event_startdate: FUTURE_DATE,
        tickets: 1,
        total_price: '30.00',
        status: 'cancelled',
        created_at: FUTURE_DATE,
      },
      {
        id: 13,
        event_id: 3,
        event_code: 'EVT-PAST',
        event_name: 'Started Match',
        event_venue: 'Stadium',
        event_startdate: PAST_DATE,
        tickets: 1,
        total_price: '50.00',
        status: 'confirmed',
        created_at: PAST_DATE,
      },
    ];

    vi.stubGlobal(
      'fetch',
      vi.fn((url, options) => {
        if (url === '/api/auth/me') {
          return Promise.resolve(jsonResponse({ id: 1, username: 'alice', role: 'user' }));
        }
        if (url === '/api/bookings/me') {
          return Promise.resolve(jsonResponse(bookings));
        }
        if (url === '/api/bookings/11/cancel' && options?.method === 'POST') {
          return Promise.resolve(
            jsonResponse({ ...bookings[0], status: 'cancelled' })
          );
        }
        return Promise.resolve(jsonResponse({}, 404));
      })
    );

    render(
      <MemoryRouter initialEntries={['/bookings']}>
        <App />
      </MemoryRouter>
    );

    expect(await screen.findByText('Future Concert')).toBeInTheDocument();

    const futureRow = screen.getByTestId('booking-card-11');
    const cancelledRow = screen.getByTestId('booking-card-12');
    const pastRow = screen.getByTestId('booking-card-13');

    expect(within(cancelledRow).queryByRole('button', { name: /cancel booking/i })).not.toBeInTheDocument();
    expect(within(pastRow).queryByRole('button', { name: /cancel booking/i })).not.toBeInTheDocument();

    const cancelBtn = within(futureRow).getByRole('button', { name: /cancel booking/i });
    await user.click(cancelBtn);

    expect(await within(futureRow).findByText(/cancelled/i)).toBeInTheDocument();
    expect(within(futureRow).queryByRole('button', { name: /cancel booking/i })).not.toBeInTheDocument();
  });
});
