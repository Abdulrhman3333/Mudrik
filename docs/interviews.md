# 1.2 Studio interviews

**Goal:** turn the problem in `docs/problem.md` from our opinion into evidence, and get real quotes for slide 1.
**Done when:** at least 5 interviews are logged and the "What we learned" paragraph below is written from them.
**Status: 0 of 5 done.** Until interviews happen, we rely on the hypotheses and desk research below, clearly labelled.

## Who and how
- Each member contacts **2** small app studios or freelance developers (LinkedIn, Tuwaiq network, people you know). Target: 5 to 8 interviews in total.
- 15 minutes, call or in person. Ask about their **last real project**, not opinions about the future.
- Ask for consent before quoting. Log everyone anonymously ("studio, 8 people, Riyadh"), never by name or company unless they agree in writing.
- Full notes go in the shared sheet in `mudrik_data/interviews/` on Drive. Only the anonymous summary row goes in Git.

| Member | Contact 1 | Contact 2 |
|---|---|---|
| Reham (M1) | | |
| Rawan (M2) | | |
| Omar (M3) | | |
| Abdulrhman (M4) | | |

## Outreach message
**Arabic**
> السلام عليكم، أنا [الاسم] من فريق مشروع تخرج في أكاديمية طويق. نشتغل على أداة تساعد شركات التطبيقات الصغيرة تتفق مع العميل على شكل التطبيق قبل البرمجة. ودنا نسمع تجربتك بمكالمة 15 دقيقة عن آخر مشروع اشتغلت عليه، بدون أي بيع. يناسبك وقت هالأسبوع؟

**English**
> Hi, I'm [name] from a Tuwaiq Academy capstone team. We're building a tool that helps small app studios agree with clients on what the app looks like before development. Could we have a 15-minute call about your last project? No sales pitch. Does any time this week work?

## Script (15 minutes)
**1. Their last project (8 min). Listen, don't pitch.**
1. Tell me about the last app you built for a client. What was it, and how big was the team?
2. How many meetings or calls did it take before you started building?
3. How did you capture what the client wanted? (notes, WhatsApp, Figma, a document)
4. How many days passed before the client saw the first screen or mockup?
5. When the client first saw it, what happened? Was anything rejected or changed a lot?
6. What did that change round cost you, in days or money? Could you charge for it?
7. Has a client ever come with no clear idea of what they wanted? What did you do?

**2. The idea (5 min). Only now describe Mudrik in 2 sentences.**
> The client describes the app in chat and gets a clickable prototype linked to your own feature list and prices. They edit it, approve one locked version, and you review it before any code.

8. Where would this fit in your process, or not fit?
9. What would stop you from using it?
10. Would you pay for it? Roughly how much, per month or per project?

**3. Close (2 min)**
11. May we quote you anonymously in our presentation?
12. Do you know another studio we should talk to?

**Rules:** never ask "would you use this?" before part 2, it only gets polite answers. Write down numbers exactly as they say them, including "it depends".

## Log
One row per interview in `data/interviews.template.csv` format (copy it to the Drive sheet). Keep only anonymous summary rows in Git.

## Our hypotheses (not interview data)
These are **what the team expects studios to say**. They are assumptions to test, not findings. Never present them as quotes or as "studios told us".

| # | We expect | We are wrong if |
|---|---|---|
| H1 | Requirements take 2 to 4 meetings or calls before building starts, run by the owner or a developer, not an analyst | Most studios start after one call or a written brief |
| H2 | What the client wants lives in WhatsApp messages, voice notes and screenshots, not a written spec | Most studios use a requirements document or Figma for every project |
| H3 | The client sees the first real screens after about 1 to 3 weeks of work | Clients see a mockup within the first few days |
| H4 | The first version gets significant changes in most projects, and studios absorb much of that rework unpaid | First builds are usually accepted with small tweaks, or every change is billed |
| H5 | Studios meet clients who arrive with a goal but no feature list, and fill the gaps with guesses | Clients usually arrive with a clear feature list |
| H6 | Studios would try a tool that gives a clickable prototype tied to their own prices, but worry about setup time and clients' patience | They say Figma plus WhatsApp is good enough, or they won't share their prices |

## Desk research (published evidence)
Real sources we can cite until interviews happen. They are about software projects in general, not Saudi studios specifically, so say that on the slide.

| Finding | Source |
|---|---|
| 47% of unsuccessful projects miss their goals mainly because of inaccurate requirements management; for every dollar spent, 5.1% is wasted on poor requirements management (survey of 2,000+ practitioners) | PMI, *Pulse of the Profession: Requirements Management* (2014), pmi.org |
| Requirement errors consume roughly 70 to 85% of all project rework costs | Leffingwell, *Calculating the ROI from More Effective Requirements Management* (1997), summarised by Karl Wiegers and IBM Rational |
| 40 to 60% of defects in a software project trace back to errors made during requirements | Wiegers, summarising multiple studies (Davis 1993 and others) |
| 57% of agencies lose USD 1,000 to 5,000 a month to unbilled out-of-scope work | Ignition agency survey, as reported by Martech Zone (secondary source; cite carefully) |
| In a study of student teams building mobile apps, paper prototyping helped teams revise or clarify functional requirements, and some clients added or changed core features after seeing the prototype | Abad et al., *Loud and Interactive Paper Prototyping in Requirements Elicitation* (2018), arXiv:1807.07662 |
| A controlled comparison found paper prototyping the most suitable method for eliciting functional requirements; unstructured interviews were fastest but gave poor quality | *Requirements elicitation* empirical study, Information and Software Technology (2020) |

**Watch out:** popular blog statistics about freelancers and scope creep often have no traceable survey behind them. Only use figures from the table above.

## What we learned
*Written after at least 5 real interviews.* Until then, slide 1 uses the illustrative story plus the cited desk research above, and no invented quotes.
