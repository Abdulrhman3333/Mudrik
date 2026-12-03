# Mudrik App Maker: Build Specification

Dec 3, 2026 · Omar Alshuail · Live, editable version: https://claude.ai/artifact/WdZTNvQYLLyA2Ukq3PEs9a

## 1. Summary

Mudrik App Maker turns a client's app idea into a clickable prototype plus a reviewable proposal, inside the software company's own workspace, before any contract is signed.

- A software company sets up its workspace once: what it builds, its rates, its past projects.
- It shares a link with a client. The client describes the app in chat (Arabic or English), optionally with screenshots of apps they like.
- Mudrik asks only for what is missing (budget, deadline, login, payments), then shows a clickable prototype with simulated logic.
- The client edits by chat. Small edits apply instantly. Big edits show their cost impact, or trigger a short diagnosis when the client is unhappy but vague.
- The client approves and sends. The design locks until the company responds.
- The company reviews a structured proposal (features, screens, feasibility per feature, effort estimate) and approves, requests changes, or declines with reasons. The disagreement happens now, not after development starts.

**Core design decision: spec first, render second.** The AI never writes the app's UI directly. It edits a structured **App Spec** (features, screens, components, theme), and a deterministic renderer draws the prototype from a fixed component library. Estimates, change detection, the company's feasibility check and every trained model read from that spec. This is what keeps Mudrik an ML system instead of another prompt-to-app generator like Lovable or v0, which the vision doc explicitly rules out.

## 2. Problem and target customers

Small app companies spend days in meetings and often a full build cycle before the client sees anything, and the first thing the client sees is often wrong. Mudrik moves that moment to before development starts.

### The problem today

How a small app company handles a new client now:

1. The company assigns someone, often the owner or a developer rather than a dedicated analyst, to meet the client.
2. Requirements are gathered in meetings that can stretch over several sessions and days. The only record is notes, screenshots and chat messages.
3. The team turns those notes into a quote and starts building.
4. The client sees the app for the first time after a week or more of work, and often it is not what they pictured.
5. Changes now cost real development time. For a small company that means unpaid rework, a stalled project, or a lost client.

What this costs the company:

- Staff hours in meetings that never produce a shared, visual artifact
- A build cycle spent on a version the client rejects
- Rework that is hard to charge for, because nothing written proves what was agreed
- An unsatisfied client, even when the company built exactly what it understood

**A second problem: many clients don't know what they want.** They arrive with a business goal ("customers should order without calling us") but no feature list and no picture of the app. Meetings go in circles, the company fills the gaps with guesses, and those guesses become the next disagreement. Mudrik has to serve this client too, not only the one with a clear brief (see Discovery mode in section 6).

The root cause is not poor development. The client's picture and the company's understanding are never compared before building starts.

**To validate before the final presentation:** these points come from the team's view of the market, not from data. Interview 5 to 8 small app companies and ask how many meetings a project takes, how many days pass before the client sees a first visual, how often the first build is rejected, and what a change round costs them.

### Who it's for

Mudrik is B2B. The company pays; its clients use Mudrik free through the company's link.

|  | Target | Not the target |
| --- | --- | --- |
| Company size | Small and mid-size app studios and agencies (proposed: about 3 to 50 people), plus freelance developers | Large tech companies with in-house product, design and analyst teams |
| Situation | Can't afford to build a working MVP only to learn the client doesn't like it | Can absorb rework, or already has designers prototyping every project |
| Buyer | Owner or project lead | Procurement departments |
| Market | Saudi Arabia and the Gulf, Arabic-speaking clients | Not a focus for the capstone |

**The real competitor is not a big company.** For a small studio, the alternative is a free Figma mockup plus WhatsApp. Mudrik has to beat that on speed and on what a mockup can't do: link every screen to the company's real capabilities, an effort estimate, a change history, and a locked, agreed version.

### App making first, then other sectors

App making is the first sector, not the only one. It goes first for three reasons:

- The output is easy to show and judge: a clickable prototype.
- Public datasets exist for most models (RICO, CLAY, PROMISE\_exp, TAWOS).
- The team knows how apps are built, so it can judge the system's output on both sides.

The core is built to be sector-free: the session state machine, versions, change router, submission and review, company knowledge base, optimizer and impact card. Each new sector plugs in four parts: its own spec schema, renderer, estimator and rules. Real estate is next (section 19), then sectors from the vision doc such as interior design, events and photography.

**Engineering rule from day one:** no app-specific logic in the core. If code in the orchestrator mentions a screen or a button, it belongs in the app module.

## 3. Design decisions

The proposed flow stays. Nine changes make it testable, keep the company in the loop from the first message, and stop it from becoming a prompt-to-app generator.

