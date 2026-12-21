# Prompt Log: summarize prompt, versions 1 to 4

## How to read this log

A **prompt** is the written instructions sent to the model with each article.
I'm improving it one version at a time and recording what changed and why.

Every version was tested the same way, so comparisons are fair:
- Model: claude-haiku-5-5, thinking off, max_tokens 400
- Same 10 articles (first 10 rows of data/articles_2026-12-17.csv)
- Input: article title + RSS summary. Output: a JSON object with six fields
  (topic, region, one_line_summary, why_it_matters, affected_assets, uncertain)
- Up to 2 attempts per article (first try plus one retry)
- Results saved to data/results_v1.json ... results_v4.json

Terms:
- **Parsed**: reply was valid JSON with all fields and an allowed topic.
- **Faithful**: the output only says things found in the article text.
  A **hallucination** is a fact the model added from its own memory.
- **Flag**: uncertain.flag, true when the model thinks the text leaves
  something unclear. A flag that is always true tells the reader nothing.
- **Filler opening**: a one-liner starting "The article says..." or similar.



## Summary table

| Version | Parsed | Flag true | Filler openings | Outside facts / problems | Whiskey topic |
|---|---|---|---|---|---|
| v1 | 10/10 | 10 | 4 | "Commerce Secretary" (Lutnick), "Jensen" (Huang) | other |
| v2 | 10/10 | 10 | 4 | none found | geopolitics |
| v3 | 10/10 | 9 | 4 | "The BBC reports" (check source) | geopolitics |
| v4 | 10/10 | 5 | 2 | "The BBC reports" again (check source); Poundland region lost | geopolitics |

Counts are from my own reading of the JSON files.

## v1: basic instructions
**Prompt:** research-assistant role, use ONLY the provided text, write
"not stated" when missing, flag uncertainty, return six JSON fields.

**Result:** 10/10 parsed. Some replies came wrapped in code fences, which
strip_fences removed.

**Problems found:**
- Lutnick one-liner said "Commerce Secretary," a title in neither the title
  nor summary. Outside knowledge, despite "use ONLY the text."
- Huang one-liner added "Jensen," also from memory.
- affected_assets empty on all 10, even where Nvidia was named.
- Flag true on 10/10.
- Wording drift: "dismissing claims as fake news" is stronger than the
  source, which says he said senators were *citing* fake news.

**Lesson:** parsing 10/10 only proves the format works. Only reading outputs
against the source catches invented facts.

## v2: specific bans
**Changes:** banned outside "names, job titles, or background"; region and
affected_assets must be "named in the text"; why_it_matters may not add facts.

**Result:** 10/10 parsed.

**Better:** Lutnick title gone and the note says his role is not stated;
wording stayed close to the source; affected_assets filled in 4 times;
"Nvidia boss Huang" restored.

**Still wrong:** flag true 10/10; 4 filler openings; whiskey flipped from
other to geopolitics (inconsistent labels); a note complained that "Huang"
wasn't a full name (wasted tokens); Poundland/TikTok listed as "assets" even
though being named doesn't make something investable.

**Lesson:** a specific rule fixed a specific problem where a vague one
("use only the text") had not.

## v3: wording rules and a defined flag
**Changes:** "Rules for wording" section (no "The article says" openings,
don't strengthen or weaken attributed claims, don't infer region from
currency symbols or company names); why_it_matters under 30 words; use
"other" rather than stretch a topic; flag true ONLY if something needed to
understand the main event is missing; note length capped.

**Result:** 10/10 parsed.

**Better:** flag varied for the first time (9 true, 1 false); notes shorter
and more specific; Lutnick stayed clean.

**Still wrong:** the "no filler openings" rule failed (still 4); "The BBC"
appeared in one one-liner and may be invented; whiskey still geopolitics;
flag still true on 9/10.

**Lesson:** telling a model what NOT to do is weaker than showing it a good
example.

## v4: example, topic definitions, stricter flag
**Changes:** added a made-up Acme Corp good/bad one-liner example; rule not
to name the publication unless it appears in the text; one-line definition
for every topic ("other" covers single companies, single consumer products,
personal finance); flag true only if the text is confusing, contradicts
itself or says nothing beyond the title (missing details no longer count).

**Result:** 10/10 parsed.

**Better:**
- Filler openings down from 4 to 2.
- Flag now splits 5 true / 5 false, so it carries some information.
- The Acme example shaped the style without its wording leaking into outputs.
- Lutnick, Huang and the rates article all stayed faithful to the text.

**Still wrong:**
- Article 4 still opens "The BBC reports...", ignoring the publication rule
  (TO CHECK: does the CSV summary mention BBC?). Article 9 opens "The article
  offers...".
- Whiskey is still geopolitics. My definition of geopolitics ("disputes
  between governments") arguably includes tariffs, so the ambiguity is in my
  prompt, not just the model.
- New regression: Poundland region is "not stated" though the text says "UK
  and Ireland" (v3 got this right). The region rule is probably too broad.
- The flag may now be too lenient: Lutnick is false although his role is not
  in the text.
- The pension one-liner dropped the £83 figure from v3.

**Lesson:** fixing one problem can create another, so every version must be
re-checked against all the earlier problems, not just the ones I targeted.

## What I've learned
1. Parse rate and truthfulness are separate tests. All four versions parsed
   10/10, so parse rate could not tell them apart.
2. Specific rules beat vague ones. Examples and definitions beat prohibitions.
3. Even clear instructions are sometimes ignored, so I must read the outputs.
4. Output varies slightly from run to run, so judge across all 10 articles.
5. Check prompt file length before spending money on API calls.

## Open questions and limits
- Only 10 articles tested. Final test: 30 articles, goal at least 95% parsed.
- Faithfulness checks are by eye against RSS summaries and only partly done.
- The Huang story repeats a serious claim about a named person. The model
  matched the summary's wording, but anything built on it needs a source check.
- A 10/10 parse could hide retries. The code does not yet count how many
  articles needed a second attempt.
- The model only knows what a short RSS summary says.

## Decision
v4 is the best version so far (fewest filler openings, most useful flag).
Known issues are tracked above. Next: run v4 on 30 articles to test the 95%
parse target.