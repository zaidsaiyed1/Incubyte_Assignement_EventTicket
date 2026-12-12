import { Calendar, MapPin, Tag, Users } from 'lucide-react';
import { Link } from 'react-router-dom';

export function formatEventDate(isoString) {
  if (!isoString) return 'TBA';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function EventCard({ event, onBook, isAdmin = false }) {
  const startDate = new Date(event.date_time || event.event_startdate);
  const hasStarted = !Number.isNaN(startDate.getTime()) && startDate <= new Date();
  const isSoldOut = Number(event.seats_available) <= 0;
  const isBookable = !hasStarted && !isSoldOut;

  return (
    <article
      data-testid={`event-card-${event.id}`}
      className="flex flex-col justify-between rounded-lg border border-slate-200 bg-white p-5"
    >
      <div>
        <div className="flex items-start justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="inline-flex items-center gap-1 rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
              <Tag className="h-3 w-3" aria-hidden="true" />
              <span>{event.category}</span>
            </span>
            {hasStarted && (
              <span className="rounded bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800">
                Already started
              </span>
            )}
          </div>
          <span className="font-mono text-xs text-slate-500">{event.event_code}</span>
        </div>

        <h2 className="mt-3 text-lg font-semibold text-slate-900">{event.name}</h2>

        <dl className="mt-3 space-y-1.5 text-sm text-slate-600">
          <div className="flex items-center gap-2">
            <MapPin className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
            <dd>{event.venue}</dd>
          </div>
          <div className="flex items-center gap-2">
            <Calendar className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
            <dd>{formatEventDate(event.date_time || event.event_startdate)}</dd>
          </div>
          <div className="flex items-center gap-2">
            <Users className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
            <dd className={isSoldOut ? 'font-medium text-red-700' : 'text-slate-700'}>
              {isSoldOut ? 'Sold out (0 seats)' : `${event.seats_available} seats left`}
            </dd>
          </div>
        </dl>
      </div>

      <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4">
        <div>
          <span className="text-xs uppercase tracking-wide text-slate-500">Price</span>
          <p className="text-lg font-bold text-slate-900">
            ${Number(event.ticket_price).toFixed(2)}
          </p>
        </div>

        <div className="flex items-center gap-2">
          {isAdmin && (
            <Link
              to={`/admin?edit=${event.id}`}
              className="rounded-md border border-slate-300 px-2.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              Manage
            </Link>
          )}
          <button
            type="button"
            disabled={!isBookable}
            onClick={() => onBook(event)}
            className="rounded-md bg-blue-700 px-3.5 py-2 text-sm font-medium text-white hover:bg-blue-800 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-500"
          >
            {isSoldOut ? 'Sold out' : hasStarted ? 'Event started' : 'Book tickets'}
          </button>
        </div>
      </div>
    </article>
  );
}
