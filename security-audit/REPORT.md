# Report

The client reads this report to decide whether the site is safe and what to do next. Build it from a copy of [`template.html`](template.html): its CSS is the Superhuit house style, which [`security-audit-light`](../security-audit-light/template.html) shares, and its body shows each component once. With `--v2-layout`, follow [`REPORT-v2.md`](REPORT-v2.md); with `--v1-layout`, [`REPORT-v1.md`](REPORT-v1.md).

## House style

Instrument Sans everywhere, no monospace; ink, grays and four status colours, set as variables at the top of the template. The template's `@font-face` reads `url("instrument-sans.woff2")`: leave it as is. [`render.sh`](render.sh) inlines [`fonts/InstrumentSans-Variable.woff2`](fonts/) in its place at render time, so the report HTML stays small and the PDF carries the font (licence: [`fonts/OFL.txt`](fonts/OFL.txt)). Opened straight in a browser, the HTML falls back to Helvetica.

- **Status**: a dot before a short label, `<span class="state s-ok">…</span>`. `s-ok` green: safe, done. `s-warn` purple: safe with an action pending, in progress, or a result the logs cannot settle. `s-bad` coral: compromised or exposed. `s-todo` slate: planned, not started.
- **Priority**: three small dots beside the section title, the filled ones `class="on"`, then a short label.
- **Subtitle**: `h3`, with a full-width rule above it; a gray suffix goes in its `<small>` ("Contrôles<small>heure suisse (CEST)</small>").
- **Count**: a section that lists items carries their number as a superscript of its title (`<h2>Autres constats<sup>4</sup></h2>`).

## Files

In the audit folder chosen in step 1 of [`SKILL.md`](SKILL.md) (create it when missing): `Rapport-incident-<Client>-<YYYY-MM-DD>.html` and the `.pdf` that [`render.sh`](render.sh) makes from it (`Security-report-<Client>-<YYYY-MM-DD>` in English). Edit the HTML and re-render; the PDF is never edited by hand. A correction edits that HTML, so the report keeps the layout it was built in.

## Sections, in order

Each section starts on a new page with a large title and a lead of one or two sentences. The running header carries `<Client>, rapport d'incident · confidentiel` and the month and year; set both in the template's `@page` rules, and the year in the closing page's footer ("© <aaaa> Superhuit").

1. **Cover** (full dark page): the bold SUPERHUIT wordmark, the client's short name as the title, the incident below it (CVE ids with non-breaking hyphens, `&#8209;`, so they never split), the sites as the list with each site's state as its superscript ("compromis", "exposé", "sain"), one sentence on the scope and the analysed period at the bottom, and the month and year. A title over 16 characters takes `class="long"` on its `<h1>`, over 32 `class="longer"`, so a long name stays on two or three lines; the subject and the list follow below it.
2. **Résumé:** priority dots for the verdict, the lead, a short paragraph with what grounds it and what stays open, the key figures as a KPI row, then the **Synthèse** table (below), a footnote for any environment left out, and the footnote with the date, the author (`git config user.name` and the agency) and the analysed period. The verdict follows the worst site: ●●● "Intervention urgente" (compromised, or exposed without a fix), ●●○ "Action à prévoir" (safe with an action pending), ●○○ "Aucune trace d'exploitation".
3. **Contexte:** what the vulnerability is in plain words, then the affected and fixed versions and the indicators it leaves, one bullet each. With two unrelated subjects (a webshell and a framework CVE), one `h3` each.
4. **Chronologie:** the event count as the title's superscript, then the `h3` "Événements" with the time zone as its suffix, a timeline table from disclosure (or first intrusion) to the last patch on the client's sites, and a `.note` stating how each hosting was patched and how that was verified, or the most likely scenario.
5. **Périmètre et méthode:** the lead says how and when the analysis ran (read-only), then three subtitles: **Hébergements** (one row per hosting, the hosting as the gray label, its sites beside it), **Contrôles** with the time zone as its suffix (check, period or scope), and **Limites** naming every gap from the hunt.
6. **Analyse <site>:** one section per site or per group of sites on the same hosting, on a dark page (`section class="dark"`) when it is compromised or exposed. Priority dots as in the summary, the verdict sentence as the lead, up to three big figures with their caption below, then one bullet per check family with its numbers. A `.note.alert` (coral rule) holds residual risk.
7. **Autres constats:** findings unrelated to the vulnerability that need action or have just been handled, their count as the title's superscript, one numbered card each, two per row. Every card carries its status at the top right, beside the number. A handled finding is `finding done` with `s-ok` "Corrigé le <dd.mm>", which greys its text; an open one keeps `finding` with `s-warn` for work under way ("En cours, fin le <dd.mm>", "En partie corrigé", "Chez <qui>", e.g. "Chez l'hébergeur") or `s-todo` for work not started ("Prévu le <dd.mm>"). The lead sentence says how many are corrected.
8. **Conclusions et recommandations:** three checklists under their subtitles, **Déjà fait** (`li class="done"`, `s-ok`), **Fortement recommandé** (`s-warn`), **Dans les prochaines semaines** (`s-todo`), each open item with who does it on the right. Then **Notre proposition**: the offer to carry out the follow-ups that fall to the agency, with the estimate when the user gave one. The sources close the section as one footnote line.
9. **Closing** (full dark page): the agency's contact block at the bottom, as in the template, and nothing else.