| # | Original idea | Problem | Decision |
| --- | --- | --- | --- |
| 1 | Generate an MVP prototype from the request | Free-form LLM UI code is a prompt-to-app generator. It can't be estimated, diffed, or checked against the company. | The LLM writes an App Spec (JSON). A fixed component library renders it. |
| 2 | Use company knowledge at review time | A client can spend an hour designing features the company doesn't offer, then get rejected. That is the late fight we want to remove. | The company catalog constrains the session from the first message. Unsupported features are flagged live. |
| 3 | The system "understands" if a change is big | Not testable as stated | Two signals: a trained change classifier on the message, plus a deterministic spec diff after the edit. |
| 4 | A big change means "ask what they didn't like" | Annoying when the client was clear ("add delivery tracking") | Clear big change: show an impact card to confirm. Vague dissatisfaction: short diagnosis plus 3 visual directions. |
| 5 | RAG about the company | Prices, supported features and rates are facts. Retrieved text chunks invite misreading and invention. | Structured catalog tables for facts. RAG only for unstructured text (past project write-ups, policies). |
| 6 | Company approves or declines | A binary decision forces a restart over one feature | Three outcomes: Approved, Changes requested (comments pinned to features or screens), Declined. |
| 7 | Design locked after send | A hard lock with no exit frustrates clients | Submission freezes a version. The client can withdraw until review starts. |
| 8 | Client approves the design | A prototype alone hides scope, especially what is NOT included | Client approves a proposal package: features, screens, out-of-scope list, assumptions, budget fit. |
| 9 | Show the client the estimate | If the AI says 28k SAR and the company quotes 45k, the client fights the AI's number | Default: show budget fit (Within, Tight, Over) plus a labeled range. A company setting controls visibility. |

## 4. Scope

The capstone builds one company workspace and three app categories deeply. Everything else waits until the core loop works.

| Area | Capstone MVP | Later |
| --- | --- | --- |
| Companies | 1 demo company workspace, catalog via form and CSV | Many companies, self-serve signup, billing |
| Client input | Text (Arabic, English), reference screenshots | Voice, video, PDF briefs, hand sketches |
| App categories | 3 deep: ordering, booking, listings. Generic fallback for others | Any category |
| Prototype | Web renderer, about 30 components, about 15 screen templates, mock logic, RTL | Code export, Figma export, preview on a real device |
| Changes | Small, clear-big and vague routing; undo; version history | Several people editing one session |
| Estimates | Feature-level effort range, calibrated to the company's rates | Learned from many companies' actual hours |
| Company review | Feasibility report, estimate, three decisions, pinned comments | Formal change orders after approval, contract generation |
| Output | Proposal export (PDF, Markdown, spec JSON) | Jira or Linear tickets, Figma file |
| Verification | None | Compare the delivered app against the approved spec |

**Out of scope: what Mudrik does not build.** The company that buys Mudrik builds the real app. Mudrik never designs or builds:

- The client app's database, backend or APIs
- Security (authentication systems, encryption, penetration testing)
- Real payment processing and payment provider integration
- Hosting, DevOps and app store publishing

These still appear in the spec as requirements (for example "Payments: Apple Pay and mada"), because they drive cost and feasibility, and the prototype simulates them. Building them is the company's job.

This applies to the client's app, not to Mudrik itself. Mudrik stores companies' prices and clients' ideas, so its own platform still needs the basics: login for every user, each company's data isolated from the others, and HTTPS. That is standard setup, not a research topic.

## 5. Users and roles

Four roles, two of them inside the company.

| Role | Does | Sees |
| --- | --- | --- |
| Client | Describes the app, answers questions, edits the prototype, submits | Own sessions, prototype, proposal, budget fit (per company setting) |
| Company reviewer (PM or BA) | Reviews submissions, comments, decides, adjusts estimates | All submissions, full estimate, feasibility, risks, chat summary |
| Company admin | Sets up catalog, rates, past projects, settings | Everything in the workspace |
| Mudrik admin (the team) | Maintains the component library, templates and models | Platform metrics; no client data by default |

## 6. End-to-end flow

Company setup happens once. Every client session then runs through the same stages, and the design locks at send until the company decides.

```mermaid
stateDiagram-v2
    [*] --> Intake
    Intake --> FirstPrototype
    FirstPrototype --> EditLoop
    EditLoop --> EditLoop: small edit, impact confirm, or diagnosis
    EditLoop --> ApproveAndSend
    ApproveAndSend --> CompanyReview: send (design locked)
    CompanyReview --> EditLoop: withdraw (before review starts)
    CompanyReview --> Approved
    CompanyReview --> ChangesRequested
    CompanyReview --> Declined
    ChangesRequested --> EditLoop
    Approved --> [*]
    Declined --> [*]
```

The orchestrator owns every arrow; the LLM never moves a session between states. The withdraw path is the client's only way back before the company decides.

### Stage 0. Company setup (once, before any client)

The company admin fills five things. Together they become the Company Knowledge Base: structured tables plus a RAG index over the free text.

- **Feature catalog:** every feature they build ("OTP login", "Apple Pay checkout", "Live order tracking"), with platforms, effort range in hours, dependencies, and status (offered, on request, not offered).
- **Rates and limits:** hourly rate per role, minimum project size, typical timeline.
- **Tech:** platforms (iOS, Android, Flutter, web admin) and integrations (mada, Apple Pay, STC Pay, Google Maps, Nafath).
- **Past projects:** description, feature list, screenshots, actual hours if known.
- **Settings:** estimate visibility for clients, max clarification rounds, review time target.

### Stage 1. Intake and clarification

1. The client opens the company's link and describes the app freely. Screenshots are optional.
2. The extractor builds a draft App Spec. The requirement classifier tags each requirement, and the feature matcher maps the client's phrases to catalog features.
3. The slot checker lists what is missing. Required slots: purpose, target users, platforms, core features, login method, payments, budget range, deadline, languages.
4. Conditional slots come from the dependency graph. Payments: which methods. Delivery: own drivers or a third party. Booking: staff and schedules.
5. Mudrik asks at most 3 questions per round, highest cost impact first, as answer chips plus free text. Maximum 2 rounds.
6. Anything still unknown becomes an explicit assumption on the proposal ("Assumed: iOS and Android, Arabic and English").
7. Features the catalog doesn't offer are flagged immediately. The client keeps them as "needs company review" or drops them.

