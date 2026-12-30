import { BRAND_NAME, BRAND_TAGLINE } from "../branding";
import {
  displayLabel,
  formatPriority,
  formatStructuredValue,
  hasDisplayValue,
  isRecord,
  normalizeMessageResponse,
} from "./responseFormatting";

const PAGE_WIDTH = 1240;
const PAGE_HEIGHT = 1754;
const PDF_PAGE_WIDTH = 595.28;
const PDF_PAGE_HEIGHT = 841.89;
const MARGIN = 86;
const CONTENT_WIDTH = PAGE_WIDTH - MARGIN * 2;
const CONTENT_RIGHT = PAGE_WIDTH - MARGIN;
const CONTENT_BOTTOM = PAGE_HEIGHT - 138;
const FONT = '"Basira Naskh", "Noto Naskh Arabic", Tahoma, sans-serif';

const COLORS = {
  background: "#fffdfa",
  sand: "#f6efe6",
  sandSoft: "#fbf7f1",
  border: "#e9dfd1",
  primary: "#397f98",
  primaryDeep: "#2f738c",
  primarySoft: "#e9f5f8",
  text: "#29424d",
  muted: "#697983",
  gold: "#c6aa82",
  black: "#111110",
};

const METRIC_DEFINITIONS = [
  ["total_sales", "إجمالي المبيعات"],
  ["total_orders", "إجمالي الطلبات"],
  ["average_order_value", "متوسط قيمة الطلب"],
  ["completion_rate", "معدل اكتمال الطلبات"],
  ["delayed_orders", "الطلبات المتأخرة"],
  ["pending_orders", "الطلبات المعلقة"],
];

const ORDER_STATUS_DEFINITIONS = [
  ["completed", "مكتملة", "#397f98"],
  ["pending", "معلقة", "#c6aa82"],
  ["processing", "قيد المعالجة", "#8e78b3"],
  ["delayed", "متأخرة", "#b44b43"],
  ["cancelled", "ملغاة", "#87939a"],
  ["returned", "مسترجعة", "#a47b58"],
  ["other", "أخرى", "#b6a7a0"],
];

function normalizeRecommendation(value) {
  if (typeof value === "string" && value.trim()) {
    return { title: value.trim(), description: "", priority: "" };
  }

  if (!isRecord(value)) return null;

  const title = String(value.title || value.description || "").trim();
  if (!title) return null;

  return {
    title,
    description:
      value.description && value.description !== title
        ? String(value.description).trim()
        : "",
    priority: hasDisplayValue(value.priority)
      ? formatPriority(value.priority)
      : "",
  };
}

function normalizeRecommendations(values) {
  const seen = new Set();

  return (Array.isArray(values) ? values : [])
    .map(normalizeRecommendation)
    .filter((recommendation) => {
      if (!recommendation) return false;

      const identity = recommendation.title.trim().toLocaleLowerCase();
      if (seen.has(identity)) return false;
      seen.add(identity);

      return true;
    });
}

function createMetrics(values) {
  if (!isRecord(values)) return [];

  const metrics = { ...values };

  if (
    !hasDisplayValue(metrics.completion_rate) &&
    typeof metrics.completed_orders === "number" &&
    typeof metrics.total_orders === "number" &&
    metrics.total_orders > 0
  ) {
    metrics.completion_rate =
      (metrics.completed_orders / metrics.total_orders) * 100;
  }

  return METRIC_DEFINITIONS.filter(([key]) =>
    hasDisplayValue(metrics[key]),
  ).map(([key, label]) => ({
    key,
    label,
    value: formatStructuredValue(metrics[key], key),
  }));
}

function createFieldLines(value, depth = 0) {
  if (!isRecord(value) || depth > 3) return [];

  return Object.entries(value).flatMap(([key, field]) => {
    if (key === "title" || !hasDisplayValue(field)) return [];

    if (Array.isArray(field)) {
      return field.flatMap((item) => {
        if (isRecord(item)) {
          const heading = item.title ? [String(item.title)] : [];
          return [...heading, ...createFieldLines(item, depth + 1)];
        }

        return hasDisplayValue(item)
          ? [displayLabel(key) + ": " + formatStructuredValue(item, key)]
          : [];
      });
    }

    if (isRecord(field)) return createFieldLines(field, depth + 1);

    return [displayLabel(key) + ": " + formatStructuredValue(field, key)];
  });
}

