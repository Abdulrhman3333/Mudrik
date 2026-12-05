# 2.3 Change-request label guide

A client looks at the prototype and types a message. The change classifier (4.4) gives each message **one** of 6 labels. The label decides what Mudrik does: apply it silently, or show the cost impact card first.

## The 6 labels
| Label | It means | Mudrik does | Cost changes? |
|---|---|---|---|
| `cosmetic` | Change how something **looks**: colour, size, font, corner radius, spacing, dark mode, icon style | Patch the component's props now | No |
| `content` | Change **what it says or shows**: text, button label, prices, photos, placeholder data, a name | Patch the component's props now | No |
| `structural` | Move, add, remove or reorder **existing kinds of things**: components, screens, tabs, layout (grid to list), navigation order | Impact card if the screens change | Maybe a little |
| `feature` | Add, remove or swap **functionality** that the studio prices: a payment method, delivery, loyalty, login type, chat, tracking | Impact card with the new estimate | **Yes** |
| `vague` | Unhappy or unsure but **no concrete target** | Short diagnosis questions | Not yet known |
| `question` | Asks for **information**, changes nothing | Answer | No |

## Five examples per class
These examples are for learning the labels only. **Never copy them into the dataset.**

**cosmetic**
1. خل الزر أخضر بدل الأزرق
2. Make the font bigger on the menu, I can barely read it
3. الصور حقت المنتجات خلها مدورة شوي
4. ابي dark mode
5. The cards feel cramped, add more space between them

**content**
1. غير كلمة "اطلب الآن" إلى "اطلب وتمتع"
2. The latte should be 18 riyals not 16
3. حط صورة الفرع الجديد بدل هذي
4. Rename the "Orders" tab to "My orders"
5. اكتب تحت اللوقو "قهوة مختصة من ٢٠١٩"

**structural**
1. انقل زر السلة فوق جنب البحث
2. Show the menu as a list instead of a grid
3. شيل البانر من الصفحة الرئيسية
4. Put the profile tab first in the bottom bar
5. أبي صفحة المنتج يطلع فيها الوصف قبل الصورة

**feature**
1. أبي العميل يقدر يدفع بآبل باي
2. Add delivery, not only pickup
3. شيلوا نظام النقاط، ما نحتاجه
4. Can customers track the driver live on a map?
5. أبي تسجيل دخول بنفاذ بدل رقم الجوال

**vague**
1. مدري، حاسه ناقص شي
2. It doesn't feel premium enough
3. مو هذا اللي في بالي
4. Something about the home page is off
5. الشكل عادي مرة، أبيه يفرق

**question**
1. كم بيكلف لو أضفنا التوصيل؟
2. Does the app work on iPad?
3. وش الفرق بين النقاط والبطاقة؟
4. How long will development take?
5. هل أقدر أغير المنيو بنفسي بعدين؟

## Decision rules
1. **Does it change what the studio builds or charges?** Then it's `feature`, even if it sounds small ("add Apple Pay" is a feature, not a button).
2. **Removing** a feature is also `feature`: it changes the estimate.
3. **Mixed messages:** pick the most expensive label. Order: `feature` > `structural` > `content` > `cosmetic`. "Make the button green and add Apple Pay" is `feature`. Missing a feature is the costly error.
4. **Question or request?** "Can you make it green?" is a request, so `cosmetic`. "Can the app work offline?" asks for information, so `question`. If the client clearly wants it, it's a request.
5. **`vague` only when there is no target at all.** "The colours are ugly" has a target (colours), so it's `cosmetic`. "I don't like it" is `vague`.
6. Dark mode, theme and font are `cosmetic`. A new screen made only of existing features is `structural`. A new screen that needs new functionality (a chat screen) is `feature`.

## How to write your messages
Each member writes **about 75 messages** (about 12 per label) into `data/change_requests/raw/<your-name>.csv`:

```
text,label,language
خل الزر أكبر شوي,cosmetic,ar
```

- Open the coffee prototype (or imagine a booking or listings app) and write what a real client would type.
- Mix about 50% Saudi Arabic, 25% English, 25% mixed. Use real chat style: short, typos, no punctuation, "ابي", "خل", "شيل".
- Vary length: some 3 words, some 2 sentences. Don't start every message the same way.
- **Your own words only.** No AI, no copying from the examples above or from each other.
- No real client names, phone numbers or private messages.

## Agreement check (kappa)
After building, 200 human messages are sent to a **second person** who labels them blind (`data/agreement_200.csv`, column `label_b`, without seeing `label_a`). Target: Cohen's kappa of at least **0.7**. If lower, look at the top confusions, fix the rules above, and re-label.

## Splits and data sources
- **Half of the human messages (at most 300) go to test** before anything is generated. Test is human-only and never paraphrased.
- LLM paraphrases are made from **train messages only**. A person checks every row (`checked = yes`). A paraphrase keeps its parent's group, so it never ends up in test.
- AURA (Arabic app reviews, MIT) and Maalej (English app reviews) are app reviews, not prototype change requests. If used, they are **extra training data only**, mostly for `feature`. Report their share.
- `ml/training/change_data.py` builds the file; `ml/notebooks/change_data.ipynb` runs it and reports kappa, leakage checks and the synthetic share.
