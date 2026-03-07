"use client";

const CATEGORIES = [
  { value: "", label: "All" },
  { value: "travel", label: "Travel" },
  { value: "cash_back", label: "Cash Back" },
  { value: "balance_transfer", label: "Balance Transfer" },
  { value: "secured", label: "Secured" },
  { value: "student", label: "Student" },
  { value: "business", label: "Business" },
  { value: "rewards", label: "Rewards" },
] as const;

export type SortOption = "best_match" | "lowest_fee" | "highest_bonus";

interface ProductFilterBarProps {
  selectedCategory: string;
  onCategoryChange: (category: string) => void;
  sortBy: SortOption;
  onSortChange: (sort: SortOption) => void;
}

export function ProductFilterBar({
  selectedCategory,
  onCategoryChange,
  sortBy,
  onSortChange,
}: ProductFilterBarProps) {
  return (
    <div className="space-y-3">
      <div
        className="flex gap-2 overflow-x-auto scroll-smooth snap-x pb-2 scrollbar-hide"
        role="tablist"
        aria-label="Product categories"
      >
        {CATEGORIES.map((cat) => (
          <button
            key={cat.value}
            role="tab"
            aria-selected={selectedCategory === cat.value}
            onClick={() => onCategoryChange(cat.value)}
            className={`shrink-0 snap-start rounded-full px-4 py-1.5 text-sm font-medium transition-colors ${
              selectedCategory === cat.value
                ? "bg-electric-blue text-white"
                : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            }`}
          >
            {cat.label}
          </button>
        ))}
      </div>
      <div className="flex justify-end">
        <select
          value={sortBy}
          onChange={(e) => onSortChange(e.target.value as SortOption)}
          className="rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-sm text-gray-700"
          aria-label="Sort recommendations"
        >
          <option value="best_match">Best Match</option>
          <option value="lowest_fee">Lowest Fee</option>
          <option value="highest_bonus">Highest Bonus</option>
        </select>
      </div>
    </div>
  );
}
