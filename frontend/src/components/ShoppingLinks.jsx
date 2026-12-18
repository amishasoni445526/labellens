import { ExternalLink, ShoppingBag } from 'lucide-react';

const STORES = [
  { key: 'amazon', label: 'Amazon' },
  { key: 'swiggy', label: 'Swiggy' },
  { key: 'blinkit', label: 'Blinkit' },
  { key: 'zomato', label: 'Zomato' },
  { key: 'bigbasket', label: 'BigBasket' },
];

export default function ShoppingLinks({ links = {}, query = '' }) {
  const entries = STORES.filter((s) => links?.[s.key]);
  if (!entries.length) return null;

  return (
    <div className="flex flex-wrap items-center gap-1.5 pt-2">
      <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-[#5A655D] mr-0.5">
        <ShoppingBag className="h-3 w-3" aria-hidden="true" />
        Search:
      </span>
      {entries.map((store) => (
        <a
          key={store.key}
          href={links[store.key]}
          target="_blank"
          rel="noopener noreferrer"
          aria-label={`Search ${query || 'product'} on ${store.label}`}
          className="inline-flex items-center gap-1 rounded-full border border-[#D5DBD0] bg-white px-2.5 py-0.5 text-[11px] font-semibold text-[#151B16] hover:border-[#0F7657] hover:bg-[#E8F5EF] hover:text-[#0F7657] transition"
        >
          {store.label}
          <ExternalLink className="h-2.5 w-2.5 opacity-60" aria-hidden="true" />
        </a>
      ))}
    </div>
  );
}
