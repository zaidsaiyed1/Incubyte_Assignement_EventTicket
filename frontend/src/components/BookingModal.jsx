import { useEffect, useRef, useState } from 'react';
import { X } from 'lucide-react';

export function BookingModal({ event, onClose, onConfirm }) {
  const [tickets, setTickets] = useState('1');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const inputRef = useRef(null);

  useEffect(() => {
    inputRef.current?.focus();
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  if (!event) return null;

  const parsedCount = Number(tickets);
  const isWholePositive =
    Number.isInteger(parsedCount) && parsedCount >= 1 && parsedCount <= event.seats_available;
  const totalPreview =
    parsedCount > 0 ? (parsedCount * Number(event.ticket_price)).toFixed(2) : '0.00';

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (!isWholePositive) {
      setError(`Enter a whole number between 1 and ${event.seats_available}.`);
      return;
    }

    setSubmitting(true);
    try {
      await onConfirm(event.id, parsedCount);
    } catch (err) {
      setError(err.message || 'Could not complete booking.');
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="booking-modal-title"
        className="w-full max-w-md rounded-lg border border-slate-200 bg-white p-6"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 id="booking-modal-title" className="text-lg font-semibold text-slate-900">
              Book Tickets — {event.name}
            </h2>
            <p className="mt-0.5 text-sm text-slate-600">
              {event.venue} · {event.seats_available} seats available
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close booking dialog"
            className="rounded p-1 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        {error && (
          <div
            role="alert"
            className="mt-4 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800"
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label htmlFor="booking-tickets" className="block text-sm font-medium text-slate-700">
              Number of tickets
            </label>
            <input
              ref={inputRef}
              id="booking-tickets"
              type="number"
              min={1}
              max={event.seats_available}
              step={1}
              required
              value={tickets}
              onChange={(e) => setTickets(e.target.value)}
              className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-blue-600 focus:outline-none focus:ring-1 focus:ring-blue-600"
            />
          </div>

          <div className="flex items-center justify-between rounded-md bg-slate-50 px-4 py-3 text-sm">
            <span className="text-slate-600">Total price</span>
            <span className="text-lg font-bold text-slate-900">${totalPreview}</span>
          </div>

          <div className="flex items-center justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-md bg-blue-700 px-4 py-2 text-sm font-medium text-white hover:bg-blue-800 disabled:opacity-60"
            >
              {submitting ? 'Booking...' : 'Confirm booking'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
