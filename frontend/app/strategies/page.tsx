import { StrategyCard } from "@/components/StrategyCard";
import { StrategyFilters } from "@/components/StrategyFilters";
import { api } from "@/lib/api";

interface SearchParams {
  market_category?: string;
  platform?: string;
  risk_level?: string;
  sort_by?: string;
}

export default async function StrategiesPage({
  searchParams,
}: {
  searchParams: SearchParams;
}) {
  let strategies: Awaited<ReturnType<typeof api.listStrategies>> = [];
  let error: string | null = null;

  try {
    strategies = await api.listStrategies(searchParams);
  } catch (e) {
    error = e instanceof Error ? e.message : "Failed to load strategies";
  }

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-2xl font-medium">Strategies</h1>
          <p className="text-sm text-text-secondary mt-1">
            {strategies.length} live · all on Polymarket
          </p>
        </div>
      </div>

      <div className="grid md:grid-cols-[220px_1fr] gap-6">
        <aside>
          <StrategyFilters initial={searchParams} />
        </aside>

        <div>
          {error ? (
            <div className="panel p-6 text-text-secondary">
              <div className="text-negative mb-2">Error loading strategies</div>
              <code className="text-data-sm">{error}</code>
              <p className="mt-3 text-sm">
                Check that the backend is running at{" "}
                <code className="data">{process.env.NEXT_PUBLIC_API_URL}</code>.
              </p>
            </div>
          ) : strategies.length === 0 ? (
            <div className="panel p-6 text-text-secondary">
              No strategies match your filters yet.
            </div>
          ) : (
            <div className="grid sm:grid-cols-2 xl:grid-cols-3 gap-4">
              {strategies.map((s) => (
                <StrategyCard key={s.id} s={s} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
