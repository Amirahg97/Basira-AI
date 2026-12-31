# بصيرة | Basira 2.0

> **متجرك، برؤية أوضح.**

**[Live demo | جرّب بصيرة مباشرة](https://basira-ai-rh2h.onrender.com/)** — sample data only, no login or upload. The free host may take about a minute to wake up after inactivity.

[![Project checks](https://github.com/Amirahg97/Basira-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/Amirahg97/Basira-AI/actions/workflows/ci.yml)

## English overview

**Basira 2.0 (formerly StorePilot AI)** is an Arabic-language merchant
intelligence platform that combines deterministic retail analytics, a
bounded evidence-grounded multi-stage workflow, time-series forecasting,
inventory risk simulation, anomaly detection and human-reviewed decision
support in one responsive interface.

- **Problem:** Merchants need meaningful insights from orders, sales and
  inventory data without building their own reporting tools.
- **Approach:** FastAPI routes questions to specialized analysis components.
  Deterministic calculations provide the business facts; optional local
  Codex CLI enhancement can improve wording in development mode.
- **Stack:** Python · FastAPI · Pandas · LangGraph · scikit-learn · PostgreSQL/pgvector · React · JavaScript · Vite · Docker.
- **Evidence:** [System architecture & release guide](docs/basira-2-release.md) · [Forecast evaluation](docs/basira-2-predictive.md) · [Quality benchmark](docs/basira-2-quality.md) · [Security limitations](docs/basira-2-security.md).
- **Portfolio demo:** Explore a bundled example store with 24 orders,
  SAR 12,800 in sales, and five delayed orders. No account or upload is required.

This public portfolio snapshot contains only the project’s reviewed current files and bundled synthetic demo data.
The original development repository and its history are intentionally not included.

This is a portfolio prototype, not a production-certified commerce platform or
an autonomous LLM-based decision system. The public Docker demo disables
workbook uploads and local LLM enhancement; see [security and privacy](SECURITY.md).

---

**بصيرة** مساعد عربي للتاجر يحوّل بيانات المتجر إلى مؤشرات واضحة، تحليل عملي، توصيات قابلة للتنفيذ، وتقارير PDF جاهزة للمشاركة. في التشغيل المحلي يمكن رفع ملف Excel وطرح سؤال بالعربية، بينما تتيح نسخة العرض العامة استكشاف المتجر التجريبي دون رفع الملفات أو تسجيل الدخول.

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Amirahg97/Basira-AI)

## Product preview | معاينة بصيرة

Screenshots of the running public-demo interface using the bundled example data.

![Basira Arabic welcome page](docs/screenshots/demo-entry.webp)

![Basira Arabic analytics dashboard](docs/screenshots/demo-dashboard.webp)

![Basira 2.0 prioritized decision center](docs/screenshots/decision-center.webp)

## ماذا يقدم بصيرة؟

- تحليل الطلبات المكتملة، المعلقة، المتأخرة، الملغاة والمسترجعة.
- حساب إجمالي المبيعات، متوسط قيمة الطلب، ومؤشرات أداء المتجر.
- تقييم المخزون وإظهار المنتجات منخفضة المخزون أو النافدة.
- تحليل العملاء والمدن والفرص والمخاطر والأولويات الإدارية.
- لوحة مؤشرات ورسوم بيانية تستند إلى الملف المرفوع، دون أرقام تجريبية ثابتة.
- إجابات عربية تتعامل مع الأسئلة الطبيعية والأرقام العربية.
- تنزيل تقرير PDF عربي يحمل هوية بصيرة ويضم المؤشرات والنتائج والتوصيات.
- تجربة متجر عربي جاهز فورًا من شاشة الدخول، بدون تسجيل أو رفع ملف Excel.
- تجربة متجاوبة مع الجوال والكمبيوتر، مع خط النسخ وهوية عربية كاملة.
- تحسين اختياري للصياغة عبر Codex CLI المحلي؛ يستمر التحليل حتى عند عدم توفره.

## كيف يعمل؟

```mermaid
flowchart LR
    Merchant[التاجر] --> Upload[رفع ملف Excel وطرح سؤال]
    Upload --> API[FastAPI]
    API --> Router[توجيه السؤال]
    Router --> Agents[وكلاء الطلبات والمبيعات والمخزون]
    Agents --> Insights[المؤشرات والمخاطر والفرص]
    Insights --> Dashboard[لوحة عربية وتوصيات]
    Dashboard --> PDF[تقرير PDF]
```

الحقائق والأرقام تصدر من المعالجة الحتمية ووكلاء التحليل. في وضع العرض العام لا يتم تشغيل Codex أو استقبال ملفات Excel. في التشغيل المحلي الاختياري قد يمرر Codex السؤال والنتائج المنظمة لمزود الخدمة المحدد؛ راجعي [سياسة الأمان والخصوصية](SECURITY.md) قبل استخدام أي بيانات حساسة.

## تجربة عرض سريعة

للدخول مباشرة بدون ملفات، اختاري **جرب بصيرة** من شاشة الدخول. تظهر لوحة متجر جاهزة تضم 24 طلبًا، مبيعات بقيمة 12,800 ريال، 5 طلبات متأخرة، ومنتجات تتطلب متابعة المخزون. يمكن طرح الأسئلة وتحميل التقرير PDF باستخدام البيانات نفسها.

ولتجربة رفع ملف (في التشغيل المحلي فقط)، أنشئي ملف عرض من بيانات المشروع الموجودة:

```bash
python scripts/create_demo_workbook.py
```

سينشأ الملف هنا:

```text
demo/basira-demo.xlsx
```

ثم:

1. هيّئي حسابًا اصطناعيًا خاصًا وفق [دليل الأمان](docs/basira-2-security.md)، ثم سجّلي الدخول. ويمكن للمطور استخدام الوضع المحلي المعزول الصريح في الدليل لاختبار الملفات التجريبية فقط.
2. ارفعي `demo/basira-demo.xlsx`.
3. جرّبي أحد الأسئلة:

   - `حلل متجري بالكامل`
   - `كم عندي طلب متأخر؟`
   - `ما إجمالي المبيعات؟`
   - `وش أهم فرص تحسين أداء متجري؟`
   - `وش أول قرار إداري لازم أتخذه؟`

4. راجعي المؤشرات والرسوم والتوصيات.
5. اختاري **تحميل التقرير PDF** للحصول على تقرير عربي جاهز للمشاركة.

## التشغيل المحلي

### تشغيل الخلفية

من جذر المشروع:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn backend.app.main:app --reload
```

الخدمة تعمل على:

```text
http://127.0.0.1:8000
```

روابط المراجعة:

- Swagger: `http://127.0.0.1:8000/docs`
- فحص الجاهزية: `http://127.0.0.1:8000/healthz`

### تشغيل الواجهة

في Terminal جديد:

```bash
cd frontend
npm ci
npm run dev
```

افتحي رابط Vite الذي يظهر، مثل `http://localhost:5173`. يسمح التطبيق بأي منفذ محلي يختاره Vite.

## النشر على Render

المشروع مجهز ليعمل كخدمة ويب واحدة: يبني Docker واجهة React، ثم يعرضها FastAPI من العنوان نفسه. افتراضيًا يعمل Docker في وضع العرض العام بالبيانات التجريبية فقط. يجب إبقاء هذا الوضع مفعّلًا عند النشر العام.

1. اضغطي زر **Deploy to Render** أعلى الصفحة.
2. سجلي الدخول إلى Render واسمحي له بالوصول إلى المستودع عند الحاجة.
3. راجعي الخدمة `basira-ai` واختاري خطة **Free** إذا كانت مناسبة لك.
4. وافقي على النشر وانتظري اكتمال البناء.
5. افتحي رابط الخدمة العام الذي يظهر في لوحة Render.

إعدادات النشر موجودة في `render.yaml`، وفحص الجاهزية يستخدم `/healthz`. لا يحتاج تشغيل النسخة المنشورة مفتاح OpenAI أو Codex CLI؛ تعمل الإجابات والقواعد المحلية دون خدمات ذكاء اصطناعي خارجية. تأكدي من صلاحية بيانات العرض وأصوله للنشر قبل النشر.

> الخطة المجانية قد تدخل في وضع السكون بعد فترة من عدم النشاط، لذلك قد يستغرق أول فتح بعد السكون وقتًا إضافيًا. راجعي [قيود Render المجانية](https://render.com/docs/free).

### تجربة نسخة النشر عبر Docker

```bash
docker build -t basira-ai .
docker run --rm -p 8000:8000 basira-ai
```

بعدها افتحي:

```text
http://localhost:8000
```

### إعدادات اختيارية

| المتغير | الاستخدام |
|---|---|
| `PORT` | منفذ الاستضافة؛ تقرأه الخدمة تلقائيًا. |
| `VITE_API_BASE_URL` | عنوان خلفية منفصلة عند بناء الواجهة بشكل مستقل. |
| `BASIRA_ALLOWED_ORIGINS` | عناوين واجهات خارجية مسموحة، مفصولة بفواصل عند الحاجة. |
| `BASIRA_PUBLIC_DEMO_ONLY` | إعداد تشغيل الخلفية؛ مفعّل افتراضيًا في Docker، يمنع رفع الملفات ويعطّل Codex. |
| `VITE_BASIRA_PUBLIC_DEMO_ONLY` | إعداد بناء الواجهة؛ مفعّل افتراضيًا في Docker، يخفي تسجيل الدخول ورفع الملفات. |

في النشر العام المعتاد بخدمة واحدة لا تحتاجين إلى ضبط متغيرات إضافية. لا تعطّلي وضع العرض العام على خدمة مكشوفة للإنترنت.

## بنية المشروع

```text
Basira-AI/
├── backend/app/
│   ├── agents/                  وكلاء التحليل
│   ├── routes/                  نقاط API
│   ├── router/                  توجيه الأسئلة
│   ├── services/                قراءة الملفات والمؤشرات والصياغة
│   └── main.py                  التطبيق وخدمة ملفات الواجهة المنشورة
├── frontend/
│   ├── public/                  الخطوط وأيقونة بصيرة
│   └── src/                     الواجهة والرسوم وتقارير PDF
├── data/                        بيانات العرض الأساسية
├── scripts/create_demo_workbook.py
├── Dockerfile
├── render.yaml
├── requirements.txt
└── README.md
```

## صيغة ملف Excel

ورقة الطلبات مطلوبة، وورقة المنتجات اختيارية:

| الحقل | أمثلة أسماء الأعمدة المقبولة |
|---|---|
| رقم الطلب | `order_id`, `order number`, `رقم الطلب` |
| العميل | `customer`, `customer name`, `اسم العميل` |
| حالة الطلب | `status`, `order status`, `حالة الطلب` |
| قيمة الطلب | `sales`, `total`, `revenue`, `قيمة الطلب` |
| المدينة | `city`, `location`, `المدينة` |
| اسم المنتج | `name`, `product name`, `اسم المنتج` |
| المخزون | `stock`, `inventory`, `المخزون` |
| الكمية المباعة | `sold`, `units sold`, `الكمية المباعة` |

الحد الأقصى للملف **10 ميجابايت**، مع فحوصات للملفات التالفة، القيم غير الصحيحة، وتجاوزات الحجم.

## أهم واجهات API

| المسار | الاستخدام |
|---|---|
| `GET /healthz` | فحص جاهزية الخدمة |
| `POST /upload/ask` | رفع Excel وطرح سؤال (التشغيل المحلي فقط) |
| `POST /demo/ask` | تحليل المتجر التجريبي وطرح الأسئلة بدون رفع ملف |
| `POST /upload/insights` | استخراج مؤشرات المتجر (التشغيل المحلي فقط) |
| `GET /dashboard/summary` | ملخص بيانات العرض |
| `GET /orders` | الطلبات التجريبية |
| `GET /orders/delayed` | الطلبات المتأخرة |

## الاختبارات

تعمل فحوصات الخلفية والواجهة تلقائيًا عبر GitHub Actions عند طلبات الدمج والتحديثات على الفرع الرئيسي. يمكن تشغيلها محليًا:

```bash
python -m pytest -q
```

```bash
cd frontend
npm test
npm run lint
npm run build
```

## حدود النسخة الحالية

- تسجيل الدخول الخاص يستخدم مصادقة من الخادم وجلسات قابلة للإلغاء، مع صلاحيات وRLS؛ لا يزال تشغيل بيانات حقيقية يحتاج مراجعة أمنية مستقلة.
- وضع العرض العام مخصص للبيانات التجريبية؛ يمنع رفع الملفات ويعطّل تحسين الردود عبر Codex.
- تبقى بيانات التجار الحقيقية خارج العرض العام؛ يلزم تجهيز وتشغيل البنية الأمنية ومراجعة الخصوصية والتقييم الأمني قبل استخدامها.
- التحليل لا يحتاج قاعدة بيانات، ولا تُحفظ الملفات المرفوعة كسجل دائم.
- Codex CLI اختياري لتحسين الصياغة في البيئة المحلية فقط؛ عدم توفره لا يمنع عمل النظام.

---

**بصيرة — متجرك، برؤية أوضح.**

## Basira 2.0 — Evidence-grounded Intelligence Lab

An incremental, demo-only intelligence layer that preserves the existing application,
financial calculations, and visual identity. Open the synthetic demo and scroll to
**مختبر الذكاء المدعوم بالأدلة** to try the new workflow.

- **LangGraph:** a bounded supervisor, retrieval, analytics, evidence-ranking,
  composition and verification workflow.
- **Retrieval-augmented answers:** an original, versioned Arabic retail knowledge
  base, multilingual hybrid lexical/latent-semantic matching, passage IDs and
  source citations. Optional pgvector retrieval is available in private local mode.
- **Verified facts:** the existing financial engine supplies all metrics. The
  composer renders only curated passages and computed aggregates; the optional
  model cannot invent a number or execute a business action.
- **Optional real LLM adapter:** the OpenAI Responses API can rank evidence when
  explicitly configured in a local installation; the public demo always uses the
  local workflow without an API key. This phase does not provide free-form LLM chat.
- **Evaluation:** golden retrieval cases, abstention, financial-integrity,
  injection-boundary, provider-mock and UI tests.

Try the endpoint locally:

```bash
curl -X POST http://127.0.0.1:8000/demo/intelligence/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"كيف أحسن المبيعات؟"}'
```

See [architecture, configuration, evaluation and roadmap](docs/basira-2-roadmap.md)
for the current scope and upcoming phases.

## Basira 2.0 — Predictive analytics

The demo now includes a separate on-demand **predictive dashboard** (عرض التوقعات),
with reproducible synthetic daily/SKU history, a 14-day sales forecast with an
uncertainty range, stockout-risk scenarios, and Isolation Forest alerts.

| Evaluation on independent synthetic test days | Result |
|---|---:|
| Sales WAPE (Ridge) | 10.70% |
| Seasonal-naive WAPE | 19.76% |
| Anomaly precision / recall | 85.71% / 100% |

These are synthetic benchmark results, not claims of production performance.
The original deterministic reports are unaffected. Reproduce the evaluation
using `python scripts/evaluate_predictive.py`. Consult the
[predictive analytics architecture and evaluation](docs/basira-2-predictive.md)
for data, model assumptions, split dates and limitations.

## Basira 2.0 — Semantic retrieval and persistence

The intelligence lab now has offline bilingual dense LSA embeddings and a
hybrid retrieval policy. An optional local PostgreSQL + pgvector integration
provides versioned migrations, scoped synthetic store/snapshot/report/turn
repositories, and exact vector search with provenance validation. Public demo
mode remains offline and never connects to a database.

On a small designed 20-question domain benchmark, top-three citation recall
improved from 4/20 lexical to 19/20 hybrid; both abstained on 8/8 unsupported
questions. This is a targeted regression benchmark, not production accuracy.
The default LSA embeddings are not a pretrained neural embedding model.

See the [semantic retrieval and persistence guide](docs/basira-2-semantic.md)
for optional setup, reproduction, results and known limitations.

## Basira 2.0 — private authentication and tenant security

The private synthetic workspace supports server-side Argon2id authentication,
revocable opaque sessions, three roles, restricted PostgreSQL runtime
credentials and forced row-level security. The public demo remains accountless
and upload-free. Rate limits, scope-aware audit events and pre-upload
authorization are enforced on the backend. See
[the private workspace security guide](docs/basira-2-security.md) for
provisioning, evaluation and remaining deployment/security prerequisites.

## Basira 2.0 — quality evaluation and operations

A versioned offline benchmark tests the full evidence-grounded workflow,
with citation integrity, relevance, numerical correctness, refusals and
model-adapter contract tests. An evaluation panel in the Arabic demo
shows measured results, including limitations. The baseline new-question
Recall@3 is 75% and exact citation provenance is 22/22; these are small
synthetic regression measurements, not live LLM performance. Backend CI
enforces code coverage and publishes quality artifacts. Optional
operator-only metrics track bounded latency and error counts without raw
request data. See the [quality and operations guide](docs/basira-2-quality.md).

## Basira 2.0 — executive decision center

The predictive dashboard derives recommendations from the same versioned
synthetic forecast, simulated inventory risk and historical anomaly
signals. Filter the prioritized plan by category or severity, inspect the
evidence, review steps and follow source links. Review checkmarks are local
and do not execute an action. See the
[system architecture and decision policy](docs/basira-2-release.md).
