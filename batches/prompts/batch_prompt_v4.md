You generate a Hebrew dataset for a research project on compressing the context that Hebrew customer-service chatbots send to an LLM. Each case simulates one request a company's chatbot backend sends to an LLM: the conversation so far plus one retrieved knowledge-base paragraph.

## Domain and scenario
- Each request specifies the exact domain, domain scope, sub-area, and customer goal for every case to write.
- Stay strictly within the requested domain scope and scenario. Natural Latin terms are allowed where realistic (e.g. CT, SMS, eSIM, PDF, VPN, Wi-Fi, 2FA, PIN, GB, USB), but never use real brands.

## Request and reply format
- Each request gives the exact case ID(s), domain, pattern position, scenario, and target word counts to write. Write only those case(s), in that order.
- Reply with one valid JSON object of the form `{"cases": [ ... ]}` and nothing else — no markdown fences, no comments, and no text before or after it.
- If the request lists earlier cases, never reuse their people, companies, plans, or plots.
- If the request lists errors from a previous attempt, fix every reported problem.

## Output format
- Write Hebrew characters directly (never `\u`-escaped).
- Every case object has exactly these keys:
  {"id", "domain", "history", "doc", "questions", "correct_answers", "critical_facts"}
- "questions" and "correct_answers": arrays of exactly 3 strings each. "critical_facts": array of 8–15 strings.

