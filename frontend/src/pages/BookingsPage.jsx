import { useCallback, useEffect, useState } from 'react';
import { Ban, Calendar, CheckCircle2, MapPin, Ticket } from 'lucide-react';
import { Link } from 'react-router-dom';
import { apiRequest } from '../api/client';
import { formatEventDate } from '../components/EventCard';

export function BookingsPage() {
  const [bookings, setBookings] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [cancellingId, setCancellingId] = useState(null);

  const loadBookings = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiRequest('/api/bookings/me');
      setBookings(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Unable to load your bookings.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadBookings();
  }, [loadBookings]);

  const handleCancel = async (bookingId) => {
    setError('');
    setCancellingId(bookingId);
    try {
      const updated = await apiRequest(`/api/bookings/${bookingId}/cancel`, {
        method: 'POST',
        body: JSON.stringify({}),
      });
      setBookings((prev) =>
        prev.map((item) => (item.id === bookingId ? { ...item, ...updated } : item))
      );
    } catch (err) {
      setError(err.message || 'Unable to cancel booking.');
    } finally {
      setCancellingId(null);
    }
  };

  return (
    <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">My Bookings</h1>
          <p className="mt-1 text-sm text-slate-600">
            Review your reservations and cancel confirmed tickets before an event begins.
          </p>
        </div>
        <Link
          to="/"
          className="rounded-md border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          Browse events
        </Link>
      </div>

      {error && (
        <div
          role="alert"
          className="mt-6 rounded-md border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
        >
          {error}
        </div>
      )}

      {loading ? (
        <div className="mt-6 space-y-3" role="status" aria-busy="true">
          {Array.from({ length: 3 }).map((_, idx) => (
            <div key={idx} className="h-28 animate-pulse rounded-lg bg-slate-200" />
          ))}
        </div>
      ) : bookings.length === 0 ? (
        <div
          role="status"
          className="mt-6 rounded-lg border border-dashed border-slate-300 bg-white px-6 py-12 text-center"
        >
          <Ticket className="mx-auto h-10 w-10 text-slate-400" aria-hidden="true" />
          <p className="mt-3 text-base font-medium text-slate-900">No bookings yet</p>
          <p className="mt-1 text-sm text-slate-600">
            Reserve tickets from Upcoming Events to see them here.
          </p>
        </div>
      ) : (
        <div className="mt-6 space-y-3">
          {bookings.map((booking) => {
            const eventStart = new Date(booking.event_startdate);
            const hasStarted =
              !Number.isNaN(eventStart.getTime()) && eventStart <= new Date();
            const isConfirmed = booking.status === 'confirmed';
            const canCancel = isConfirmed && !hasStarted;

            return (
              <article
                key={booking.id}
                data-testid={`booking-card-${booking.id}`}
                className="flex flex-col justify-between gap-4 rounded-lg border border-slate-200 bg-white p-5 sm:flex-row sm:items-center"
              >
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-base font-semibold text-slate-900">
                      {booking.event_name}
                    </h2>
                    <span className="font-mono text-xs text-slate-500">
                      {booking.event_code}
                    </span>
                    <span
                      className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium capitalize ${
                        isConfirmed
                          ? 'bg-emerald-50 text-emerald-800'
                          : 'bg-slate-100 text-slate-600'
                      }`}
                    >
                      {isConfirmed ? (
                        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                      ) : (
                        <Ban className="h-3.5 w-3.5" aria-hidden="true" />
                      )}
                      <span>{booking.status}</span>
                    </span>
                  </div>

                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-600">
                    <span className="inline-flex items-center gap-1">
                      <MapPin className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                      {booking.event_venue}
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <Calendar className="h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
                      {formatEventDate(booking.event_startdate)}
                    </span>
                  </div>

                  <p className="text-xs text-slate-500">
                    Booked on {formatEventDate(booking.created_at)}
                  </p>
                </div>

                <div className="flex items-center justify-between gap-4 border-t border-slate-100 pt-3 sm:border-t-0 sm:pt-0">
                  <div className="text-left sm:text-right">
                    <p className="text-sm font-medium text-slate-700">
                      {booking.tickets} ticket{booking.tickets > 1 ? 's' : ''}
                    </p>
                    <p className="text-lg font-bold text-slate-900">
                      ${Number(booking.total_price).toFixed(2)}
                    </p>
                  </div>

                  {canCancel && (
                    <button
                      type="button"
                      disabled={cancellingId === booking.id}
                      onClick={() => handleCancel(booking.id)}
                      className="rounded-md border border-red-300 bg-white px-3.5 py-2 text-sm font-medium text-red-700 hover:bg-red-50 disabled:opacity-60"
                    >
                      {cancellingId === booking.id ? 'Cancelling...' : 'Cancel booking'}
                    </button>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}
    </main>
  );
}
