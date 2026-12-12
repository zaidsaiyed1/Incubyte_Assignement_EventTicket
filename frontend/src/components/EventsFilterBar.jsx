import { Search } from 'lucide-react';

export function EventsFilterBar({
  filters,
  categories,
  onFilterChange,
  onSearch,
  onReset,
}) {
  return (
    <form
      onSubmit={onSearch}
      aria-label="Filter events"
      className="mt-6 rounded-lg border border-slate-200 bg-white p-4"
    >
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label htmlFor="filter-name" className="block text-xs font-medium text-slate-600">
            Search name
          </label>
          <input
            id="filter-name"
            type="search"
            placeholder="e.g. Jazz Night"
            value={filters.name}
            onChange={onFilterChange('name')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="filter-venue" className="block text-xs font-medium text-slate-600">
            Venue
          </label>
          <input
            id="filter-venue"
            type="text"
            placeholder="e.g. Main Hall"
            value={filters.venue}
            onChange={onFilterChange('venue')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="filter-category" className="block text-xs font-medium text-slate-600">
            Category
          </label>
          <input
            id="filter-category"
            type="text"
            list="filter-categories-list"
            placeholder="e.g. concert"
            value={filters.category}
            onChange={onFilterChange('category')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
          />
          <datalist id="filter-categories-list">
            {categories.map((cat) => (
              <option key={cat.id} value={cat.name} />
            ))}
          </datalist>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div>
            <label htmlFor="filter-min-price" className="block text-xs font-medium text-slate-600">
              Min price
            </label>
            <input
              id="filter-min-price"
              type="number"
              min="0"
              step="0.01"
              value={filters.min_price}
              onChange={onFilterChange('min_price')}
              className="mt-1 block w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
            />
          </div>
          <div>
            <label htmlFor="filter-max-price" className="block text-xs font-medium text-slate-600">
              Max price
            </label>
            <input
              id="filter-max-price"
              type="number"
              min="0"
              step="0.01"
              value={filters.max_price}
              onChange={onFilterChange('max_price')}
              className="mt-1 block w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
            />
          </div>
        </div>

        <div>
          <label htmlFor="filter-start-date" className="block text-xs font-medium text-slate-600">
            From date
          </label>
          <input
            id="filter-start-date"
            type="date"
            value={filters.start_date}
            onChange={onFilterChange('start_date')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="filter-end-date" className="block text-xs font-medium text-slate-600">
            To date
          </label>
          <input
            id="filter-end-date"
            type="date"
            value={filters.end_date}
            onChange={onFilterChange('end_date')}
            className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div className="flex items-end gap-2 sm:col-span-2">
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-4 py-1.5 text-sm font-medium text-white hover:bg-slate-800"
          >
            <Search className="h-4 w-4" aria-hidden="true" />
            <span>Apply filters</span>
          </button>
          <button
            type="button"
            onClick={onReset}
            className="rounded-md border border-slate-300 px-3.5 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Reset
          </button>
        </div>
      </div>
    </form>
  );
}
