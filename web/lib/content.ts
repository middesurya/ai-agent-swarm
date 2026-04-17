import fs from "node:fs";
import path from "node:path";

export type StageResult = {
  stage_name: string;
  cost_usd: number;
  duration_ms: number;
  success: boolean;
  error: string | null;
};

export type RedditPost = {
  id: string;
  subreddit: string;
  title: string;
  url: string;
  permalink: string;
  score: number;
  num_comments: number;
  selftext: string;
  created_utc: number;
};

export type RedditPainPoint = {
  theme: string;
  summary: string;
  severity: number;
  frequency: number;
  evidence_posts: RedditPost[];
};

export type TradingInsightBrief = {
  week_of: string;
  chosen_pain_point: RedditPainPoint;
  candidate_pain_points: RedditPainPoint[];
  recommended_angle: string;
};

export type SEOContent = {
  title: string;
  meta_description: string;
  body: string;
  keywords: string[];
  slug: string;
};

export type SocialMediaPosts = {
  twitter: string[];
  linkedin: string;
  instagram_caption: string;
  hashtags: string[];
};

export type NewsletterDraft = {
  subject_line: string;
  preview_text: string;
  body_html: string;
  body_plain: string;
};

export type Insight = {
  topic: string;
  timestamp: string;
  reddit_brief: TradingInsightBrief | null;
  seo: SEOContent | null;
  social: SocialMediaPosts | null;
  newsletter: NewsletterDraft | null;
  stage_results: StageResult[];
  total_cost_usd: number;
  total_duration_ms: number;
};

const CONTENT_DIR = path.join(process.cwd(), "content", "insights");

function readJson(fp: string): Insight | null {
  try {
    const raw = fs.readFileSync(fp, "utf-8");
    return JSON.parse(raw) as Insight;
  } catch {
    return null;
  }
}

export function listInsightFiles(): string[] {
  if (!fs.existsSync(CONTENT_DIR)) return [];
  return fs
    .readdirSync(CONTENT_DIR)
    .filter((f) => f.endsWith(".json") && f !== "latest.json")
    .sort()
    .reverse();
}

export function getAllInsights(): Insight[] {
  return listInsightFiles()
    .map((f) => readJson(path.join(CONTENT_DIR, f)))
    .filter((i): i is Insight => i !== null);
}

export function getInsightBySlug(slug: string): Insight | null {
  const insights = getAllInsights();
  return insights.find((i) => i.seo?.slug === slug) ?? null;
}

export function getLatestInsight(): Insight | null {
  const latest = path.join(CONTENT_DIR, "latest.json");
  if (fs.existsSync(latest)) {
    return readJson(latest);
  }
  const all = getAllInsights();
  return all[0] ?? null;
}