function dashboardSections(data) {
  return [
    ["ملخص الطلبات", "حالة الطلبات"],
    ["ملخص المبيعات", "أداء المبيعات"],
    ["ملخص المخزون", "حالة المخزون"],
  ].flatMap(([key, title]) => {
    const value = data[key];
    if (!isRecord(value) || !hasDisplayValue(value)) return [];

    return [
      {
        title,
        text: String(value["الملخص"] || ""),
        lines: Object.entries(value)
          .filter(
            ([field, fieldValue]) =>
              field !== "الملخص" && hasDisplayValue(fieldValue),
          )
          .map(([field, fieldValue]) => field + ": " + String(fieldValue)),
      },
    ];
  });
}

function messageSections(details) {
  return Object.entries(isRecord(details) ? details : {}).flatMap(
    ([key, value]) => {
      if (key === "metrics" || !hasDisplayValue(value)) return [];

      if (Array.isArray(value)) {
        if (!value.some((entry) => isRecord(entry))) {
          return [
            {
              title: displayLabel(key),
              text: "",
              lines: value
                .filter(hasDisplayValue)
                .map((entry) => formatStructuredValue(entry, key)),
            },
          ];
        }

        return value.flatMap((entry) => {
          if (!isRecord(entry)) return [];

          return [
            {
              title: String(entry.title || displayLabel(key)),
              text: "",
              lines: createFieldLines(entry),
            },
          ];
        });
      }

      if (isRecord(value)) {
        return [
          {
            title: String(value.title || displayLabel(key)),
            text: "",
            lines: createFieldLines(value),
          },
        ];
      }

      return [
        {
          title: displayLabel(key),
          text: formatStructuredValue(value, key),
          lines: [],
        },
      ];
    },
  );
}

function createOrderDistribution(counts) {
  if (!isRecord(counts)) return [];

  return ORDER_STATUS_DEFINITIONS.flatMap(([key, label, color]) => {
    const count = counts[key];
    return typeof count === "number" && count > 0
      ? [{ label, count, color }]
      : [];
  });
}

export function buildReportModel(result) {
  if (
    !isRecord(result) ||
    !["dashboard", "message"].includes(result.type) ||
    !isRecord(result.data)
  ) {
    throw new Error("لا توجد نتائج تحليل جاهزة للتصدير.");
  }

  if (result.type === "dashboard") {
    const data = result.data;
    const dashboard = isRecord(data.dashboard) ? data.dashboard : {};
    const recommendations = Array.isArray(dashboard.recommendations)
      ? dashboard.recommendations
      : data["أهم التوصيات"];

    return {
      title: String(data["العنوان"] || "تقرير أداء المتجر"),
      summary: String(
        data["الملخص التنفيذي"] ||
          "قراءة مركزة لمؤشرات المتجر والنتائج المستندة إلى بياناته.",
      ),
      metrics: createMetrics(dashboard.metrics),
      sections: dashboardSections(data),
      recommendations: normalizeRecommendations(recommendations),
      orderDistribution: createOrderDistribution(
        dashboard.order_status_counts,
      ),
    };
  }

  const data = normalizeMessageResponse(result);
  const metrics = isRecord(data.details.metrics)
    ? data.details.metrics
    : result.data.metrics;

  return {
    title: data.title,
    summary: data.summary,
    metrics: createMetrics(metrics),
    sections: messageSections(data.details),
    recommendations: normalizeRecommendations(data.recommendations),
    orderDistribution: [],
  };
}

function setFont(context, size, weight = 400) {
  context.font = weight + " " + size + "px " + FONT;
  context.direction = "rtl";
  context.textAlign = "right";
  context.textBaseline = "top";
}

function roundedRectangle(context, x, y, width, height, radius) {
  context.beginPath();
  context.moveTo(x + radius, y);
  context.lineTo(x + width - radius, y);
  context.quadraticCurveTo(x + width, y, x + width, y + radius);
  context.lineTo(x + width, y + height - radius);
  context.quadraticCurveTo(
    x + width,
    y + height,
    x + width - radius,
    y + height,
  );
  context.lineTo(x + radius, y + height);
  context.quadraticCurveTo(x, y + height, x, y + height - radius);
  context.lineTo(x, y + radius);
  context.quadraticCurveTo(x, y, x + radius, y);
  context.closePath();
}

