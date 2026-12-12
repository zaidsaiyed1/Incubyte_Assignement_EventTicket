import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { apiRequest } from '../api/client';
import { AdminCategoriesPanel } from '../components/AdminCategoriesPanel';
import { AdminEventForm } from '../components/AdminEventForm';
import { formatEventDate } from '../components/EventCard';

export function AdminPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [events, setEvents] = useState([]);
  const [categories, setCategories] = useState([]);
  const [seatInputs, setSeatInputs] = useState({});
  const [editingId, setEditingId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [eventsData, catsData] = await Promise.all([
        apiRequest('/api/events'),
        apiRequest('/api/categories'),
      ]);
      setEvents(Array.isArray(eventsData) ? eventsData : []);
      setCategories(Array.isArray(catsData) ? catsData : []);
    } catch (err) {
      setError(err.message || 'Failed to load admin data.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    const editParam = searchParams.get('edit');
    if (editParam) setEditingId(Number(editParam));
  }, [searchParams]);

  const editingEvent = events.find((ev) => ev.id === editingId) || null;

  const handleSaveEvent = async (payload, eventId) => {
    if (eventId) {
      const updated = await apiRequest(`/api/events/${eventId}`, {
        method: 'PUT',
        body: JSON.stringify(payload),
      });
      setEvents((prev) => prev.map((ev) => (ev.id === eventId ? updated : ev)));
      setEditingId(null);
      setSearchParams({});
      setNotice(`Updated event "${updated.name}".`);
    } else {
      const created = await apiRequest('/api/events', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      setEvents((prev) => [...prev, created]);
      setNotice(`Created event "${created.name}".`);
    }
  };

  const handleAddSeats = async (eventId) => {
    setError('');
    const raw = seatInputs[eventId];
    const count = raw === undefined || raw === '' ? NaN : Number(raw);
    if (!Number.isInteger(count) || count < 1) {
      setError('Seats to add must be a whole number of at least 1.');
      return;
    }
    try {
      const updated = await apiRequest(`/api/events/${eventId}/add-seats`, {
        method: 'POST',
        body: JSON.stringify({ seats: count }),
      });
      setEvents((prev) => prev.map((ev) => (ev.id === eventId ? updated : ev)));
      setSeatInputs((prev) => ({ ...prev, [eventId]: '' }));
      setNotice(`Added ${count} seats to "${updated.name}".`);
    } catch (err) {
      setError(err.message || 'Failed to add seats.');
    }
  };

  const handleDeleteEvent = async (eventId) => {
    setError('');
    try {
      await apiRequest(`/api/events/${eventId}`, { method: 'DELETE' });
      setEvents((prev) => prev.filter((ev) => ev.id !== eventId));
      if (editingId === eventId) setEditingId(null);
      setNotice('Event removed from upcoming listings.');
    } catch (err) {
      setError(err.message || 'Failed to delete event.');
    }
  };

  const handleCreateCategory = async (name) => {
    setError('');
    try {
      const created = await apiRequest('/api/categories', {
        method: 'POST',
        body: JSON.stringify({ name }),
      });
      setCategories((prev) => [...prev, created]);
      return true;
    } catch (err) {
      setError(err.message || 'Unable to add category.');
      return false;
    }
  };

  const handleDeleteCategory = async (categoryId) => {
    setError('');
    try {
      await apiRequest(`/api/categories/${categoryId}`, { method: 'DELETE' });
      setCategories((prev) => prev.filter((c) => c.id !== categoryId));
    } catch (err) {
      setError(err.message || 'Unable to delete category.');
    }
  };

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <h1 className="text-2xl font-bold text-slate-900">Admin Console</h1>
      <p className="mt-1 text-sm text-slate-600">
        Create, update, or retire events, add capacity, and maintain event categories.
      </p>

      {notice && (
        <div
          role="status"
          className="mt-4 rounded-md border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-900"
        >
          {notice}
        </div>
      )}
      {error && (
        <div
          role="alert"
          className="mt-4 rounded-md border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-800"
        >
          {error}
        </div>
      )}

      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <AdminEventForm
            editingEvent={editingEvent}
            categories={categories}
            onSave={handleSaveEvent}
            onCancelEdit={() => {
              setEditingId(null);
              setSearchParams({});
            }}
          />
        </div>

        <AdminCategoriesPanel
          categories={categories}
          onCreate={handleCreateCategory}
          onDelete={handleDeleteCategory}
        />
      </div>

      <section className="mt-8 rounded-lg border border-slate-200 bg-white p-5">
        <h2 className="text-lg font-semibold text-slate-900">Manage Upcoming Events</h2>
        {loading ? (
          <div className="mt-4 h-32 animate-pulse rounded bg-slate-200" />
        ) : events.length === 0 ? (
          <p className="mt-4 text-sm text-slate-600">No upcoming events created yet.</p>
        ) : (
          <div className="mt-4 divide-y divide-slate-200">
            {events.map((ev) => (
              <div
                key={ev.id}
                data-testid={`admin-event-${ev.id}`}
                className="flex flex-col justify-between gap-4 py-4 md:flex-row md:items-center"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs text-slate-500">{ev.event_code}</span>
                    <h3 className="font-semibold text-slate-900">{ev.name}</h3>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-xs text-slate-700">
                      {ev.category}
                    </span>
                  </div>
                  <p className="mt-1 text-sm text-slate-600">
                    {ev.venue} · {formatEventDate(ev.date_time || ev.event_startdate)} · $
                    {Number(ev.ticket_price).toFixed(2)} ·{' '}
                    <strong className="text-slate-900">{ev.seats_available} seats</strong>
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <div className="flex items-center gap-1.5">
                    <input
                      type="number"
                      min="1"
                      step="1"
                      aria-label="Add seats"
                      placeholder="Seats"
                      value={seatInputs[ev.id] ?? ''}
                      onChange={(e) =>
                        setSeatInputs((prev) => ({ ...prev, [ev.id]: e.target.value }))
                      }
                      className="w-20 rounded-md border border-slate-300 px-2.5 py-1.5 text-sm"
                    />
                    <button
                      type="button"
                      onClick={() => handleAddSeats(ev.id)}
                      className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-800 hover:bg-slate-50"
                    >
                      Add seats
                    </button>
                  </div>

                  <button
                    type="button"
                    onClick={() => setEditingId(ev.id)}
                    className="rounded-md border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDeleteEvent(ev.id)}
                    className="rounded-md border border-red-300 px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50"
                  >
                    Delete
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