### Discovery mode: when the client doesn't know what they want

People are bad at describing an app from nothing but good at reacting to one. When the brief is vague, Mudrik stops asking about features and shows options to react to.

**Trigger:** the extractor finds fewer than 3 concrete features, or the client says they are unsure ("I don't know, what do you suggest?").

1. **Ask about the business, not the app.** What do you sell, who are your customers, how do they reach you today, what takes your staff the most time? The answers map to an app category and goals.
2. **Suggest a starter set.** The starter feature recommender (component 15) proposes the features similar apps usually have, ranked, each with one plain reason ("most ordering apps include order tracking").
3. **Show, don't ask.** Three visual directions from the style clusters (component 6) and 2 to 3 example screens from the company's past projects. The client picks what feels right.
4. **Prototype early.** A first prototype appears after one round, built from the starter set. Reacting to it replaces the questions the client couldn't answer.

**Guardrail:** every suggested feature is tagged `"source": "suggested"` in the spec and shows a "suggested" label in the prototype. It counts in the proposal only after the client ticks it. Mudrik suggests; the client decides. Otherwise the company builds features nobody actually chose, which is the same dispute in a new form.

### Stage 2. First prototype

- The spec builder picks screen templates for each feature (the catalog maps features to templates), applies the theme taken from the reference screenshots, and fills in mock data.
- The client sees the prototype in a phone frame, next to a panel with the feature list, screen map, budget fit and assumptions.
- Target: first prototype in under 30 seconds.

### Stage 3. Iteration loop

Every message in edit mode passes through the change router.

| Type | Example | What happens | Asks the client? |
| --- | --- | --- | --- |
| Cosmetic | "Make the button smaller", "green instead of blue" | JSON patch on the target component, instant re-render, Undo shown | No |
| Content | "Rename Menu to Drinks", "add a third banner" | Patch and re-render | No |
| Structural | "Move search to the top", "add a favorites screen" | Patch. Impact card only if screens or the estimate change | Only if there is impact |
| Feature | "Add live delivery tracking" | Dependency graph adds what it needs, estimator reruns, impact card shows new features, new screens, effort change, budget fit | Confirm, cancel, or see a cheaper alternative |
| Vague dissatisfaction | "I don't like it", "not what I imagined" | Diagnosis chips (look and feel, layout, features, flow), then 3 alternative directions for that area | One question plus a pick |
| Question | "How much will this cost?" | Answer from the spec and estimate; nothing changes | No |
| Low confidence | Classifier unsure | One disambiguation question | One |

Two rules make this reliable:

- **Select to edit.** The client can tap any component in the prototype. The next message applies to that component's ID. This removes the hardest part of small edits: guessing which button they mean.
- **Diff guard.** After every patch, the spec diff is checked. If a "cosmetic" patch changed features, screens or the estimate, it is escalated to the feature path.

Every applied change creates a new version (v1, v2, ...) with a one-line summary. The client can restore any version.

### Stage 4. Approve and send

1. A "Review proposal" page shows: features (included, not included, needs company review), screens, out-of-scope list, assumptions, budget fit, the preliminary estimate if the company allows it, and open questions.
2. The client ticks "I reviewed the features and screens".
3. Warning modal: "After sending, you can't edit this design until \[Company\] responds. You can withdraw before review starts." Buttons: Send to \[Company\], Keep editing.
4. On send, the current version is frozen as an immutable submission, status becomes Submitted, and the company is notified by email.

### Stage 5. Company review

The reviewer sees:

- The prototype (read-only) and screen list
- Feasibility report: each feature marked Supported, Supported with provider setup, Not offered, or Unknown, with its source (catalog row or past project)
- Estimate: effort range per feature and in total, confidence, and the 3 most similar past projects with actual hours if known
- Risk flags: budget gap, timeline conflict, unsupported features, unusual request
- Chat summary and change history

Reviewer actions:

- **Approve**, optionally with the final quote and timeline.
- **Request changes**: comments pinned to features or screens, optionally with a suggested edit the client accepts in one click.
- **Decline**: reason category plus free text.

Every override of an estimate or a feasibility label is logged as training feedback.

### Stage 6. Outcome

- **Approved:** the version becomes the agreed baseline. Mudrik exports the handoff package: proposal PDF, spec JSON, user stories with acceptance criteria, screen list.
- **Changes requested:** the client gets a new draft with the comments pinned, edits or accepts suggestions, and resubmits.
- **Declined:** the client sees the reason. The session closes or reopens as a draft, per company setting.

## 7. The App Spec

One JSON object per version holds the whole proposed app. The renderer draws it, the models read it, the company reviews it, and two versions can be diffed to measure any change.

| Block | Holds | Read or written by |
| --- | --- | --- |
| meta | Name, category, purpose, users, platforms, languages, direction | Extractor, renderer |
| constraints | Budget range, deadline | Slot checker, optimizer, budget fit |
| theme | Design tokens: mode, colors, radius, font, navigation style | Renderer; written by reference screenshot analysis |
| features | Catalog-linked features with priority, status, variant, dependencies, source | Estimator, feasibility checker, optimizer, company review |
| screens | Template per screen, components with props and actions | Renderer, select-to-edit |
| navigation | Start screen, tabs, flows | Renderer |
| assumptions, open\_questions | Everything not confirmed by the client | Proposal page, company review |

Example (coffee ordering app, trimmed):

