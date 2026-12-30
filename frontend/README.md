# StorePilot AI Frontend

واجهة StorePilot AI مبنية بـ **React + Vite** ومصممة بالعربية من اليمين إلى اليسار.

## التشغيل

```bash
npm install
npm run dev
```

تتصل الواجهة افتراضيًا بالخلفية على:

```text
http://127.0.0.1:8000
```

ويمكن تغيير العنوان عبر متغير البيئة `VITE_API_BASE_URL`.

## الاختبارات

```bash
npm test
npm run lint
npm run build
```

يوجد أيضًا اختبار قبول متصفح اختياري يحتاج Chrome وBackend وFrontend يعملان:

```bash
STOREPILOT_TEST_WORKBOOK=/full/path/to/store.xlsx npm run test:browser
```

راجع `../README.md` لتعليمات تشغيل المشروع كاملة وصيغة ملف Excel.
