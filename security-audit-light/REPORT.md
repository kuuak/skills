# Report

The client reads this report to decide which actions to order. Build it from a copy of [`template.html`](template.html): its CSS is the Superhuit house style, shared with [`security-audit`](../security-audit/template.html), and its body shows each component once.

## House style

Instrument Sans everywhere, no monospace; ink, grays and four status colours, set as variables at the top of the template. The template's `@font-face` reads `url("instrument-sans.woff2")`: leave it as is. [`security-audit/render.sh`](../security-audit/render.sh) inlines the font from [`security-audit/fonts/`](../security-audit/fonts/) in its place at render time, so the report HTML stays small and the PDF carries the font (licence: `OFL.txt` there). Opened straight in a browser, the HTML falls back to Helvetica.

- **Status**: a dot before a short label, `<span class="state s-bad">…</span>`: `s-bad` coral for a finding to fix, `s-warn` purple for a finding to watch, `s-ok` green for a check in order.
- **Priority**: three small dots beside the section title, the filled ones `class="on"`, then a short label.
- **Subtitle**: `h3`, with a full-width rule above it.
- **Count**: a section that lists items carries their number as a superscript of its title (`<h2>À surveiller<sup>8</sup></h2>`).

## Files

In the audit folder chosen in step 1 of [`SKILL.md`](SKILL.md) (create it when missing): `Check-up-securite-<Client>-<YYYY-MM-DD>.html` and the `.pdf` rendered from it (`Security-check-up-<Client>-<YYYY-MM-DD>` in English). `<Client>` is the display name without accents, spaces turned into hyphens (`Solmani-SA`). Edit the HTML and re-render; the PDF is never edited by hand.

## Sections, in order

Each section starts on a new page. The running header carries `<site>, check-up sécurité` and the month and year; set both in the template's `@page` rules, and the year in the closing page's footer ("© <aaaa> Superhuit").

1. **Cover** (full dark page): the bold SUPERHUIT wordmark, the sites as the title, the client below, the three buckets with their counts as superscripts, one sentence on the scope at the bottom ("depuis l'extérieur", plus "et sur le serveur en lecture seule" with SSH), and the month and year. A title over 16 characters takes `class="long"` on its `<h1>`, over 32 `class="longer"`, so a long name stays on two or three lines; the subject and the list follow below it.
2. **Résumé:** priority dots for the verdict, a lead of one or two sentences, a short paragraph naming the findings to fix, the three counts as a KPI row (label above each figure; "Contrôles en ordre" stays `muted`), the **Synthèse** table (below), then the footnote with the date and author (`git config user.name` and the agency). The verdict follows the worst bucket present: ●●● "À corriger rapidement", ●●○ "À entretenir", ●○○ "En bon état". With an earlier check-up, the paragraph also says what changed since.
3. **À corriger** (dark pages): ●●● "Priorité haute", then the finding cards. With no finding to fix, leave the section out; the cover and résumé still show 0.
4. **À surveiller:** ●●○ "Priorité moyenne", then the finding cards.
5. **En ordre:** one table row per check that passed: the check in plain words, and its result. A finding fixed between the analysis and the report goes here, its result saying what was found and the date it was fixed.
6. **Actions proposées:** the reply instructions as the lead, the order table and its two totals, the legend with the validity line, then two subtitles: **Plan de maintenance**, the plan from [`ESTIMATES.md`](ESTIMATES.md) as the alternative to one-off actions, with its price when set (for a current client, step 1, the next step under the current arrangement in place of the plan); and **Périmètre et limites**: the date and method, every result step 4 marked not verifiable, and what an outside view cannot see (server files, logs, backups) when there was no SSH. **Périmètre et limites** never splits: with a long order table it moves whole to a second page.
7. **Closing** (full dark page): the agency's contact block at the bottom, as in the template, and nothing else.

## Synthèse

One row per finding, in the order of their numbers: the number, the card's title, its action numbers, and its bucket as a status (`s-bad` "À corriger", `s-warn` "À surveiller"). A last row, its text in `gray`, counts the checks in order and points to their section, with `s-ok` "En ordre". With more than twelve findings, the findings to watch collapse into one row ("[n] points, détaillés dans « À surveiller »", `s-warn`), so the summary stays on one page.

## Finding card

Findings are numbered once across both sections, the ones to fix first. Cards to fix sit two per row, about four to a dark page; with more, the section runs onto a second dark page, and an odd last card takes the full width (`finding wide`). Cards to watch sit two per row in the `compact` grid, which holds up to ten on one page. With more than ten, the section runs onto a second page. Each card holds the number with its action numbers at the top right, as a status (`s-bad` on a card to fix, `s-warn` on a card to watch: "Action A1", "Actions A2, A5"), a title, and:

- **Ce que nous avons constaté:** what we saw, with the number that makes it concrete (days left, versions behind, the release that fixed it).
- **Ce que cela implique:** what it could cost the client in their own terms: a defaced site, leaked customer data, mail landing in spam, a browser warning on their home page. State each risk at its real size; the client trusts the "to fix" list because the "to watch" list stays calm.

A card to fix carries the full detail. A card to watch keeps its title and each part to one short sentence, which is what keeps ten on one page: the order table and a follow-up call carry the rest.

## Order table

