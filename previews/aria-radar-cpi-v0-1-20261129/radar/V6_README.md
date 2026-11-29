# Corporate Pain Index — CPI-v0.1 (طبقة محلية مقترحة)

**وضع صريح:** هذا **مؤشر داخلي مقترح وغير معتمد عالميًا وغير مُختبر إحصائيًا بعد**.
لا يغيّر بوابات `radar_cli.py`، ولا يفتح اتصالًا بأي شركة، ولا يضيف موصلًا حيًا،
ولا يغيّر الصفحة التجارية المنشورة. كل صف يبقى `UNVERIFIED` و`no_contact=true`.

**Plain English:** CPI-v0.1 is a local, offline, deterministic scoring layer for
the existing Global Opportunity Radar. It is **not** a validated global index,
not a live feed, not a sending tool, and not permission to contact anyone.

---

## 1) لماذا طبقة منفصلة؟

الرادار الحالي ينتج صفوف `UNVERIFIED` من نصوص مهمة #121 فقط. الطبقة الجديدة تُضيف
تقييمًا قابلًا للتفسير دون أن تدّعي أن الإشارة «مشكلة مؤكدة» أو أن الدرجة «إذن اتصال»:

`إشارة → مشكلة → شركة → حل LogicDrum معتمد → فرصة للمراجعة فقط`

يتم فصل ثلاثة أبعاد حتى لا تبدو شركة صاخبة لكن غير قادرة على الدفع «فرصة عالية»:

| البعد الفرعي | المكوّنات | الحد الأقصى |
|---|---|---:|
| `pain_score` | شدة المشكلة 25 + تكرار الشكاوى 20 | 45 |
| `business_impact_score` | الأثر المالي/التشغيلي 20 + مؤشرات الميزانية 10 | 30 |
| `readiness_score` | القدرة على تقديم الحل 15 + الوصول لصاحب القرار 10 | 25 |
| `cpi` | المجموع | 100 |

---

## 2) المعادلة (قابلة لإعادة التشغيل)

لكل إشارة نُنتج سجل دليل:

```json
{
  "signal_id": "sig-001",
  "entity_id": "synth-example-co",
  "problem_id": "AFTER_HOURS_ENQUIRY",
  "source_id": "play",
  "url": "https://...",
  "fetched_at": "2026-11-27T00:00:00Z",
  "content_sha256": "<64 lowercase hex>",
  "signal_type": "complaint",
  "raw_value": 12,
  "age_days": 2,
  "reliability": 0.95
}
```

```text
v         = min(1, raw_value / threshold[signal_type])
freshness = max(0.2, exp(-age_days / 45))
adjusted  = v × freshness × reliability
component = weight × max(adjusted signals for that component)
cpi       = Σ component_scores        (0–100)
```

استخدام `max` (وليس الجمع) داخل كل مكوّن مقصود: تكرار شكاوى متعددة من النوع نفسه يرفع
**الثقة** عبر عدد المصادر المستقلة، لكنه لا يضخّم النتيجة خطيًا.

### خريطة النوع → المكوّن

| `signal_type` | المكوّن | ملاحظة |
|---|---|---|
| `complaint`, `review_low_rating`, `outage`, `status_incident` | `severity` | شكوى/انقطاع فعلي |
| `risk_factor`, `finance_context` | `financial_operational_impact` | EDGAR/مالي |
| `hiring`, `tender` | `budget_signals` | توظيف/مناقصة = نية ميزانية |
| `trend_delta`, `news_mention` | `complaint_frequency` | **Google Trends هنا فقط؛ لا يُحتسب ألمًا أو أثرًا ماليًا** |
| `capability_fit` | `solution_fit` | ملاءمة حل معتمد |
| `decision_access` | `decisionmaker_access` | إمكانية الوصول لصاحب قرار |

المصادر القوية: `play`, `g2`, `trustpilot`, `edgar`, `status_page`, `jobs`, `tender`.
المصادر الضعيفة: `news_rss`, `gdelt`, `trends`, `similarweb`, `finance`, `manual_review`.

**توافق إلزامي في الكود:** كل مصدر يسمح فقط بأنواع الإشارات التي يستطيع فعليًا رصدها؛
مثلاً `trends` لا يستطيع إرسال `complaint`، و`play` لا يستطيع إرسال `trend_delta`.
بهذا يصبح «Trends ليس شدة مشكلة» شرطًا مُنفَّذًا لا مجرد تعليق.

### الثقة والبوابة

```text
high   = ≥2 مصادر مختلفة AND مصدر قوي واحد AND كل الإشارات ≤45 يومًا
medium = مصدر قوي واحد، أو مصدران مختلفان ضعيفان
low    = غير ذلك
```

