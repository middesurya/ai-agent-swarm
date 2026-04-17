import Link from "next/link";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { getLatestInsight } from "@/lib/content";

export default function HomePage() {
  const insight = getLatestInsight();

  if (!insight) {
    return (
      <div className="empty">
        <h1>AI Trading Insights</h1>
        <p>
          The first weekly insight has not been generated yet. Run{" "}
          <code>agent-swarm trading-insight</code> locally or wait for the
          scheduled GitHub Action.
        </p>
      </div>
    );
  }

  const seo = insight.seo;
  const brief = insight.reddit_brief;

  return (
    <article>
      <h1>{seo?.title ?? insight.topic}</h1>
      <p className="meta">
        Week of{" "}
        <time dateTime={insight.timestamp}>
          {new Date(insight.timestamp).toLocaleDateString(undefined, {
            year: "numeric",
            month: "long",
            day: "numeric",
          })}
        </time>
        {brief ? (
          <>
            {" "}· Sourced from{" "}
            {Array.from(
              new Set(
                brief.chosen_pain_point.evidence_posts.map((p) => "r/" + p.subreddit),
              ),
            ).join(", ")}
          </>
        ) : null}
      </p>

      {brief ? (
        <div className="pain-card">
          <h3>Pain point: {brief.chosen_pain_point.theme}</h3>
          <p>{brief.chosen_pain_point.summary}</p>
          <ul>
            {brief.chosen_pain_point.evidence_posts.slice(0, 5).map((p) => (
              <li key={p.id}>
                <a href={p.permalink} target="_blank" rel="noreferrer">
                  r/{p.subreddit}: {p.title}
                </a>
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {seo ? (
        <div className="prose">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>{seo.body}</ReactMarkdown>
          {seo.keywords.length > 0 ? (
            <div className="keywords">
              {seo.keywords.map((k) => (
                <span key={k}>{k}</span>
              ))}
            </div>
          ) : null}
        </div>
      ) : null}

      <p style={{ marginTop: "3rem" }}>
        <Link href="/archive">Browse past insights →</Link>
      </p>
    </article>
  );
}
