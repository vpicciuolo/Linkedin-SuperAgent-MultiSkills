# Analytics import guide

The local analyzer accepts CSV headers case-insensitively and recognizes common
aliases:

- impressions: `impressions`, `views`, `post impressions`;
- reactions: `reactions`, `likes`;
- comments: `comments`;
- reposts: `reposts`, `shares`;
- saves: `saves`, `bookmarks`;
- sends: `sends`, `shares in messages`;
- followers: `followers`, or pass `--followers`;
- title: `title`, `post`, `post title`, `hook`, `content`;
- published date: `published_at`, `date`, `created at`.

Numbers may contain commas, percent signs, or blanks. Blanks remain unknown.
Rows with zero or missing impressions cannot produce normalized rates and must
be listed separately.

Do not infer revenue or leads from engagement. Ask the user for their goal and
connect performance to that goal when the necessary fields exist.

## Comparing exports

By default, `analytics` excludes rows explicitly marked as paid in `is_paid`,
`paid` or `sponsored`. Check unknown funding status before drawing conclusions.
Use `--include-paid` to include those rows and `--metric click_through_rate`
to rank by clicks per impression. With `--json`, report the mapped headers,
missing counts, exclusions, date range, sample sizes, medians, averages and range.

For consistency with older reports, `engagement_rate` adds known reactions,
comments and reposts, then divides by impressions. Report missing components.
`engagement_with_saves_rate` includes saves when supplied. `follow_conversion`
uses profile views as its denominator, while `follow_rate` uses impressions.
Keep the metric definition constant across comparisons.

For out-of-network discovery, use the separate reach observation CSV in
`linkedin-analytics`. Compare public organic member posts at a similar age.
Treat differences as hypotheses and report any differences in format, timing
or audience that could affect the comparison.