| CPI | الثقة | التصنيف |
|---:|---|---|
| 80–100 | high | `HIGH_PRIORITY_REVIEW_ONLY` |
| 80–100 | medium/low | **`MONITOR_VERIFY` تخفيض إجباري** |
| 60–79 | أي | `QUALIFY_FURTHER` |
| 40–59 | أي | `MONITOR` |
| 0–39 | أي | `LOW_PRIORITY` |
| أي | مشكلة غير قابلة للبيع | `NO_FIT` |

**قاعدة حاكمة:** الدرجة ليست إذنًا. كل الصفوف تحمل
`verification_status=UNVERIFIED`, `contact_authorization=NOT_GRANTED`,
`no_contact=true`, `next_step=owner_review_only` — حتى لو حاولت بيانات الإدخال
تغييرها. لا تواصل إلا بقرار مالك صريح بعد مراجعة بشرية.

---

## 3) ربط المشكلة بالحل (problem_taxonomy.json)

| `problem_id` | الحل المرتبط | قاعدة الاستبعاد |
|---|---|---|
| `AFTER_HOURS_ENQUIRY` | `front_desk` | يُستبعد إن وُجد استقبال آلي مُثبت بالفعل |
| `DUPLICATE_BOOKING` | `front_desk` (request ID + slot guard) | يُستبعد دون دليل تكرار فعلي |
| `RECON_EXCEPTIONS` | `recon` | يُستبعد إن كانت المشكلة محاسبية/ضريبية خارج نطاق العرض |
| `DELIVERABILITY` | `diagnostic_only` — **ليس منتجًا للبيع** | `NO_FIT` دائمًا؛ لا نخترع عرضًا جديدًا |

مرجع العروض المعتمد هو `offers.html` المنشور: Front Desk `USD 990 setup + USD 199 per month`
وRecon `request a quote` على سيناريو synthetic من ملفين. لم يتغير هذا الملف.

---

## 4) الملفات والتشغيل

```powershell
cd release_five_20261128/radar
python build_v6.py
python -m unittest -v test_cpi_v6.py
python -m unittest -v test_radar_cli.py
```

| الملف | الغرض |
|---|---|
| `cpi.py` | دالة نقية: تحقق، تقييم، ثقة، تصنيف؛ بلا شبكة أو إرسال |
| `problem_taxonomy.json` | المشكلة ← الحل المعتمد + قاعدة الاستبعاد |
| `signals_v6_seed.json` | 20 إشارة **synthetic** لخمس حالات عرض؛ لا شركات حقيقية |
| `build_v6.py` | يولّد المخرجات الحتمية؛ لا يكتب خارج `V6_OUT` |
| `V6_OUT/opportunities_v6.jsonl` | صف مُقيّم واحد لكل سطر |
| `V6_OUT/radar_v6_digest.json` / `.md` | ملخص إنساني وآلي |
| `V6_OUT/scoring_trace.json` | أثر كل إشارة وقيم `max` لكل مكوّن |
| `test_cpi_v6.py` | 26 اختبارًا محليًا، من ضمنها إعادة تشغيل حتمية، منع الشبكة، توافق المصدر/نوع الإشارة، ورفض القيم غير المنتهية |
| `V6_EVIDENCE_20261129.json` | التجزئات، نتائج الاختبارات، النسخة الاحتياطية والتراجع |

عناوين `.invalid` وكل `content_sha256` في البذرة **عناصر نائبة synthetic**؛
لم يتم fetch لأي رابط، ولا توجد إيصالات حقيقية في هذه البيئة.

---

## 5) خطة التجريب الآمنة (قبل أي استخدام عملي)

1. عيّنة 20 شركة من القائمة الحالية + 10 شركات ضبط لا تظهر عليها مشكلة معروفة.
2. تصنيف يدوي من المالك لأعلى 10: «ذو صلة / غير ذي صلة / غير كافٍ».
3. قياس `precision@10`، ومعدل الإيجابيات الكاذبة، ونسبة الصفوف التي تحمل دليلين مستقلين.
4. معيار القبول المقترح: ≥7/10 ذات صلة، صفر تواصل غير مصرّح، صفر اشتراكات مدفوعة،
   وإعادة تشغيل نفس البيانات تعطي نفس الدرجات تمامًا.
5. لا يُرقّى المؤشر من `CPI-v0.1` إلى «جاهز تشغيليًا» إلا بعد هذه الخطوات موافقة المالك.

---

## 6) الخطوط الحمراء

- لا اتصال عملاء، ولا نموذج إرسال، ولا رد تلقائي، ولا إعادة إرسال.
- لا OTP/كلمات مرور ولا بيانات شخصية ولا تخزين بيانات حساسة.
- لا Ads، ولا DNS/بريد، ولا فوترة، ولا مزوّد جديد، ولا إنفاق.
- لا ادّعاء «مشكلة مؤكدة» من نطاق مجرد أو خبر واحد أو Google Trends.
- لا تغيير في `offers.html` المنشور؛ معاينة العروض/الحجز ما زالت تنتظر موافقة آريا الصريحة.
- لا تغيير في `main` أو إعدادات Pages أو أي مستودع بعيد.