One row per action, numbered `A1`, `A2`, …: actions covering a finding to fix first, then the rest. Columns: an empty box, the number, the label from [`ESTIMATES.md`](ESTIMATES.md), the findings it covers (an `s-bad` status holding the findings to fix, then an `s-warn` one holding the findings to watch: `<span class="state s-bad">1</span><span class="state s-warn">6, 7</span>`), and the hours range. With the hourly rate set, add a CHF column after the hours (hours × rate, rounded to the nearest 10). Every box stays empty: the client ticks.

An action outside the agency's stacks, or one the user gave no estimate for, reads "à discuter" in the hours column and stays out of the sums; a total that leaves one out says so ("5–9 h + A1 à discuter").

Two totals close the table, each the sum of the low ends and the sum of the high ends: the actions covering findings to fix (left out with no finding to fix), and all actions. The footnote below it explains the two dots and gives the validity from `ESTIMATES.md`. When actions go together or one must come first, a second footnote says so in one sentence ("A3 suppose A2 : les correctifs de l'extension demandent la nouvelle version de WordPress.").

Without estimates (step 1), the table ends at the findings column: no hours, CHF, totals or validity line, and no "à discuter". The boxes, numbers and labels stay.

## Writing for the client

- Plain words; a technical term gets a few words of explanation the first time.
- Dates as `dd.mm.yyyy`.
- A sensitive file found exposed is described by its kind and the kind of place it sat in. File paths and URLs stay out of the report.
- CVE ids, when cited, go in what we found, with non-breaking hyphens (`&#8209;`).

## Email

Write it into `email-<report name>.md` in the audit folder, in the report's language and in the register the client used with the agency (the French `tu` or `vous`; `vous` when unknown):

- **Subject:** "Check-up sécurité de <site>" ("Security check-up of <site>").
- **Opening**, by the case from step 1: for a past client, we built the site in <year>; software ages, so we ran a short external check-up. For a current client, the check-up is part of our follow-up; with an earlier audit, say which findings it already raised. For a prospect, who we are, and that we looked from the outside only, as any visitor could. Then: the report is attached.
- **En bref:** the three counts, then each finding to fix in one line.
- **Next step:** reply with the numbers of the actions they want; the total for the actions covering findings to fix, when the report carries estimates; the maintenance plan as the alternative.
- **Signature:** the author's name from `git config user.name`, and the agency.

## English

Every string of the template, for a report in English:

| French | English |
|---|---|
| check-up sécurité (running header, cover) · Confidentiel | security check-up · Confidential |
| Résumé, Synthèse, À corriger, À surveiller, En ordre, Actions proposées, Plan de maintenance, Périmètre et limites | Summary, Overview, To fix, To watch, In order, Proposed actions, Maintenance plan, Scope and limits |
| À corriger rapidement, À entretenir, En bon état | Fix soon, Needs upkeep, In good shape |
| Priorité haute, Priorité moyenne | High priority, Medium priority |
| Un regard sur la sécurité du site, depuis l'extérieur[ et sur le serveur en lecture seule]. Les exposants indiquent le nombre de points par catégorie. | A look at the site's security from the outside[ and on the server, read-only]. The superscripts give the number of points in each category. |
| Points à corriger, Points à surveiller, Contrôles en ordre | Points to fix, Points to watch, Checks in order |
| N°, Point, Action, Catégorie (Synthèse) | No., Point, Action, Category |
| [n] contrôles, détaillés dans « En ordre » | [n] checks, detailed under "In order" |
| [n] points, détaillés dans « À surveiller » | [n] points, detailed under "To watch" |
| Établi le [date] par [Auteur], Superhuit | Prepared on [date] by [Author], Superhuit |
| Ce que nous avons constaté, Ce que cela implique, Action | What we found, What it means, Action |
| Contrôle, Résultat | Check, Result |
| Cochez les actions souhaitées et renvoyez ce document, ou répondez à notre e-mail avec leurs numéros (par exemple A1, A3). | Tick the actions you want and send this document back, or reply to our email with their numbers (for example A1, A3). |
| N°, Action, Points, Heures | No., Action, Points, Hours |
| Actions sur les points à corriger, Toutes les actions | Actions on the points to fix, All actions |
| à discuter | to be discussed |
| point à corriger, point à surveiller. Estimations valables [n] jours à compter de la date du rapport. Chaque action comprend une sauvegarde complète avant l'intervention et un contrôle du site après. | point to fix, point to watch. Estimates valid [n] days from the report date. Every action includes a full backup before the work and a check of the site afterwards. |
| L'analyse a été menée le [date] depuis l'extérieur, comme le ferait un visiteur : rien n'a été modifié sur le site ni sur ses serveurs, et aucun essai de connexion n'a été fait. | The analysis was run on [date] from the outside, as a visitor would: nothing was changed on the site or its servers, and no login was attempted. |
| Plutôt que des interventions ponctuelles, notre plan de maintenance couvre ces points dans la durée : [plan]. Nous vous en présentons volontiers les conditions, ou réalisons les actions que vous aurez cochées. | Rather than one-off work, our maintenance plan covers these points over time: [plan]. We are glad to present its terms, or to carry out the actions you ticked. |
| Suisse | Switzerland |

Set `<html lang="en">` and the `<title>` too.

## Render and check

```bash
<skill-dir>/../security-audit/render.sh <audit-folder>/<name>.html <scratchpad>/pages
```

It writes the PDF beside the HTML and one PNG per page into `<scratchpad>/pages`. Read every PNG; fix splits with `break-inside: avoid` on the element or by trimming text, and re-render until every page passes. Check too that the text is set in Instrument Sans: Helvetica in the PNGs means the `@font-face` url was changed.
