import { Plus, Trash2 } from 'lucide-react';
import { useState } from 'react';

export function AdminCategoriesPanel({ categories, onCreate, onDelete }) {
  const [newCategory, setNewCategory] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    const cleaned = newCategory.trim();
    if (!cleaned) return;
    const created = await onCreate(cleaned);
    if (created) setNewCategory('');
  };

  return (
    <section className="rounded-lg border border-slate-200 bg-white p-5">
      <h2 className="text-lg font-semibold text-slate-900">Categories</h2>
      <form onSubmit={handleSubmit} className="mt-3 flex gap-2">
        <label htmlFor="new-category-name" className="sr-only">
          New category name
        </label>
        <input
          id="new-category-name"
          type="text"
          placeholder="New category name"
          value={newCategory}
          onChange={(e) => setNewCategory(e.target.value)}
          className="block w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
        />
        <button
          type="submit"
          className="inline-flex shrink-0 items-center gap-1 rounded-md bg-slate-900 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-800"
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          <span>Add category</span>
        </button>
      </form>

      <ul className="mt-4 divide-y divide-slate-100">
        {categories.map((cat) => (
          <li key={cat.id} className="flex items-center justify-between py-2 text-sm">
            <span className="font-medium text-slate-800">{cat.name}</span>
            <button
              type="button"
              onClick={() => onDelete(cat.id)}
              aria-label={`Delete category ${cat.name}`}
              className="rounded p-1 text-slate-500 hover:bg-red-50 hover:text-red-700"
            >
              <Trash2 className="h-4 w-4" aria-hidden="true" />
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