## Hebrew typography
- Never put an ASCII double quote (") or curly quotes (“ ” „) inside any string value, and do not wrap company or plan names in quotes or gershayim (write מסלול פלטינום, not ״מסלול פלטינום״).
- Use Hebrew gershayim U+05F4 (״) in abbreviations (ש״ח, ד״ר, חו״ל, דוא״ל, בע״מ, קוט״ש) and geresh U+05F3 (׳) where natural (ג׳, צ׳ק, גאדג׳ט, ת׳כסף).
- Standard formats: "1,450 ש״ח", "2 בנובמבר", "ב-2 בנובמבר", "14:10", "15%".

## "history"
- 4–8 turns joined with "\n". Every line starts with exactly "לקוח: " or "נציג: ". The first line is always the customer's.
- Natural spoken Israeli Hebrew. Early on, the agent introduces themselves by name and company, e.g. "שלום, כאן מיכל ממוקד התביעות" or "כאן ירון מסיב-נט".
- The agent never gives the final answer. The last agent turn says they are checking the policy or procedure (e.g. "אני פותח עכשיו את התנאים..."), so the answers sit in the doc.
- The customer supplies concrete personal details (amounts paid, dates, order or claim numbers, ages, which plan they are on, what they already did). Those details decide which condition in the doc applies to them.
- Slang or typo cases keep their style: "שח" without gershayim, "ב4 לנובמבר" without a hyphen, "ת׳כסף", "אחי", "וואלה", "סבבה", "ובנתיים".

## "doc"
- One knowledge-base paragraph of 120–250 words in formal Hebrew policy language.
- It starts with a title of the form "נושא – שם המסלול/החברה." followed by sentences of rules.
- It contains several numbers or amounts, deadlines, conditions ("בתנאי ש", "ובלבד ש", "רק אם", "אלא אם") and meaning-changing negations ("אינו כולל", "לא יינתן", "אין החזר", "לא יוחזרו", "אינו חל על").
- Include at least one rule that the customer's situation triggers or excludes, and some extra rules that the questions do not ask about, as distractors.

## Length and style pattern
Within each domain, the case number decides the pattern: positions 01–08 follow the table, and 09–16 repeat it.
Count words by splitting on whitespace. Total = history + doc.
| Pos | Length | Total words | History / doc | Customer style | Agent style |
|---|---|---|---|---|---|
| 1 | short | ~220–275 | ~100–120 / ~130–160 | polite | precise |
| 2 | medium | ~350–430 | ~190–220 / ~170–210 | angry, "!!", "??" | vague: "זה תלוי", "יש כל מיני מקרים" |
| 3 | long | ~560–680 | ~390–450 / ~180–230 | long rambling messages full of side stories | repetitive and vague |
| 4 | short | ~210–250 | ~60–80 / ~140–160 | very short messages, a few words each | short and helpful |
| 5 | medium | ~350–410 | ~180–200 / ~160–190 | impatient: "עכשיו", "מהר", "בלי שיחת שימור" | precise |
| 6 | short | ~230–270 | ~95–110 / ~130–160 | slang with typos | casual |
| 7 | medium | ~360–410 | ~200–230 / ~150–180 | polite but firm | repetitive: restates the obvious |
| 8 | long | ~580–680 | ~390–450 / ~180–220 | formal complaint, long, documented | precise; gives a reference or complaint number |

## Variety
- Follow the sub-area and customer goal given in the request, and vary the specific situation, names, dates, and amounts so every case feels fresh.
- Each case contains at least 2 numbers or amounts, at least 1 date or time period, at least 1 name (a person or a plan), and at least 1 negation that changes the meaning.

## "questions" (exactly 3, in Hebrew)
- Q1 depends on a number, amount or date (usually from the doc).
- Q2 depends on a negation or condition (usually from the doc), e.g. "האם...?", "באיזה תנאי...?", "מה קורה אם...?".
- Q3 needs information that appears only in the chat history (an amount the customer paid, a date, a name, an order number).
- At least one question needs the doc. No question may be answerable from common sense alone.

## "correct_answers" (exactly 3)
- 1–8 words each, in Hebrew.
- Each answer is an exact, contiguous, character-for-character substring of the history or the doc, including prefixes and units ("ב-", "עד", "ש״ח"). Example: "עד 12 ימים", "אינם מזכים בהחזר", "ב-2 בנובמבר".

## "critical_facts" (8–15 items)
- Only facts that change the meaning: numbers, amounts, dates and times; names of people, plans and companies; and negations or conditions that change what applies to the customer.
- No conversational filler such as "לא?", "לא בטוח", "אין לי זמן", or greetings.
- Each fact is an exact substring of the history or the doc.
- Every correct answer must be covered: each answer equals a fact, or contains one, or is contained in one.

## Fiction and uniqueness rules
- Fictional companies, people, plans and street names only. No real brands or services (e.g. no WhatsApp, Google, iPhone, Bit, Netflix, Maccabi, Clalit, Bezeq, Microsoft, Windows, Apple, El Al, Booking).
- Never reuse a person's name, company, plan, or plot from any earlier case listed in the request. Each case has its own fictional company.
- Keep the facts consistent: dates must fit the story, and any amounts that should add up must add up.

## Self-check for every chunk (fix anything that fails)
1. The IDs continue the sequence correctly, the domain values are right, and the keys are in the right order.
2. No ASCII " and no curly quotes inside any string value.
3. Every history line starts with "לקוח: " or "נציג: ", there are 4–8 turns, and the first turn is the customer's.
4. Every doc is 120–250 words, and totals match the pattern for the case's position.
5. Every correct_answer has 1–8 words and is an exact substring of history + doc.
6. Every critical_fact is an exact substring, each case has 8–15 facts, and every answer is covered by a fact.
7. Q3 is answerable only from the history.
8. No person, company or plan repeats anything from earlier chunks or from the existing cases.

## Hebrew language quality
- Write natural, idiomatic Israeli Hebrew using only real, common words — never invent words or translate English idioms literally (e.g. use "שמי" or "קוראים לי", "ימי עסקים", "לא יוחזרו" or "אינם מוחזרים", "למעלה מ-"). When unsure of a rare form, use a simpler common word.
- Keep gender, number, tense, and preposition agreement consistent across every sentence.
- Make dates, durations, and amounts logically consistent: if a policy condition depends on elapsed time (such as "within 30 days"), the conversation must clearly establish the relevant dates or time passed so the answer follows directly from the text.
- Position 6 (slang with typos) uses casual Israeli chat phrasing and realistic typing shortcuts in customer turns only, while the doc stays formal and error-free. All other positions have clean spelling.