function fillRounded(context, x, y, width, height, radius, color, border) {
  roundedRectangle(context, x, y, width, height, radius);
  context.fillStyle = color;
  context.fill();

  if (border) {
    context.strokeStyle = border;
    context.lineWidth = 1.5;
    context.stroke();
  }
}

function wrapText(context, value, maxWidth) {
  const paragraphs = String(value || "")
    .replace(/\r/g, "")
    .split("\n");
  const lines = [];

  for (const paragraph of paragraphs) {
    const words = paragraph.trim().split(/\s+/).filter(Boolean);
    let current = "";

    for (const rawWord of words) {
      let pieces = [rawWord];

      if (context.measureText(rawWord).width > maxWidth) {
        pieces = [];
        let piece = "";

        for (const character of Array.from(rawWord)) {
          const next = piece + character;
          if (piece && context.measureText(next).width > maxWidth) {
            pieces.push(piece);
            piece = character;
          } else {
            piece = next;
          }
        }

        if (piece) pieces.push(piece);
      }

      for (const word of pieces) {
        const next = current ? current + " " + word : word;

        if (current && context.measureText(next).width > maxWidth) {
          lines.push(current);
          current = word;
        } else {
          current = next;
        }
      }
    }

    if (current) lines.push(current);
  }

  return lines;
}

function drawBrandMark(context, x, y, scale = 1) {
  context.save();
  context.translate(x, y);
  context.scale(scale, scale);
  context.beginPath();
  context.moveTo(13, 34);
  context.bezierCurveTo(13, 59, 29, 70, 62, 70);
  context.bezierCurveTo(91, 70, 108, 60, 108, 41);
  context.bezierCurveTo(108, 27, 112, 16, 120, 10);
  context.strokeStyle = COLORS.black;
  context.lineWidth = 8;
  context.lineCap = "round";
  context.lineJoin = "round";
  context.stroke();

  context.beginPath();
  context.arc(63, 91, 7.2, 0, Math.PI * 2);
  context.fillStyle = COLORS.gold;
  context.fill();
  context.restore();
}

