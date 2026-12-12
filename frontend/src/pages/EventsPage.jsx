import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2 } from 'lucide-react';
import { apiRequest } from '../api/client';
import { BookingModal } from '../components/BookingModal';
import { EventCard } from '../components/EventCard';
import { EventsFilterBar } from '../components/EventsFilterBar';
import { useAuth } from '../context/AuthContext';

const INITIAL_FILTERS = {
  name: '',
  venue: '',
  category: '',
  start_date: '',
  end_date: '',
  min_price: '',
  max_price: '',
};

export function EventsPage() {
  const { isAdmin } = useAuth();
  const [events, setEvents] = useState([]);
  const [categories, setCategories] = useState([]);
  const [filters, setFilters] = useState(INITIAL_FILTERS);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [banner, setBanner] = useState('');
  const [selectedEvent, setSelectedEvent] = useState(null);

  const loadUpcoming = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [eventsData, catsData] = await Promise.all([
        apiRequest('/api/events'),
        apiRequest('/api/categories').catch(() => []),
      ]);
      setEvents(Array.isArray(eventsData) ? eventsData : []);
      setCategories(Array.isArray(catsData) ? catsData : []);
    } catch (err) {
      setError(err.message || 'Failed to load events.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadUpcoming();
  }, [loadUpcoming]);

  const handleFilterChange = (field) => (e) => {
    setFilters((prev) => ({ ...prev, [field]: e.target.value }));
  };

  const handleSearch = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const params = new URLSearchParams();
      for (const [key, val] of Object.entries(filters)) {
        const trimmed = val.trim();
        if (trimmed) params.set(key, trimmed);
      }
      const query = params.toString();
      const path = query ? `/api/events/search?${query}` : '/api/events';
      const data = await apiRequest(path);
      setEvents(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Failed to search events.');
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setFilters(INITIAL_FILTERS);
    loadUpcoming();
  };

  const handleConfirmBooking = async (eventId, tickets) => {
    const booking = await apiRequest(`/api/events/${eventId}/book`, {
      method: 'POST',
      body: JSON.stringify({ tickets }),
    });
    setEvents((prev) =>
      prev.map((ev) =>
        ev.id === eventId
          ? { ...ev, seats_available: Math.max(0, ev.seats_available - tickets) }
          : ev
      )
    );
    setSelectedEvent(null);
    setBanner(
      `Booking confirmed for ${booking.event_code} (${booking.tickets} ticket${
        booking.tickets > 1 ? 's' : ''
      }, total $${Number(booking.total_price).toFixed(2)}).`
    );
  };

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Upcoming Events</h1>
        <p className="mt-1 text-sm text-slate-600">
          Browse live events, filter by category or budget, and reserve seats instantly.
        </p>
      </div>

      {banner && (
        <div
          role="status"
          className="mt-6 flex items-center justify-between gap-3 rounded-md border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900"
        >
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
            <span>{banner}</span>
          </div>
          <button
            type="button"
            onClick={() => setBanner('')}
            className="text-xs font-medium text-emerald-800 hover:underline"
          >
            Dismiss
          </button>
        </div>
      )}

      <EventsFilterBar
        filters={filters}
        categories={categories}
        onFilterChange={handleFilterChange}
        onSearch={handleSearch}
        onReset={handleReset}
      />

      {error && (
        <div
          role="alert"
          className="mt-6 flex items-center justify-between rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
        >
          <span>{error}</span>
          <button type="button" onClick={loadUpcoming} className="font-medium underline">
            Retry
          </button>
        </div>
      )}

      {loading ? (
        <div
          className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3"
          role="status"
          aria-busy="true"
          aria-label="Loading events"
        >
          {Array.from({ length: 6 }).map((_, idx) => (
            <div key={idx} className="h-56 animate-pulse rounded-lg bg-slate-200" />
          ))}
        </div>
      ) : events.length === 0 ? (
        <div
          role="status"
          className="mt-6 rounded-lg border border-dashed border-slate-300 bg-white px-6 py-12 text-center"
        >
          <p className="text-base font-medium text-slate-900">No upcoming events match</p>
          <p className="mt-1 text-sm text-slate-600">
            Try clearing your search filters or check back later for new schedules.
          </p>
        </div>
      ) : (
        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {events.map((event) => (
            <EventCard
              key={event.id}
              event={event}
              isAdmin={isAdmin}
              onBook={(ev) => setSelectedEvent(ev)}
            />
          ))}
        </div>
      )}

      {selectedEvent && (
        <BookingModal
          event={selectedEvent}
          onClose={() => setSelectedEvent(null)}
          onConfirm={handleConfirmBooking}
        />
      )}
    </main>
  );
}
