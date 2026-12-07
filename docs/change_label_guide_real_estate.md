# R2.15 Change-request labels for real estate (addendum)

Read `docs/change_label_guide.md` first. Same 6 labels, same rule: **one label per message**, and the label decides whether Mudrik applies the change at once or shows the cost impact card first.

Here the client is looking at a **development scenario**: a plot, what can be built on it (floors, footprint, units, parking), the finish level, the cost and the expected rent or sale price. Then they type what they want changed.

## What each label means for real estate
| Label | It means here | Cost changes? |
|---|---|---|
| `cosmetic` | How it **looks** in the render, at the same spec: facade colour, style of the drawing, which view is shown | No |
| `content` | **Names and labels**: project name, unit or room names, the text on the report | No |
| `structural` | **Move or reorder what is already there**: swap rooms, move the entrance, put parking in the basement, change which side faces the street | Maybe a little |
| `feature` | Anything that **changes the cost or the revenue**: add or remove a floor, a pool, an annex, a lift; finish level; unit mix (more or fewer apartments); a basement that wasn't planned | **Yes** |
| `vague` | Unhappy or unsure, **no concrete target** | Not yet known |
| `question` | Asks for **information**, changes nothing | No |

## Five examples per label
For learning the labels only. **Never copy them into the dataset**, and don't write near copies of them.

**cosmetic**
1. خل لون الواجهة بيج بدل الرمادي
2. Show it from the street side, not from above
3. الرسمة باهتة، خل الألوان أوضح
4. أبي أشوف الواجهة بالليل
5. Make the windows look bigger in the drawing

**content**
1. سمّ المشروع "دار الياسمين"
2. Rename apartment 1 to A1 and apartment 2 to A2
3. اكتب "مجلس رجال" بدل "صالة" في الدور الأرضي
4. التقرير يطلع باسم أبوي مو باسمي
5. Change "ملحق" to "roof annex" in the English version

**structural**
1. خل المواقف قبو
2. Put the kitchen at the back instead of next to the entrance
3. بدّل غرفة النوم الرئيسية مع غرفة الضيوف
4. أبي المدخل من الشارع الجانبي
5. Move the stairs to the middle

**feature**
1. زيد دور
2. أبي مسبح في الحوش
3. خل التشطيب فاخر
4. Make it 6 apartments instead of 4
5. شيل الملحق، ما أحتاجه

**vague**
1. مدري، حاسه مو مربح
2. It doesn't feel like a family home
3. مو هذا اللي تخيلته
4. Something about the layout is off
5. الأرقام ما ريحتني

**question**
1. كم يزيد السعر لو زدت دور؟
2. Is a basement allowed in this district?
3. وش الفرق بين التشطيب العادي والفاخر؟
4. How long would the build take?
5. أقدر أأجر الملحق لحاله؟

## Borderline cases
1. **Finish level is `feature`.** "خل التشطيب فاخر" sounds cosmetic but changes the cost per m². Same for "stone facade instead of paint" when it is a material change, not a colour.
2. **Colour of the same material is `cosmetic`.** "خل الحجر لونه أفتح" changes nothing in the cost table.
3. **Removing is `feature` too:** "شيل المسبح" changes the estimate.
4. **Unit mix is `feature`:** more or fewer units changes both cost and revenue, even with the same floor area.
5. **Parking to the basement is `structural`** (moving an existing part, per the plan). If the plan had **no basement** before, adding one is `feature`. Open question for the team: is "خل المواقف قبو" structural or feature when the basement is new? Label it `structural` until decided and note it in `note`.
6. **Mixed messages:** pick the most expensive label: `feature` > `structural` > `content` > `cosmetic`. "غير لون الواجهة وزيد دور" is `feature`.
7. **"Is it allowed?" is `question`.** "Is a basement allowed?" asks; "أبي قبو" requests (`feature`).

## How to write messages
Each writer adds a file `data/real_estate/change_requests_re/raw/<your-name>.csv`:

```
text,label,language,note
زيد دور ثاني للشقق,feature,ar,
```

- Imagine you own a plot in Riyadh and Mudrik just showed you a villa or a small apartment building on it. Write what you would really type.
- Target about 300 messages from the team and classmates, about 50 per label. Mix about 50% Saudi Arabic, 25% English, 25% mixed. Short chat style, typos are fine.
- **Your own words only.** No AI, no copying from the examples above or from each other.
- No real names, phone numbers, deed numbers or addresses.

## Test set and agreement
- `python data/real_estate/scripts/08_change_requests_re.py build` merges the files, drops duplicates and rows too close to the guide examples, and freezes **100 human messages as the test set**, stratified by label. The test set is never paraphrased or used for training.
- It also writes `agreement_100_for_b.csv`: 100 messages **without** the writer's label. A second person labels them blind in `label_b`.
- `python data/real_estate/scripts/08_change_requests_re.py kappa` reports Cohen's kappa. Target **0.7 or more**; if lower, look at the top confusions, fix the rules above, and re-label.
- Paraphrases (LLM or by hand) only for training rows, and the synthetic share is reported.
