# Reach comparison inputs

Run `python scripts/reach.py observations.csv --account HANDLE` from this skill's folder. Add `--hours 24 --tolerance 2` to compare readings at 22–26 hours or `--json` for every input count and pair difference. The default window is 72 hours ±6. Choose the window before reading outcomes. For chat-only use, apply the same rules to a table.

Start with the CSV header in `assets/reach-observations.csv`. Each row is one cumulative snapshot of a published post, with a stable ID and the elapsed hours since publication. Transcribe owner-visible labels or map an export explicitly. The tool reads this normalized CSV. Preserve the raw export.

When the screen gives only a rounded age such as “1w”, leave the age blank and use `--snapshot`. Provide one observation per post in this mode. It reports individual outcomes and omits rankings, medians and paired comparisons. Keep the visible age label and source with the observation.

| Field | Meaning |
| --- | --- |
| account, post_id | Consistent account identifier and post ID or canonical URL across snapshots. |
| scope | Use `public-member-organic` only for a confirmed public, entirely organic personal post. Page posts, groups, limited visibility, boosted posts and unknown visibility are excluded. |
| age_hours | Decimal hours between publication and observation. Use timestamps with time zones. An undated lifetime total cannot be placed in a 72-hour comparison. |
| impressions, out_of_network_pct | The post's impressions and the displayed **Out of network** percentage. Enter `32.5` or `32.5%` for 32.5 percent. Do not enter a fraction. |
| profile_viewers, followers_gained, saves, sends, link_visits | The corresponding counts attributed to this specific post. Never substitute account totals, Page visits, reactions, or video views. A missing cell means unknown. |
| members_reached | The distinct members and Pages LinkedIn estimates saw the post, across both network segments. |
| qualified_participants | Manually counted distinct external participants whose visible contribution adds a concrete practitioner question, implementation detail or relevant objection. Exclude the founder, duplicates and generic praise. Use zero only after reviewing the thread. |
| pair, arm | Optional matched topic pair and either `control` or `trial`. Assign before publication. For baseline-only observations leave both blank. |

Keep one reading per post nearest the target age. Ties use the earlier reading. A conflicting duplicate at the chosen age needs review. Invalid, missing or zero impressions exclude the observation from rate comparisons. Absent optional outcomes remain unknown. Count fields accept plain integers and quoted comma-separated thousands.

The JSON gives per-post inputs, estimated external impressions, observed percentage, profile viewers and qualified participants per 1,000 impressions, medians with the count of known values, trial-minus-control differences and exclusions. The percentage delta is in percentage points. Use the absolute numbers beside the rates. LinkedIn rounds its measurements. An estimated external impression is neither an identified person nor a guaranteed unique viewer. [Metric definitions](https://www.linkedin.com/help/linkedin/answer/a523040/)

A pair requires one distinct post per arm at the selected age. Match intended audience, surface, format, distribution and CTA when designing the pair. The tool checks account, declared scope and observation age. Topic fit, post attribution, and the quality of comments need human judgment. A blank or incomplete pair supports no conclusion about the format.
