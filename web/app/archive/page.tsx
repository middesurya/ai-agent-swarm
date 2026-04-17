import Link from "next/link";
import { getAllInsights } from "@/lib/content";

export const metadata = {
  title: "Archive — AI Trading Insights",
};

export default function ArchivePage() {
  const insights = getAllInsights();

  if (insights.length === 0) {
    return (
      <div className="empty">
        <h1>Archive</h1>
        <p>No insights published yet. Check back next Monday.</p>
      </div>
    );
  }

  return (
    <section>
      <h1>Archive</h1>
      <p className="meta">{insights.length} weekly insights published.</p>
      <ul className="archive-list">
        {insights.map((insight, idx) => {
          const slug = insight.seo?.slug ?? `run-${idx}`;
          const title = insight.seo?.title ?? insight.topic;
          const date = new Date(insight.timestamp);
          return (
            <li key={slug}>
              <Link href={`/insights/${slug}`}>{title}</Link>
              <time dateTime={insight.timestamp}>
                {date.toLocaleDateString(undefined, {
                  year: "numeric",
                  month: "long",
                  day: "numeric",
                })}
              </time>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
