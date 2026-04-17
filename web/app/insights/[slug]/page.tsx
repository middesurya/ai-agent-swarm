import { notFound } from "next/navigation";
import Link from "next/link";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { getAllInsights, getInsightBySlug } from "@/lib/content";

export function generateStaticParams() {
  return getAllInsights()
    .map((i) => i.seo?.slug)
    .filter((s): s is string => typeof s === "string")
    .map((slug) => ({ slug }));
}

export function generateMetadata({ params }: { params: { slug: string } }) {
  const insight = getInsightBySlug(params.slug);
  if (!insight?.seo) return {};
  return {
    title: insight.seo.title,
    description: insight.seo.meta_description,
  };
}

export default function InsightPage({ params }: { params: { slug: string } }) {
  const insight = getInsightBySlug(params.slug);
  if (!insight || !insight.seo) notFound();

  const brief = insight.reddit_brief;
  const seo = insight.seo;

  return (
    <article>
      <p className="meta">
        <Link href="/archive">← Archive</Link>
      </p>
      <h1>{seo.title}</h1>
      <p className="meta">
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
    </article>
  );
}
