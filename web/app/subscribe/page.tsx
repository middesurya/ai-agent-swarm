export const metadata = {
  title: "Subscribe — AI Trading Insights",
};

export default function SubscribePage() {
  return (
    <section className="subscribe">
      <h1>Subscribe</h1>
      <p>
        Get one rigorously-analyzed trading pain point in your inbox every
        Monday. Always educational, never financial advice.
      </p>
      <form
        action="https://buttondown.email/api/emails/embed-subscribe/ai-trading-insights"
        method="post"
        target="popupwindow"
      >
        <input
          type="email"
          name="email"
          placeholder="you@example.com"
          required
        />
        <button type="submit">Subscribe</button>
      </form>
      <p className="meta" style={{ marginTop: "1rem" }}>
        Delivered by Buttondown. Unsubscribe any time.
      </p>
    </section>
  );
}
