# Prompt Log: summarize prompt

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

## v4 on 30 articles (Dec 21, 2026)
Result: 30/30 parsed (goal was at least 95%). Goal met.
Checked: "The BBC reports" in the pension article is faithful; the source
text names the BBC.
Problems seen:
- Region wrongly "not stated" for Poundland (text names UK and Ireland)
- Flag true on only 7/30; may be too lenient
- 14/30 labeled "other", including finance-relevant stories (Lemme $1bn sale,
  Poundland administration)
- Tariff stories split between geopolitics and other
- Many articles are not finance-relevant (soft play centres, Travelodge),
  and the model strains to write why_it_matters for them
- Still not counting retries
Decision: v4 is acceptable for M4. A v5 could fix region, tariffs, and add a
relevance field.

## v5: relevance field, tariff rule, region fix, second example
**Changes:** added finance_relevant (true/false; if false, why_it_matters is
"Not relevant to markets."); tariffs/trade deals always geopolitics; company
deals -> equities, rescues -> credit; region = any place named in the text;
second good/bad example; flag now for serious allegations or titles the
summary doesn't answer.

**Result:** 10/10 and 30/30 parsed.

**Better:**
- "other" down from 14 to 8 of 30
- Tariff stories consistently geopolitics
- No filler openings in the 30 run
- Flag splits 14 true / 16 false; Huang and Evri flagged
- 5 non-finance stories marked not relevant

**Still wrong:**
- Region over-corrected: "UK and Ireland" for Bank of England and inflation
  stories, towns used as regions (TO CHECK against CSV)
- finance_relevant inconsistent (soft play true, Travelodge false)
- Poundland labeled credit, equities or other across stories
- Flag fires often on "title not answered by summary"
- Retries still not counted

**Lesson:** a fix for one field (region) can overshoot; each version must
be re-checked against every earlier problem. v5 is the best version so far.


# Prompt Log: briefing
Briefing uses Haiku 5.5 for simplicity and cost. Open question: would Sonnet write a better brief? To test in M6 if there's time.

Brief Version 1:
Starting with a max token usage of 800, the output was cutoff, most likely that the model hit the cap mid-answer. 

In Top Story [1] never named the central bank, only item [2] says Bank of England, so the model blended two items.
Only items [1] to [8] are cited. [9] never appears despite "cover every item" in brief_v1. 
"What to Watch Next" has no [n]

## Brief v1 (Dec 25, 2026)
Model: claude-haiku-5-5, max_tokens 1500. Input: 9 numbered summaries from stage 1.
Checks in code: valid [n] numbers, every item cited, every line cited, no URLs.
Result: passed on attempt 1. 485 words, 2057 in / 1003 out, $0.0007.
Links added after validation by add_links; checked by hand, they match the stories.

Fixed during development:
- Output cut off at 800 tokens (last section unfinished): cap raised to 1500
- Retry loop returned after the first failure: return moved outside the loop
- Checker passed briefs that skipped items or had uncited lines: now it fails them
- "Commerce Secretary Lutnick" came from outside knowledge: gone after adding
  the "don't carry names between items" rule

Still wrong:
- Item [1] never names the Bank of England (region "not stated"), but the brief
  says "The Bank of England's rate decision" in Top Story and again in
  What to Watch. The name was borrowed from item [2]. The rule didn't stop it.
- Wording drift: the item says Lutnick "said senators were citing fake news";
  the brief says he "called senators' claims fake news"
- 485 words against "about 300"
- Section fit: pension and whiskey stories are under Policy & Tech; the Lutnick
  hearing (geopolitics) is under Markets
- Huang allegation: stage 1 flagged it uncertain, but the flag doesn't reach
  the brief, so it reads like the other items
- A valid citation doesn't prove the cited item supports the claim

Error:
- the brief mentions "Western Asia", which isno where to be found in any item. The model added it from its own knowledge, violating the "no outside facts" rule. The citation was valid, so the checker couldn't catch it.
- The Top Story is irrelvant, due to the prompt saying to use item [1] as the top story.

# Summarize v6
- v6 was supposed to stop copying, but it barely did (3->2)
- meanwhile, rewording produced four small drift errors; v6 is a tradeoff, not an improvement