In English: Summary, Overview, Context, Timeline, Events, Scope and method, Hosting, Checks, Limits, Analysis, Other findings, Conclusions and recommendations, Done, Strongly recommended, In the coming weeks, Our offer; verdicts "Urgent action", "Action needed", "No sign of exploitation".

The template's fixed labels in English: running header "<Client>, incident report · confidential"; cover "Incident report · Confidential", scope line "A read-only analysis of the servers, from <date> to <date>. The superscripts give each site's state on <date>."; states "compromised", "exposed", "safe"; Synthèse headers "Check", "Result", "State on <date>", its rows "Compromise", "PHP patched", and its states: site "Compromised", "Exposed", "Safe, <action> to do", "Safe"; checks "Not exposed", "Attempts without effect", "No sign of exploitation", "No sign", "Yes, since <dd.mm hh:mm>", "No, planned for <dd.mm>"; finding statuses "Fixed on <date>", "Planned for <date>", "In progress, done by <date>", "With <who>", "Partly fixed"; "Prepared on <date> by <author>, Superhuit · period analysed <date> – <date>"; table headers "Date", "Event", "Check", "Period / scope"; subtitle suffixes "Swiss time", "Swiss time (CEST)"; notes "Status on our hosting." and "Residual risk."; "Sources:"; closing "Switzerland". In English, set `<html lang="en">` as well, so the PDF is tagged as English.

## Synthèse

The table under the summary's key figures, one `tbody` per site, so a site's rows never split across pages:

- the **site row** (`tr class="site"`): the site, with its environment and hosting in its `<small>`; the main reason for its state in one line; and its state on the analysis date: `s-bad` "Compromis" or "Exposé", `s-warn` "Sain, <action> à faire", or `s-ok` "Sain".
- then one **check row** each (`td class="check"`): the vulnerability's short name (exposure: "Non exposé", "Tentatives sans effet", "Aucune trace d'exploitation"), "Compromission", and "PHP corrigé" (with the date and time) or the stack's own patch. The result column gives the number or the proof; the state column says what it means: `s-bad` for compromised or exposed, `s-warn` for a result the logs cannot settle or a fix still pending, `s-ok` for safe.

## Key figures

A figure is a count or a duration the client can repeat: "2 ans" of exposure, "17/22" plugins behind, "0" calls to the webshell. In the summary's KPI row (two to five figures) the label sits above the figure and says what it counts in a few words; a unit goes in `<em>` (`47<em>jours</em>`), decimals or a denominator in `<small>` (`2<small>,2</small>`, `17<small>/22</small>`), and a figure that matters less takes `class="muted"`. In an analysis section, up to three big figures carry their caption below. Keep each figure to six characters or fewer.

## Writing for the client

- Dates as `dd.mm.yyyy`, times in the client's local time; the method section names the time zone once.
- A sensitive file found exposed is described by its kind and the kind of place it sat in. File paths and URLs stay out of the report.
- Access events the user confirmed in step 5 leave the findings.
- Recommendations are follow-ups the agency offers to carry out; when the user gives an estimate, state it in **Notre proposition** with the offer to re-estimate a subset.
- An action the user reports done during the session moves to **Déjà fait**. Each open item names who does it: the client, the agency, or the hosting provider.

## Render and check

```bash
<skill-dir>/render.sh <audit-folder>/<name>.html
```

It writes the PDF beside the HTML and one PNG per page into the scratchpad folder it prints. Read every PNG; fix splits with `break-inside: avoid` on the element or by trimming text, and re-render until every page passes. A section that runs a few lines onto a second page is trimmed rather than left to spill. Check too that the text is set in Instrument Sans: Helvetica in the PNGs means the `@font-face` url was changed.
