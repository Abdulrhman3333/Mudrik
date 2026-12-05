# 2.3 ChatGPT prompts

Run these in **one new ChatGPT chat**, in order. Prompt 1 needs the file `data/change_requests/reviews/reviews_for_label_b.csv` attached. Download each CSV ChatGPT gives you and send it back unchanged.

Why: ChatGPT is labeller B for the agreement check (kappa) on 177 real Saudi app reviews, and writes the held-out prototype test messages. Claude wrote the training messages, so a different model writing the test set keeps the test honest.

---

## Prompt 1: blind labels for 177 real reviews (attach the CSV)

```
You are labelling messages for a classifier in a Saudi app studio product called Mudrik. A client looks at a clickable prototype of their app and types a change request. Each message gets exactly ONE of 6 labels.

Labels:
- cosmetic: change how something LOOKS: colour, size, font, spacing, icon style, dark mode, making something more visible.
- content: change WHAT IT SAYS OR SHOWS: text, wording, translation, language (Arabic/English), labels, names, prices, photos, the values offered in a list.
- structural: move, add, remove or reorder EXISTING KINDS of things: screens, tabs, buttons, layout, order of steps, navigation, "too many steps", "not organised".
- feature: add, remove or swap FUNCTIONALITY the studio must build and price: new service, payment, login type, reminders, notifications, integrations (smart watch, another app), booking options, permits, adding family members.
- vague: unhappy or unsure with NO concrete target: "bad app", "needs development", "add more features" without saying which.
- question: asks for INFORMATION and changes nothing: "how do I...", "is it free?", "does it work outside Saudi?".

Decision rules:
1. If it changes what the studio builds or charges, it is feature (even if it sounds small).
2. Removing functionality is also feature.
3. Mixed message: pick the most expensive: feature > structural > content > cosmetic.
4. "Can you make it green?" is a request (cosmetic). "Does it work offline?" is a question. If the person clearly wants it, it is a request.
5. vague only when there is no target at all. "The colours are ugly" has a target, so cosmetic.

The attached CSV has columns id,text. The texts are real Arabic reviews of Saudi government apps, treat each one as if a client wrote it about their prototype. Label every row independently, using only the text.

Return a downloadable CSV file named label_b.csv with exactly these columns: id,label_b
- One row per input id, same order, all 177 rows.
- label_b must be one of: cosmetic, content, structural, feature, vague, question (lower case).
- No other columns, no explanations.
```

---

## Prompt 2: 240 held-out test messages (same chat)

```
New task, same 6 labels and rules as above.

Write 240 NEW messages that a real client would type after seeing a clickable prototype of their app. 40 messages per label.

Apps (spread evenly): specialty coffee shop ordering, restaurant delivery, barber or salon booking, clinic appointments, gym membership, real estate listings, car rental, online abaya/fashion store.

Style:
- About 55% Saudi Najdi/Hijazi dialect Arabic, 25% English, 20% mixed Arabic-English (e.g. "ابي الـ checkout أسرع").
- Real chat style: short, some typos, little punctuation, words like ابي، خل، شيل، حط، ودي، وش، ليش، مدري.
- Lengths: about a third 2-5 words, a third one sentence, a third two sentences.
- Do not start more than 3 messages the same way. No numbering inside the text. No names, phone numbers or real brands.
- vague messages must have no concrete target. question messages must not ask for a change.
- About 10% of messages should be hard cases near a boundary (e.g. a polite question that is really a request), labelled by the rules.

Return a downloadable CSV file named test_prototype.csv with columns: text,label,language
- language is ar, en or mixed.
- Exactly 240 rows, 40 per label.
```

---

## Prompt 3: 360 extra training messages (same chat)

```
Last task. Write 360 MORE messages with the same labels, rules, apps and style as Prompt 2, 60 per label.

They must be clearly different from the 240 test messages you wrote: different wording, different details, no paraphrases of them. Add two more apps: pharmacy delivery and event ticket booking.

Return a downloadable CSV file named train_chatgpt.csv with columns: text,label,language. Exactly 360 rows, 60 per label.
```