```json
{
  "spec_version": 7,
  "meta": {
    "app_name": "Bunn",
    "category": "food_ordering",
    "purpose": "Order ahead and pick up coffee from 3 branches",
    "platforms": ["ios", "android"],
    "languages": ["ar", "en"],
    "direction": "rtl"
  },
  "constraints": { "budget_sar": [25000, 30000], "deadline_weeks": 10 },
  "theme": { "mode": "dark", "primary": "#C9A24D", "radius": 16, "nav": "bottom_tabs" },
  "features": [
    { "id": "f_login", "catalog_id": "otp_login", "priority": "must",
      "status": "included", "source": "dependency" },
    { "id": "f_loyalty", "catalog_id": "loyalty_points_basic", "priority": "should",
      "status": "included", "source": "client", "requires": ["f_login", "f_orders"] },
    { "id": "f_tracking", "catalog_id": "order_tracking", "variant": "status_updates",
      "priority": "should", "status": "included", "source": "client" }
  ],
  "screens": [
    { "id": "s_home", "template": "catalog_home", "feature_ids": ["f_menu"],
      "components": [
        { "id": "c_search", "type": "SearchBar", "props": { "placeholder": "ابحث عن قهوتك" } },
        { "id": "c_grid", "type": "ProductGrid", "props": { "columns": 2, "data": "mock.products" },
          "action": { "on_item_tap": { "navigate": "s_product" } } },
        { "id": "c_order", "type": "PrimaryButton", "props": { "label": "اطلب الآن", "size": "lg" },
          "action": { "navigate": "s_cart" } }
      ] }
  ],
  "navigation": { "start": "s_login", "tabs": ["s_home", "s_orders", "s_loyalty", "s_profile"] },
  "mock_data": { "products": "packs/coffee_menu_v1" },
  "assumptions": ["Pickup only, no delivery drivers"],
  "open_questions": []
}
```

Rules for the spec:

- Every write is validated against a JSON Schema. An invalid write gets one automatic repair attempt; if that fails, the previous version stays and the client sees a short "couldn't apply that" message.
- Every feature points to a catalog row (`catalog_id`) or is marked `needs_review`. No feature exists without a link to what the company offers.
- A cosmetic edit is a JSON Patch (RFC 6902) on one component ID, for example `{"op": "replace", "path": "/screens/0/components/2/props/size", "value": "md"}`.
- Versions are append-only. Restoring v4 creates v8 as a copy of v4; nothing is overwritten.

## 8. System architecture

A single orchestrator sits between the two web apps and every service. Services never call each other.

```mermaid
flowchart TD
    C["Client web app<br/>Chat, prototype renderer, proposal review"] --> O
    K["Company web app<br/>Onboarding, catalog editor, review dashboard"] --> O
    O["API + session orchestrator (FastAPI)<br/>State machine: owns every transition"]
    O --> L["LLM service<br/>Draft spec, JSON patches, question wording, impact explanations"]
    O --> M["Trained models<br/>Requirement classifier, change classifier, UI detector, screen matcher, effort estimator"]
    O --> R["Rules and optimization<br/>Slot checker, dependency graph, feasibility checker, ILP optimizer, diff guard"]
    L --> D["Data layer<br/>PostgreSQL, pgvector, object storage"]
    M --> D
    R --> D
```

The orchestrator calls each service and stores what it returns on the spec version, so every piece can be tested and swapped on its own. The state machine it runs is the lifecycle drawn in section 6.

## 9. AI and ML components

Nine components are trained by the team. The LLM handles conversation, extraction and patching. Rules handle anything with a known answer.

| # | Component | Job | Approach | Data | Metric | Type |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Requirement extractor | Chat to draft spec fields | LLM structured output, JSON Schema validated | Our 40 gold scenarios (eval only) | Field-level F1 | LLM |
| 2 | Requirement classifier | Tag each requirement: functional, NFR category, visual, constraint | Baseline TF-IDF + Logistic Regression, then a fine-tuned multilingual encoder | PROMISE\_exp + our Arabic set | Macro F1 | Trained |
| 3 | Feature matcher | Client phrase to catalog feature | Sentence embeddings + cosine similarity with a threshold | Catalog + about 500 labeled pairs | Recall@3 | Trained (light) |
| 4 | UI component detector | Reference screenshot to components and layout | YOLO, fine-tuned | CLAY or VINS + about 150 modern screenshots we label | mAP@0.5, per-class recall | Trained (main CV model) |
| 5 | Palette and style extraction | Screenshot to colors, dark or light, density | K-Means on pixels + rules on detector output | Client uploads | Manual check on 50 screens | Unsupervised |
| 6 | Style clustering and screen retrieval | Group screens, offer 3 visual directions, find similar screens | Image embeddings (CLIP or ViT), PCA, K-Means or HDBSCAN | RICO, Enrico | Silhouette + topic purity on Enrico | Trained (unsupervised) |
| 7 | Text-to-screen matcher | "Login with OTP" to matching screens | Contrastive fine-tune of a CLIP-style dual encoder | Screen2Words | Recall@5 | Trained |
| 8 | Change-request classifier | Message to cosmetic, content, structural, feature, vague, question | Baseline TF-IDF + Logistic Regression, then a fine-tuned multilingual encoder | Our labeled set (about 1,500) | Macro F1, recall on "feature" | Trained |
| 9 | Dependency graph | Feature to the features it requires | Directed graph from the catalog (NetworkX) | Catalog | Accuracy against gold dependencies | Rules |
| 10 | Effort estimator | Feature to story points | Linear Regression baseline, Random Forest, XGBoost, stacking | Deep-SE, TAWOS | MAE, MdAE against a median baseline | Trained (ensemble) |
| 11 | Calibration | Story points to hours to SAR | Company ratio from past projects; fallback to catalog ranges | Company data | MAE on a company holdout | Deterministic |
| 12 | Scope optimizer | Over budget to 3 alternatives | Integer linear programming (OR-Tools or PuLP) | Spec + estimates | Constraint violations, value kept | Deterministic |
| 13 | Feasibility checker | Each feature to Supported, needs setup, Not offered, Unknown | Catalog lookup + rules; RAG for explanations | Company KB | Agreement with reviewer decisions | Rules + RAG |
| 14 | Request anomaly flag (optional) | Unusual request for this company | Isolation Forest on feature vectors | Company past projects | Precision on flagged cases | Trained |
| 15 | Starter feature recommender | Vague brief to a ranked starter feature set | Feature co-occurrence (association rules) plus kNN over similar past projects | Company past projects + about 50 reference app feature lists (ours) | Precision@5 against the features clients accept | Trained |

