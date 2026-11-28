(function () {
  "use strict";

  const VALIDATION_RULES = {
    "displayName": {"min": 2, "max": 60, "pattern": "^[^<>]{2,60}$"},
    "workspace": {"min": 3, "max": 64, "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]{2,63}$"},
    "email": {"min": 6, "max": 120, "pattern": "^[^@\\s]+@[^@\\s]+\\.[A-Za-z]{2,}$"}
  };

  const I18N = {
    "en": {
      "pageTitle": "LogicDrum Connect — Local Concept Demo",
      "brandTagline": "Secure team communication concept",
      "eyebrow": "RELEASE-FIVE-20261128 · PROJECT 5",
      "heroTitle": "A local-first communication workspace concept",
      "heroLede": "Explore the interface, validation and privacy posture of a self-hosted team communication product without contacting any service.",
      "identityNote": "Concept identity uses text and colour only. No official logo asset is included or claimed.",
      "connectTitle": "Mock connection",
      "connectIntro": "Enter sample details only. Nothing is transmitted; the result is generated in this browser.",
      "labelName": "Display name",
      "phName": "e.g. Demo User",
      "labelWorkspace": "Workspace label",
      "phWorkspace": "demo-workspace",
      "labelEmail": "Demo email",
      "phEmail": "demo@example.com",
      "labelConsent": "I understand this is a local simulation and will use sample data only.",
      "connectButton": "Connect to simulation",
      "resultTitle": "Local simulation ready",
      "resultSessionLabel": "Session ID",
      "resultWorkspaceLabel": "Workspace",
      "resultEmailLabel": "Email (masked)",
      "resultStatusLabel": "Status",
      "resultStatusValue": "Connected to local simulation only",
      "resultNote": "This identifier is a deterministic local demo value. No account was created.",
      "privacyTitle": "Privacy notice",
      "privacyBody": "Privacy notice: This is a local demo. Nothing is sent, stored on a server, or shared. Use sample data only. Do not enter real credentials, customer data, or production URLs.",
      "privacyPoint1": "No network requests are made by this page.",
      "privacyPoint2": "Values stay in browser memory only and disappear on refresh.",
      "privacyPoint3": "The displayed session ID is generated locally from your sample input.",
      "featuresTitle": "Planned feature set",
      "feature1": "Local-only mock connection with explicit input validation.",
      "feature2": "Arabic RTL and English LTR interface toggle.",
      "feature3": "Privacy-first sample-data notice on the connection screen.",
      "feature4": "Direct and group messaging concept for team use.",
      "feature5": "File-sharing and search concepts with content-free audit preview.",
      "feature6": "Admin and role concepts for workspace isolation.",
      "featuresNote": "Calls and meetings are deferred until licence, asset and permission checks are complete.",
      "footerNote": "Local demo only · No live URL · No data leaves this page",
      "errRequired": "This field is required.",
      "errLength": "Length is outside the allowed range.",
      "errPattern": "Format is not valid. Use simple sample data.",
      "errConsent": "Please acknowledge the privacy notice to continue."
    },
    "ar": {
      "pageTitle": "LogicDrum Connect — عرض مفاهيمي محلي",
      "brandTagline": "مفهوم اتصالات آمن للفرق",
      "eyebrow": "RELEASE-FIVE-20261128 · المشروع ٥",
      "heroTitle": "مساحة اتصال مفاهيمية تعمل محليًا أولًا",
      "heroLede": "استكشف الواجهة والتحقق وإشعار الخصوصية لمفهوم منتج اتصالات مستضاف ذاتيًا دون الاتصال بأي خدمة.",
      "identityNote": "الهوية المفاهيمية تستخدم النص واللون فقط. لا توجد أي أصول شعار رسمية مضمّنة أو مُدعى امتلاكها.",
      "connectTitle": "اتصال تجريبي",
      "connectIntro": "أدخل بيانات تجريبية فقط. لا يُرسل أي شيء؛ تُنشأ النتيجة داخل هذا المتصفح.",
      "labelName": "الاسم المعروض",
      "phName": "مثال: مستخدم تجريبي",
      "labelWorkspace": "معرّف مساحة العمل",
      "phWorkspace": "demo-workspace",
      "labelEmail": "بريد تجريبي",
      "phEmail": "demo@example.com",
      "labelConsent": "أفهم أن هذا محاكاة محلية وسأستخدم بيانات تجريبية فقط.",
      "connectButton": "الاتصال بالمحاكاة",
      "resultTitle": "المحاكاة المحلية جاهزة",
      "resultSessionLabel": "معرّف الجلسة",
      "resultWorkspaceLabel": "مساحة العمل",
      "resultEmailLabel": "البريد (مقنّع)",
      "resultStatusLabel": "الحالة",
      "resultStatusValue": "متصل بالمحاكاة المحلية فقط",
      "resultNote": "هذا المعرّف قيمة تجريبية محلية قابلة للتنبؤ. لم يتم إنشاء أي حساب.",
      "privacyTitle": "إشعار الخصوصية",
      "privacyBody": "إشعار الخصوصية: هذا عرض تجريبي محلي. لا يُرسل أي شيء ولا يُخزّن على خادم ولا يُشارك. استخدم بيانات تجريبية فقط. لا تُدخل بيانات دخول حقيقية أو بيانات عملاء أو عناوين إنتاج.",
      "privacyPoint1": "لا تُجري هذه الصفحة أي طلبات شبكية.",
      "privacyPoint2": "تبقى القيم في ذاكرة المتصفح فقط وتختفي عند التحديث.",
      "privacyPoint3": "معرّف الجلسة المعروض يُنشأ محليًا من بياناتك التجريبية.",
      "featuresTitle": "مجموعة الميزات المخططة",
      "feature1": "اتصال تجريبي محلي مع تحقق صريح من المدخلات.",
      "feature2": "واجهة عربية باتجاه RTL وإنجليزية باتجاه LTR مع تبديل.",
      "feature3": "إشعار خصوصية يوضح استخدام البيانات التجريبية على شاشة الاتصال.",
      "feature4": "مفهوم محادثات فردية وجماعية للاستخدام الداخلي للفريق.",
      "feature5": "مفهوم مشاركة الملفات والبحث مع سجل تدقيق بلا محتوى.",
      "feature6": "مفهوم لوحة الإدارة والأدوار لعزل مساحات العمل.",
      "featuresNote": "المكالمات والاجتماعات مؤجلة حتى اكتمال التحقق من التراخيص والأصول والأذونات.",
      "footerNote": "عرض محلي فقط · لا يوجد رابط مباشر · لا تخرج أي بيانات من هذه الصفحة",
      "errRequired": "هذا الحقل مطلوب.",
      "errLength": "الطول خارج النطاق المسموح.",
      "errPattern": "الصيغة غير صحيحة. استخدم بيانات تجريبية بسيطة.",
      "errConsent": "يجب تأكيد إشعار الخصوصية للمتابعة."
    }
  };

  const FIELD_IDS = ["displayName", "workspace", "email"];
  const ERROR_MAP = {
    "required": "errRequired",
    "length": "errLength",
    "pattern": "errPattern",
    "consentRequired": "errConsent"
  };

  const state = { lang: "en", lastValues: null };

  function validateField(name, value) {
    const rule = VALIDATION_RULES[name];
    const text = String(value || "").trim();
    if (!text) return "required";
    if (text.length < rule.min || text.length > rule.max) return "length";
    if (!new RegExp(rule.pattern).test(text)) return "pattern";
    return "";
  }

  function validateConnection(values) {
    const errors = {};
    FIELD_IDS.forEach(function (name) {
      const code = validateField(name, values[name]);
      if (code) errors[name] = code;
    });
    if (!values.consent) errors.consent = "consentRequired";
    return { ok: Object.keys(errors).length === 0, errors: errors };
  }

  function makeSessionId(values) {
    const seed = String(values.workspace || "").trim().toLowerCase() + "|" +
                 String(values.email || "").trim().toLowerCase();
    let hash = 2166136261;
    for (let i = 0; i < seed.length; i += 1) {
      hash ^= seed.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    const hex = (hash >>> 0).toString(16).toUpperCase();
    return "LD-LOCAL-" + ("00000000" + hex).slice(-8);
  }

  function maskEmail(value) {
    const text = String(value || "").trim();
    const at = text.indexOf("@");
    if (at <= 0) return "***";
    return text.charAt(0) + "***" + text.slice(at);
  }

  function showErrors(errors, dict) {
    FIELD_IDS.concat(["consent"]).forEach(function (name) {
      const node = document.getElementById("err-" + name);
      const code = errors[name];
      node.textContent = code ? (dict[ERROR_MAP[code]] || dict.errPattern) : "";
    });
  }

  function renderResult(values, dict) {
    document.getElementById("result-session").textContent = makeSessionId(values);
    document.getElementById("result-workspace").textContent = String(values.workspace || "").trim();
    document.getElementById("result-email").textContent = maskEmail(values.email);
    document.getElementById("result-status").textContent = dict.resultStatusValue;
    document.getElementById("result").hidden = false;
  }

  function applyLanguage(lang) {
    const chosen = I18N[lang] ? lang : "en";
    const dict = I18N[chosen];
    state.lang = chosen;

    document.documentElement.lang = chosen;
    document.documentElement.dir = chosen === "ar" ? "rtl" : "ltr";

    document.querySelectorAll("[data-i18n]").forEach(function (node) {
      const key = node.getAttribute("data-i18n");
      if (dict[key]) node.textContent = dict[key];
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach(function (node) {
      const key = node.getAttribute("data-i18n-placeholder");
      if (dict[key]) node.placeholder = dict[key];
    });
    document.querySelectorAll("[data-lang]").forEach(function (button) {
      button.setAttribute("aria-pressed", String(button.getAttribute("data-lang") === chosen));
    });

    if (state.lastValues) renderResult(state.lastValues, dict);
  }

  function readValues() {
    return {
      displayName: document.getElementById("displayName").value,
      workspace: document.getElementById("workspace").value,
      email: document.getElementById("email").value,
      consent: document.getElementById("consent").checked
    };
  }

  function boot() {
    document.getElementById("connect-form").addEventListener("submit", function (event) {
      event.preventDefault();
      const values = readValues();
      const outcome = validateConnection(values);
      const dict = I18N[state.lang];

      showErrors(outcome.errors, dict);
      if (!outcome.ok) {
        document.getElementById("result").hidden = true;
        state.lastValues = null;
        return;
      }

      state.lastValues = values;
      renderResult(values, dict);
    });

    document.querySelectorAll("[data-lang]").forEach(function (button) {
      button.addEventListener("click", function () {
        applyLanguage(button.getAttribute("data-lang"));
      });
    });

    applyLanguage("en");
  }

  window.LogicDrumConnectDemo = {
    validateConnection: validateConnection,
    rules: VALIDATION_RULES,
    languages: Object.keys(I18N)
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
}());
