import { useEffect, useState } from 'react';

const EMPTY_FORM = {
  event_code: '',
  name: '',
  venue: '',
  category: '',
  event_startdate: '',
  event_enddate: '',
  ticket_price: '',
  seats_available: '',
};

function toLocalInputValue(iso) {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return '';
  const pad = (n) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(
    date.getHours()
  )}:${pad(date.getMinutes())}`;
}

export function AdminEventForm({ editingEvent, categories, onSave, onCancelEdit }) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (editingEvent) {
      setForm({
        event_code: editingEvent.event_code || '',
        name: editingEvent.name || '',
        venue: editingEvent.venue || '',
        category: editingEvent.category || '',
        event_startdate: toLocalInputValue(editingEvent.event_startdate || editingEvent.date_time),
        event_enddate: toLocalInputValue(editingEvent.event_enddate || editingEvent.date_time),
        ticket_price: String(editingEvent.ticket_price ?? ''),
        seats_available: String(editingEvent.seats_available ?? ''),
      });
    } else {
      setForm(EMPTY_FORM);
    }
    setError('');
  }, [editingEvent]);

  const updateField = (key) => (e) => {
    setForm((prev) => ({ ...prev, [key]: e.target.value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const startIso = form.event_startdate
        ? new Date(form.event_startdate).toISOString()
        : '';
      const endIso = form.event_enddate
        ? new Date(form.event_enddate).toISOString()
        : startIso;

      const payload = {
        event_code: form.event_code.trim(),
        name: form.name.trim(),
        venue: form.venue.trim(),
        category: form.category.trim(),
        date_time: startIso,
        event_enddate: endIso,
        ticket_price: form.ticket_price,
        seats_available: Number(form.seats_available),
      };

      await onSave(payload, editingEvent?.id);
      if (!editingEvent) setForm(EMPTY_FORM);
    } catch (err) {
      setError(err.message || 'Unable to save event.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-slate-900">
          {editingEvent ? `Edit Event (${editingEvent.event_code})` : 'Create Event'}
        </h2>
        {editingEvent && (
          <button
            type="button"
            onClick={onCancelEdit}
            className="text-sm font-medium text-slate-600 hover:text-slate-900"
          >
            Cancel edit
          </button>
        )}
      </div>

      {error && (
        <div
          role="alert"
          className="mt-3 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800"
        >
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div>
          <label htmlFor="admin-event-code" className="block text-xs font-medium text-slate-700">
            Event code
          </label>
          <input
            id="admin-event-code"
            type="text"
            required
            value={form.event_code}
            onChange={updateField('event_code')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="admin-event-name" className="block text-xs font-medium text-slate-700">
            Event name
          </label>
          <input
            id="admin-event-name"
            type="text"
            required
            value={form.name}
            onChange={updateField('name')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="admin-event-venue" className="block text-xs font-medium text-slate-700">
            Venue
          </label>
          <input
            id="admin-event-venue"
            type="text"
            required
            value={form.venue}
            onChange={updateField('venue')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="admin-event-category" className="block text-xs font-medium text-slate-700">
            Category
          </label>
          <input
            id="admin-event-category"
            type="text"
            list="admin-categories-list"
            required
            value={form.category}
            onChange={updateField('category')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
          />
          <datalist id="admin-categories-list">
            {categories.map((cat) => (
              <option key={cat.id} value={cat.name} />
            ))}
          </datalist>
        </div>

        <div>
          <label htmlFor="admin-event-start" className="block text-xs font-medium text-slate-700">
            Start date &amp; time
          </label>
          <input
            id="admin-event-start"
            type="datetime-local"
            required
            value={form.event_startdate}
            onChange={updateField('event_startdate')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="admin-event-end" className="block text-xs font-medium text-slate-700">
            End date &amp; time
          </label>
          <input
            id="admin-event-end"
            type="datetime-local"
            value={form.event_enddate}
            onChange={updateField('event_enddate')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="admin-event-price" className="block text-xs font-medium text-slate-700">
            Ticket price ($)
          </label>
          <input
            id="admin-event-price"
            type="number"
            min="0"
            step="0.01"
            required
            value={form.ticket_price}
            onChange={updateField('ticket_price')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="admin-event-seats" className="block text-xs font-medium text-slate-700">
            Initial seats
          </label>
          <input
            id="admin-event-seats"
            type="number"
            min="0"
            step="1"
            required
            value={form.seats_available}
            onChange={updateField('seats_available')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div className="sm:col-span-2 pt-2">
          <button
            type="submit"
            disabled={submitting}
            className="rounded-md bg-blue-700 px-4 py-2 text-sm font-medium text-white hover:bg-blue-800 disabled:opacity-60"
          >
            {submitting
              ? 'Saving...'
              : editingEvent
              ? 'Update event'
              : 'Create event'}
          </button>
        </div>
      </form>
    </section>
  );
}