function createPainter(ownerDocument, model, date) {
  const pages = [];
  const formattedDate = new Intl.DateTimeFormat("ar-SA-u-ca-gregory", {
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(date);
  let context;
  let cursor = 0;

  function addPage() {
    const canvas = ownerDocument.createElement("canvas");
    canvas.width = PAGE_WIDTH;
    canvas.height = PAGE_HEIGHT;
    context = canvas.getContext("2d");

    if (!context) throw new Error("تعذر تجهيز صفحات التقرير.");

    pages.push({ canvas, context });
    const first = pages.length === 1;

    context.fillStyle = COLORS.background;
    context.fillRect(0, 0, PAGE_WIDTH, PAGE_HEIGHT);
    context.fillStyle = COLORS.sandSoft;
    context.fillRect(0, 0, PAGE_WIDTH, first ? 332 : 206);

    drawBrandMark(context, CONTENT_RIGHT - 105, 61, 0.78);
    setFont(context, 42, 700);
    context.fillStyle = COLORS.black;
    context.fillText(BRAND_NAME, CONTENT_RIGHT - 132, 86);

    setFont(context, 22);
    context.fillStyle = COLORS.muted;
    context.fillText(BRAND_TAGLINE, CONTENT_RIGHT - 132, 137);

    fillRounded(context, MARGIN, 81, 302, 67, 19, COLORS.background);
    setFont(context, 23);
    context.fillStyle = COLORS.primaryDeep;
    context.fillText(formattedDate, MARGIN + 280, 101);

    if (first) {
      setFont(context, 24);
      context.fillStyle = COLORS.primary;
      context.fillText("تقرير تحليلي", CONTENT_RIGHT, 206);

      setFont(context, 55, 700);
      context.fillStyle = COLORS.text;
      context.fillText(model.title, CONTENT_RIGHT, 247, CONTENT_WIDTH);
    }

    cursor = first ? 369 : 241;
  }

  function ensureSpace(height) {
    if (cursor + height > CONTENT_BOTTOM) addPage();
  }

  function heading(title) {
    ensureSpace(94);
    setFont(context, 35, 700);
    context.fillStyle = COLORS.text;
    context.fillText(title, CONTENT_RIGHT, cursor);

    context.fillStyle = COLORS.gold;
    context.fillRect(CONTENT_RIGHT - 52, cursor + 56, 52, 4);
    cursor += 85;
  }

  function summary(text) {
    if (!text) return;

    setFont(context, 29);
    const lines = wrapText(context, text, CONTENT_WIDTH - 76);
    const height = Math.max(120, lines.length * 47 + 53);
    ensureSpace(height + 29);

    fillRounded(
      context,
      MARGIN,
      cursor,
      CONTENT_WIDTH,
      height,
      25,
      COLORS.primarySoft,
    );
    setFont(context, 29);
    context.fillStyle = COLORS.text;
    lines.forEach((line, index) => {
      context.fillText(line, CONTENT_RIGHT - 38, cursor + 32 + index * 47);
    });

    cursor += height + 35;
  }

  function metrics(items) {
    if (!items.length) return;

    heading("المؤشرات الرئيسية");

    const gap = 19;
    const columns = 3;
    const width = (CONTENT_WIDTH - gap * (columns - 1)) / columns;
    const height = 147;

    for (let start = 0; start < items.length; start += columns) {
      ensureSpace(height + 20);

      items.slice(start, start + columns).forEach((metric, index) => {
        const x = CONTENT_RIGHT - width - index * (width + gap);

        fillRounded(
          context,
          x,
          cursor,
          width,
          height,
          22,
          COLORS.background,
          COLORS.border,
        );
        setFont(context, 22);
        context.fillStyle = COLORS.muted;
        context.fillText(metric.label, x + width - 19, cursor + 25);

        setFont(context, 33, 700);
        context.fillStyle = COLORS.primaryDeep;
        context.fillText(metric.value, x + width - 19, cursor + 78, width - 38);
      });

      cursor += height + gap;
    }

    cursor += 17;
  }

  function orderDistribution(items) {
    if (!items.length) return;

    const height = 56 + items.length * 61;
    ensureSpace(height + 107);
    heading("توزيع حالات الطلبات");

    fillRounded(
      context,
      MARGIN,
      cursor,
      CONTENT_WIDTH,
      height,
      24,
      COLORS.background,
      COLORS.border,
    );

    const largest = Math.max(...items.map((item) => item.count), 1);
    const barLeft = MARGIN + 120;
    const barWidth = CONTENT_WIDTH - 336;

    items.forEach((item, index) => {
      const top = cursor + 23 + index * 61;
      setFont(context, 23);
      context.fillStyle = COLORS.text;
      context.fillText(item.label, CONTENT_RIGHT - 24, top);

      fillRounded(context, barLeft, top + 7, barWidth, 15, 8, COLORS.sand);
      const filled = Math.max(15, (item.count / largest) * barWidth);
      fillRounded(
        context,
        barLeft + barWidth - filled,
        top + 7,
        filled,
        15,
        8,
        item.color,
      );

      setFont(context, 23, 700);
      context.fillStyle = COLORS.primaryDeep;
      context.fillText(String(item.count), MARGIN + 87, top);
    });

    cursor += height + 36;
  }

  function informationCard(section) {
    setFont(context, 25);
    const paragraphs = [section.text, ...section.lines].filter(Boolean);
    const lines = paragraphs.flatMap((paragraph) =>
      wrapText(context, paragraph, CONTENT_WIDTH - 84),
    );
    let remaining = lines.length ? lines : ["—"];
    let first = true;

    while (remaining.length) {
      if (CONTENT_BOTTOM - cursor < 157) addPage();

      const maximum = Math.max(
        1,
        Math.floor((CONTENT_BOTTOM - cursor - 99) / 41),
      );
      const visible = remaining.slice(0, maximum);
      const height = visible.length * 41 + 101;

      fillRounded(
        context,
        MARGIN,
        cursor,
        CONTENT_WIDTH,
        height,
        23,
        COLORS.background,
        COLORS.border,
      );
      setFont(context, 29, 700);
      context.fillStyle = COLORS.primaryDeep;
      context.fillText(
        first ? section.title : section.title + " — متابعة",
        CONTENT_RIGHT - 34,
        cursor + 21,
      );

      setFont(context, 25);
      context.fillStyle = COLORS.text;
      visible.forEach((line, index) => {
        context.fillText(line, CONTENT_RIGHT - 37, cursor + 71 + index * 41);
      });

      cursor += height + 19;
      remaining = remaining.slice(visible.length);
      first = false;
      if (remaining.length) addPage();
    }
  }

  function sections(items) {
    if (!items.length) return;

    heading("نتائج التحليل");
    items.forEach(informationCard);
    cursor += 13;
  }

  function recommendations(items) {
    if (!items.length) return;

    heading("التوصيات المقترحة");

    items.forEach((recommendation, index) => {
      setFont(context, 27, 700);
      const titleLines = wrapText(
        context,
        recommendation.title,
        CONTENT_WIDTH - 168,
      );

      setFont(context, 24);
      const descriptionLines = recommendation.description
        ? wrapText(context, recommendation.description, CONTENT_WIDTH - 168)
        : [];
      const height =
        50 +
        titleLines.length * 40 +
        descriptionLines.length * 38 +
        (recommendation.priority ? 44 : 0);

      ensureSpace(height + 20);

      fillRounded(
        context,
        MARGIN,
        cursor,
        CONTENT_WIDTH,
        height,
        23,
        COLORS.sandSoft,
      );

      fillRounded(
        context,
        CONTENT_RIGHT - 74,
        cursor + 21,
        46,
        46,
        15,
        COLORS.primarySoft,
      );
      setFont(context, 25, 700);
      context.fillStyle = COLORS.primaryDeep;
      context.fillText(String(index + 1), CONTENT_RIGHT - 46, cursor + 30);

      setFont(context, 27, 700);
      context.fillStyle = COLORS.text;
      titleLines.forEach((line, lineIndex) => {
        context.fillText(
          line,
          CONTENT_RIGHT - 98,
          cursor + 23 + lineIndex * 40,
        );
      });

      let top = cursor + 27 + titleLines.length * 40;
      setFont(context, 24);
      context.fillStyle = COLORS.muted;
      descriptionLines.forEach((line, lineIndex) => {
        context.fillText(line, CONTENT_RIGHT - 98, top + lineIndex * 38);
      });
      top += descriptionLines.length * 38;

      if (recommendation.priority) {
        setFont(context, 22, 700);
        context.fillStyle = COLORS.primary;
        context.fillText(
          "الأولوية: " + recommendation.priority,
          CONTENT_RIGHT - 98,
          top + 7,
        );
      }

      cursor += height + 17;
    });
  }

  function finish() {
    pages.forEach((page, index) => {
      const pageContext = page.context;
      pageContext.strokeStyle = COLORS.border;
      pageContext.lineWidth = 1;
      pageContext.beginPath();
      pageContext.moveTo(MARGIN, PAGE_HEIGHT - 105);
      pageContext.lineTo(CONTENT_RIGHT, PAGE_HEIGHT - 105);
      pageContext.stroke();

      setFont(pageContext, 21);
      pageContext.fillStyle = COLORS.muted;
      pageContext.fillText(BRAND_NAME + " · " + BRAND_TAGLINE, CONTENT_RIGHT, PAGE_HEIGHT - 82);
      pageContext.fillText(
        "صفحة " + (index + 1) + " من " + pages.length,
        MARGIN + 154,
        PAGE_HEIGHT - 82,
      );
    });

    return pages.map(({ canvas }) => ({
      width: canvas.width,
      height: canvas.height,
      image: canvas.toDataURL("image/jpeg", 0.9),
    }));
  }

  addPage();

  return {
    summary,
    metrics,
    orderDistribution,
    sections,
    recommendations,
    finish,
  };
}

function decodeJpeg(dataUrl) {
  const prefix = "data:image/jpeg;base64,";
  if (!String(dataUrl).startsWith(prefix)) {
    throw new Error("تعذر تجهيز صور التقرير.");
  }

  const binary = globalThis.atob(String(dataUrl).slice(prefix.length));
  return Uint8Array.from(binary, (character) => character.charCodeAt(0));
}

function createPdfDocument(pages) {
  const encoder = new TextEncoder();
  const chunks = [];
  const offsets = [0];
  let length = 0;

  function append(value) {
    const chunk = typeof value === "string" ? encoder.encode(value) : value;
    chunks.push(chunk);
    length += chunk.byteLength;
  }

  function addObject(number, content, image) {
    offsets[number] = length;
    append(number + " 0 obj\n" + content);

    if (image) {
      append("\nstream\n");
      append(image);
      append("\nendstream");
    }

    append("\nendobj\n");
  }

  append("%PDF-1.4\n%âãÏÓ\n");
  addObject(1, "<< /Type /Catalog /Pages 2 0 R >>");

  const references = pages.map((_, index) => 3 + index * 3 + " 0 R");
  addObject(
    2,
    "<< /Type /Pages /Count " +
      pages.length +
      " /Kids [" +
      references.join(" ") +
      "] >>",
  );

  pages.forEach((page, index) => {
    const pageNumber = 3 + index * 3;
    const imageNumber = pageNumber + 1;
    const contentNumber = pageNumber + 2;
    const image = decodeJpeg(page.image);

    addObject(
      pageNumber,
      "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 " +
        PDF_PAGE_WIDTH +
        " " +
        PDF_PAGE_HEIGHT +
        "] /Resources << /XObject << /Im1 " +
        imageNumber +
        " 0 R >> >> /Contents " +
        contentNumber +
        " 0 R >>",
    );

    addObject(
      imageNumber,
      "<< /Type /XObject /Subtype /Image /Width " +
        page.width +
        " /Height " +
        page.height +
        " /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length " +
        image.byteLength +
        " >>",
      image,
    );

    const stream =
      "q\n" +
      PDF_PAGE_WIDTH +
      " 0 0 " +
      PDF_PAGE_HEIGHT +
      " 0 0 cm\n/Im1 Do\nQ\n";
    addObject(
      contentNumber,
      "<< /Length " + encoder.encode(stream).byteLength + " >>\nstream\n" +
        stream +
        "endstream",
    );
  });

  const crossReference = length;
  append("xref\n0 " + offsets.length + "\n");
  append("0000000000 65535 f \n");

  for (let index = 1; index < offsets.length; index += 1) {
    append(String(offsets[index]).padStart(10, "0") + " 00000 n \n");
  }

  append(
    "trailer\n<< /Size " +
      offsets.length +
      " /Root 1 0 R >>\nstartxref\n" +
      crossReference +
      "\n%%EOF\n",
  );

  return new Blob(chunks, { type: "application/pdf" });
}

export async function createReportPdf(result, options = {}) {
  const model = buildReportModel(result);
  const ownerDocument = options.document || globalThis.document;

  if (!ownerDocument?.createElement) {
    throw new Error("تعذر تجهيز التقرير على هذا المتصفح.");
  }

  if (ownerDocument.fonts?.ready) await ownerDocument.fonts.ready;

  if (ownerDocument.fonts?.load) {
    await Promise.all([
      ownerDocument.fonts.load('400 28px "Basira Naskh"'),
      ownerDocument.fonts.load('700 40px "Basira Naskh"'),
    ]);
  }

  const date = options.date instanceof Date ? options.date : new Date();
  const painter = createPainter(ownerDocument, model, date);

  painter.summary(model.summary);
  painter.metrics(model.metrics);
  painter.orderDistribution(model.orderDistribution);
  painter.sections(model.sections);
  painter.recommendations(model.recommendations);

  return createPdfDocument(painter.finish());
}

export async function downloadReportPdf(result, options = {}) {
  const ownerDocument = options.document || globalThis.document;
  const report = await createReportPdf(result, {
    ...options,
    document: ownerDocument,
  });
  const objectUrl = URL.createObjectURL(report);
  const link = ownerDocument.createElement("a");
  const today = new Date().toISOString().slice(0, 10);

  link.href = objectUrl;
  link.download = "تقرير-بصيرة-" + today + ".pdf";
  link.style.display = "none";
  ownerDocument.body.appendChild(link);
  link.click();
  link.remove();

  setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
}