Curriculum coverage, by component number:

| Unit | Components |
| --- | --- |
| Supervised ML | 2, 8, 10 |
| Unsupervised learning | 5, 6, 14 |
| Ensemble techniques | 10 |
| Deep learning (fine-tuning) | 2, 4, 7, 8 |
| Computer vision | 4, 5, 6, 7 |
| NLP and LLMs | 1, 2, 3, 8, 13 |
| Graphs and optimization | 9, 12 |
| Agentic orchestration | Session orchestrator (section 8) |
| Recommendation systems | 3, 6, 15 |

### 9.1 Change-request classifier (our own dataset)

This model decides whether an edit is applied silently or shown with its cost, so it carries the product's main promise.

- **Labels:** cosmetic, content, structural, feature, vague\_dissatisfaction, question. Write a one-page label guide with 5 examples per class before labeling anything.
- **Size:** about 1,500 messages in Arabic (Saudi dialect), English, and mixed.
- **Collection:** team and classmates write about 600 by hand while using real prototypes. An LLM paraphrases these up to about 1,500, and a human checks every synthetic row.
- **Test set:** 300 human-written messages only, never paraphrased, never seen in training.
- **Agreement:** two people label the same 200 items. Report Cohen's kappa and fix the guide if it is under 0.7.
- **Decision rule:** if the top class has confidence under 0.6, ask one disambiguation question. The diff guard catches what the model misses.
- **Costly error:** a feature change predicted as cosmetic skips the impact card. Report its rate separately, before and after the diff guard.

### 9.2 UI component detector

- **Model:** a small YOLO variant, fine-tuned.
- **Classes:** collapse the dataset labels to the ones we render (about 12): Button, TextInput, Image, Icon, Text, AppBar, BottomNav, TabBar, ListItem, Card, Toggle, SearchBar.
- **Training data:** CLAY (human-labeled RICO layouts) or VINS. Compare both if time allows.
- **Domain gap:** RICO screens are 2017-era Android. Label about 150 modern iOS and Android screenshots in CVAT or Roboflow as the real test set, and fine-tune on part of them.
- **Feeds the spec:** navigation type, card or list layout, density, component inventory. A detection that changes nothing in the spec is a demo, not a feature.

### 9.3 Effort estimation, honestly

- Deep-SE (23,313 issues from 16 open-source projects) and TAWOS (about 500k issues from 44 projects) label tasks in story points.
- Story points are relative to each team. A model trained on them predicts the relative effort of a task from its text, not SAR.
- **Pipeline:** feature, then user-story templates from the catalog, then predicted points per story, then the company's points-to-hours ratio, then hours times rate as a SAR range.
- **Expect weak accuracy.** A replication of Deep-SE on extra TAWOS data found it rarely beat a simple median baseline, and concluded that text similarity alone is not enough to separate stories by points ([Tawosi et al.](https://arxiv.org/abs/2201.05401)).
- Report MAE against mean and median baselines, both within-project and cross-project.
- **Fallback rule:** if the model doesn't beat the catalog's own effort ranges on the company holdout, numbers come from the catalog and the model only gives a complexity class (low, medium, high). Say so in the report.

### 9.4 Scope optimizer

When the spec is over budget, three alternatives are shown: **Original** (everything requested, may exceed the budget), **Best within budget** (the model below), and **Leanest MVP** (must-haves and their dependencies only).

```latex
\max \sum_{f} v_f x_f \quad \text{s.t.} \quad \sum_{f} c_f x_f \le B, \quad x_f = 1 \;\; \forall f \in \text{Must}, \quad x_a \le x_b \;\; \forall (a \text{ requires } b), \quad \sum_{f \in G} x_f \le 1 \;\; \forall G, \quad x_f \in \{0, 1\}
```

- x\_f = 1 if feature f is included; v\_f = value from priority (should 10, could 3); c\_f = upper estimate in SAR; B = the client's maximum budget.
- G = a variant group, for example tracking as status updates or as live GPS: at most one variant is chosen.

### 9.5 Company knowledge: tables first, RAG second

- Facts (supported or not, effort ranges, rates, integrations) come only from tables.
- RAG (pgvector) indexes past project write-ups, policies and terms. It explains decisions and retrieves similar projects. It never sets a price or a yes or no.
- Retrieval is evaluated with 30 reviewer questions that have known answers (Recall@5).

### 9.6 What the LLM does and doesn't do

| LLM does | LLM doesn't |
| --- | --- |
| Holds the conversation and words the questions | Move a session between states |
| Drafts the spec from chat | Decide feasibility |
| Writes JSON patches for edits | Produce prices or effort |
| Explains impact in plain words | Classify changes (component 8 does) |
| Generates mock content packs offline | Render UI |

## 10. Prototype renderer

The prototype is a React app that draws the App Spec inside a phone frame. Every "function" is simulated in browser state; there is no backend, database or real payment.

**Component library (about 30):**

| Group | Components |
| --- | --- |
| Navigation | AppBar, BottomTabs, TabBar, BackButton, Drawer |
| Content | Banner, Carousel, CategoryChips, ProductGrid, ProductCard, ListItem, DetailHeader, Rating, EmptyState |
| Input | TextField, OTPInput, SearchBar, OptionPicker, QuantityStepper, Toggle, DateTimePicker |
| Commerce | CartSummary, PaymentSheet (mock), OrderStatusTimeline, PointsCard |
| Feedback | Toast, Modal, Loader |
| Other | MapView (static image), ProfileHeader, SettingsList |

**Screen templates (about 15):** Splash, Onboarding, Login, OTP, Catalog home, Product detail, Cart, Checkout, Order status, Orders list, Loyalty, Profile, Booking calendar, Booking confirmation, Listing detail, Search results, plus a web admin dashboard preview.

**What is simulated, and how:**

| Behavior | Simulation |
| --- | --- |
| Login and OTP | Any phone number works; the OTP is always 1234; a session flag in state |
| Navigation | Actions in the spec: navigate, back, open modal |
| Cart and orders | In-memory store (Zustand): add, remove, totals |
| Forms | Client-side format validation only |
| Payment | Mock sheet that always succeeds, labeled "demo" |
| Order tracking | Status timeline advances on a timer; the map is a static image |
| Content | Mock data packs per category (menu items, services, listings), generated once offline and reviewed by the team |

**Rules:**

- Arabic-first: `dir="rtl"`, logical CSS properties, an Arabic font, and one toggle to switch to English.
- Edit mode: every component carries `data-id`. A tap highlights it and sets it as the edit target.
- An edit re-renders only the changed component. Target: under 1 second for cosmetic changes.
- A banner on every prototype: "Prototype. Buttons and data are simulated."
- The prototype runs inside an iframe, so its code can't touch the main app.

## 11. Company side

The company gets three screens: onboarding, an inbox of submissions, and a review page per submission. Settings decide how much the client sees.

**Onboarding**

- Catalog editor: a table plus CSV import from a template (feature, category, platforms, effort hours min and max, requires, variant group, status, notes).
- Rates per role, minimum project size, integrations checklist.
- Past projects: upload description, feature list, screenshots, actual hours. These feed retrieval and calibration.

**Inbox:** each submission with client name, app category, budget fit, risk flags, and days waiting.

**Review page:** everything listed in Stage 5, plus an "edit estimate" control and a suggestion mode for pinned edits.

**Settings:**

| Setting | Options | Default |
| --- | --- | --- |
| Estimate visibility to client | Hidden, budget fit only, budget fit and range | Budget fit and range |
| Max clarification rounds | 1 to 3 | 2 |
| Withdraw allowed | Before review starts, never | Before review starts |
| After a decline | Close session, reopen as draft | Reopen as draft |
| Features not in catalog | Block, allow as "needs review" | Allow as "needs review" |

**Feedback loop:** every reviewer override (estimate edits, feasibility corrections) and every client correction of a change type ("no, I meant the whole screen") is stored with the model version that produced it. This is the retraining set that grows from real use.

## 12. Data model and API

Fourteen PostgreSQL tables cover both sides. The spec lives as JSON in `spec_versions`; everything the company states as fact lives in typed columns.

| Table | Key columns |
| --- | --- |
| companies | id, name, settings\_json |
| users | id, company\_id, role (client, reviewer, admin) |
| catalog\_features | id, company\_id, name, category, description, platforms\[\], effort\_hours\_min, effort\_hours\_max, requires\[\], variant\_group, status, embedding |
| company\_rates | company\_id, role, hourly\_rate\_sar |
| past\_projects | id, company\_id, title, description, features\[\], actual\_hours, duration\_weeks, screenshots\[\], embedding |
| kb\_chunks | id, company\_id, source, text, embedding |
| sessions | id, company\_id, client\_id, state, created\_at |
| messages | id, session\_id, role, text, attachments\[\], selected\_component\_id, created\_at |
| spec\_versions | id, session\_id, version, spec\_json, parent\_version, change\_summary, change\_type, created\_by, created\_at |
| change\_events | id, session\_id, message\_id, predicted\_type, confidence, final\_type, diff\_json, applied |
| estimates | id, spec\_version\_id, per\_feature\_json, total\_min\_sar, total\_max\_sar, model\_version |
| submissions | id, session\_id, spec\_version\_id, status, submitted\_at, withdrawn\_at |
| reviews | id, submission\_id, reviewer\_id, decision, reason\_category, notes, decided\_at |
| review\_comments | id, review\_id, target\_type (feature, screen, component), target\_id, text, suggested\_patch\_json |

**Public API (FastAPI):**

| Method | Endpoint | Does |
| --- | --- | --- |
| POST | /companies/{id}/catalog/import | CSV import of the feature catalog |
| POST | /sessions | Start a client session from a company link |
| POST | /sessions/{id}/messages | Send a message (optional selected component); returns reply, spec patch, new state |
| POST | /sessions/{id}/uploads | Upload reference screenshots; returns detected components and theme |
| GET | /sessions/{id}/spec?version=n | Read a spec version |
| POST | /sessions/{id}/versions/{n}/restore | Restore a version as a new one |
| POST | /sessions/{id}/impact/{change\_id}/confirm | Accept or cancel a big change |
| POST | /sessions/{id}/submit | Freeze the current version and submit |
| POST | /submissions/{id}/withdraw | Withdraw before review starts |
| GET | /companies/{id}/submissions | Company inbox |
| POST | /submissions/{id}/review | Decision, comments, suggested patches |
| GET | /submissions/{id}/export?format=pdf | Handoff package (pdf, md, json) |

**Internal model endpoints:** /ml/classify-requirement, /ml/classify-change, /ml/detect-ui, /ml/embed, /ml/match-screens, /ml/estimate, /ml/optimize. Each returns its model version so every result is traceable.

## 13. Tech stack

Python for everything with a model in it, React for everything the user sees. All choices are swappable if the team knows something else better.

| Layer | Choice | Why |
| --- | --- | --- |
| Client and company web app | Next.js (React) + Tailwind | One codebase for chat, prototype and dashboard |
| Prototype renderer | React components + Zustand, inside an iframe | Spec to UI is plain React; mock state stays simple |
| Backend API | FastAPI | Same language as the models |
| Orchestrator | Plain Python state machine (LangGraph only if the team already knows it) | Deterministic transitions, easy to unit test |
| Database | PostgreSQL + pgvector (Supabase works) | Catalog, specs and embeddings in one place |
| ML | PyTorch, Hugging Face Transformers, Ultralytics YOLO, scikit-learn, XGBoost | Covers every trained component |
| Graphs and optimization | NetworkX, OR-Tools or PuLP | Dependency graph and ILP |
| LLM | Any API model with reliable JSON output and good Arabic, behind one service class | Swappable, no lock-in |
| Labeling | CVAT or Roboflow (images), Label Studio (text) | Free tiers are enough |
| Experiment tracking | MLflow or Weights & Biases | Model comparison tables for the report |
| Hosting | Vercel (frontend); Render, Railway or Hugging Face Spaces (backend) | Small models run on CPU |

## 14. Datasets

Public datasets cover UI understanding and requirement text well. Nothing public covers the change classifier or real company pricing, so the team builds those four sets itself.

| Dataset | What it is | We use it for | Limit |
| --- | --- | --- | --- |
| [RICO](http://www.interactionmining.org/rico.html) | About 72k screens from 9.7k Android apps | Style clustering, retrieval; base for CLAY and Screen2Words | 2017 Android designs, noisy layouts |
| [CLAY](https://github.com/google-research-datasets/clay) | 59,555 human-annotated RICO layouts with component types | UI detector training | Android only, dated |
| [VINS](https://arxiv.org/abs/2102.05216) | Annotated UI screens across design stages, with component boxes | Detector alternative, more iOS coverage | Smaller than CLAY |
| [Enrico](https://arxiv.org/abs/2301.13280) | 1,460 cleaned RICO screens labeled with design topics | Checking whether clusters mean anything | Small |
| [Screen2Words](https://github.com/google-research-datasets/screen2words) | 112k+ summaries for about 22k RICO screens | Text-to-screen matcher | English only |
| [PROMISE\_exp](https://arxiv.org/abs/2501.06491) | 969 requirements: 444 functional, 525 non-functional, 12 classes | Requirement classifier | English, small, imbalanced |
| [Deep-SE data](https://arxiv.org/abs/2201.05401) | 23,313 issues with story points from 16 open-source projects | Effort estimator | Story points, not cost |
| [TAWOS](https://github.com/solar-group/tawos) | About 500k issues from 44 open-source agile projects | Effort estimator, more data | Same caveat; story points only on a subset |
| Change requests (ours) | About 1,500 labeled edit messages, Arabic and English | Change classifier | Needs a human-only test set |
| Gold scenarios (ours) | 40 scripted client sessions with expected specs | End-to-end evaluation | Team-made |
| Demo company (ours) | About 60 catalog features, rates, 10 past projects | Everything on the company side | Fictional unless a real company reviews it |
| Reference app features (ours) | About 50 apps across the 3 categories, feature lists written by the team from public store pages | Starter feature recommender (cold start) | Small; the company's own past projects replace it over time |

Arabic is the biggest data gap: every public text set above is English. Plan on a multilingual encoder (XLM-R, multilingual-E5, or an Arabic model such as AraBERT) and at least 300 Arabic labeled examples per text classifier, written in the dialect clients actually use.

## 15. Evaluation plan

Evaluation runs at three levels: each model against its baseline (metrics in section 9), the full loop on scripted sessions, and the business claim with real people.

**End-to-end tests (targets are starting points, adjust after the first baseline run):**

| Test | Test set | Measure | Initial target |
| --- | --- | --- | --- |
| Intake | 40 gold scenarios | Spec field F1; share of must-have features captured; questions asked | F1 0.8 or more; 90% of must-haves |
| First prototype | 40 gold scenarios | Time to render; schema-valid on first try | Under 30 s; 95% |
| Small edits | 100 scripted edits | Applied correctly on first try (human judged); latency | 85%; under 3 s |
| Change routing | 300 human-written messages | Missed feature changes after the diff guard | 5% or less |
| Optimizer | 30 over-budget scenarios | Constraint violations; share of priority value kept | Zero violations |
| Feasibility | 40 scenarios labeled by a mock reviewer | Agreement with human labels | 90% |
| Discovery | 10 vague-brief scenarios | Rounds to first prototype; share of suggested features the client accepts | Prototype after 1 round; acceptance tracked, no target yet |

**Business-level study:**

- 6 to 8 participants play clients with the same written app brief.
- Half use Mudrik. Half fill a form, then have a 20-minute call with a team member acting as business analyst.
- Measure: time to first proposal, missing requirements a reviewer finds afterwards, revision rounds, and SUS usability score.
- If a real software company in Riyadh agrees, one of their BAs reviews 5 Mudrik proposals and rates whether they would quote from them.

## 16. Build plan and team split

Build the walking skeleton first with no trained models, then swap models in one at a time. The plan assumes 8 weeks; the bootcamp dates on record end Dec 10, 2026, so confirm the real capstone deadline before committing (see the compressed plan below).

**Phases (8-week version):**

1. **Week 1. Lock the contracts.** App Spec JSON Schema, catalog schema, component list, label guides, demo company catalog, 40 gold scenarios. Gate: the schema is frozen and everyone builds against it.
2. **Weeks 1 to 3. Walking skeleton.** Chat to LLM spec to renderer with 10 components, cosmetic edits via patches, versions. No trained models yet. Gate: the coffee-app session works end to end with placeholder estimates.
3. **Weeks 2 to 5, in parallel. Models.** UI detector, requirement classifier, change dataset and classifier, estimator experiments, clustering and text-to-screen matcher. Gate: each model beats its baseline on its own test set, or its fallback is documented.
4. **Weeks 4 to 6. Intelligence wiring.** Slot checker, dependency graph, impact card, optimizer, feasibility checker, reference screenshots to theme.
5. **Weeks 6 to 7. Company side.** Submission lock and withdraw, review dashboard, pinned comments, export.
6. **Week 8. Evaluation and demo.** End-to-end tests, user study, report, rehearsed demo script.

**Compressed plan (about 2 weeks):** walking skeleton, change classifier, UI detector, one estimator experiment with baselines, submission and a simple review page. Drop the text-to-screen matcher, clustering directions, anomaly flag and PDF export.

**Team split (4 roles; merge roles if the team is smaller):**

| Role | Owns |
| --- | --- |
| Product and backend | App Spec schema, orchestrator, API, versions, submission flow |
| Frontend | Renderer and component library, chat UI, company dashboard |
| Computer vision | UI detector, palette extraction, clustering, text-to-screen matcher |
| NLP and tabular ML | Requirement classifier, change dataset and classifier, estimator, optimizer, feasibility checker |

## 17. Risks and mitigations

The two risks most likely to sink the project are drifting into a prompt-to-app generator and running out of time. Both are handled by the spec-first design and the phase gates.

| Risk | Effect | Mitigation |
| --- | --- | --- |
| Drifts into a prompt-to-app generator | Fails the brief and the curriculum | Spec-first; fixed components; trained models make the routing, detection and estimation decisions |
| Scope too big for the timeline | Nothing finishes | 3 app categories, about 30 components, phase gates, compressed plan ready |
| LLM returns an invalid spec or wrong patch | Broken prototype | Schema validation, one repair retry, keep the last valid version, undo, select-to-edit |
| Estimates look precise but aren't | Client distrust; the fight moves to the AI's number | Ranges, "preliminary" label, company controls visibility, baseline comparison in the report |
| Arabic and Saudi dialect input | Weak extraction and classification | Multilingual encoders, Arabic labeled data, dialect-heavy test sets |
| RICO is old Android | Detector weak on modern iOS screenshots | Label about 150 modern screenshots for test and fine-tuning |
| No real company data | Calibration claims are hollow | Demo company clearly labeled; ask one Riyadh company to review the catalog and share 5 to 10 past projects |
| Synthetic data inflates scores | Academic integrity problem | Human-only test sets; report the synthetic share of every training set |
| Slow edits | The prototype feels broken | Patches instead of regeneration, small models on CPU, cached embeddings |
| Prompt injection through client text | Spec or company data manipulated | The LLM only outputs schema-validated JSON; nothing in a client session can write to company tables |
| Suggested features become disputes | The company builds what the client never chose | Suggestions tagged in the spec and prototype; counted only after the client ticks them |

## 18. Open questions

These need a team decision before Week 1 ends. Proposed answers are in brackets.

- [ ] What is the capstone deadline and team size? \[If it is Dec 10, use the compressed plan\]
- [ ] Which 3 app categories? \[Ordering, booking, listings\]
- [ ] Do clients see SAR numbers by default? \[Budget fit and range\]
- [ ] Can a client withdraw after review starts? \[No\]
- [ ] Can we get one real software company in Riyadh to review the catalog and share past projects?
- [ ] Does the teacher accept an LLM for conversation and extraction, given that trained models make the core decisions?
- [ ] Which LLM? \[Judge on Arabic quality, JSON reliability and cost with 20 test prompts\]

## 19. Carrying this over to real estate

Keep the pattern: a structured spec, a deterministic renderer, and trained models around it. If the App Maker core stays generic, real estate needs a new spec, renderer and estimator, not a new product.

| Part | App Maker | Real estate module |
| --- | --- | --- |
| Reused as is | State machine, versions, submission and review, company knowledge base, impact card | Same |
| Spec | App Spec (features, screens) | Development Scenario Spec (plot, unit mix, floors, parking, finishes, financial assumptions) |
| Renderer | Phone prototype | Site layout, massing view, financial table |
| Estimator | Effort from story points | Valuation model (price per m²) trained on transaction data |
| Rules | Feature dependency graph | Verified zoning and building regulations |
| Optimizer | Feature knapsack under budget | Unit mix and land use under budget and regulations |
| Change classifier | Trained on app edit messages | Same labels, retrained with real estate edit examples |
