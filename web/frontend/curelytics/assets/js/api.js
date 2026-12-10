(function () {
  const API_BASE_URL =
    "https://refocus-occupancy-clubbing.ngrok-free.dev";

  const DEFAULT_TIMEOUT_MS = 60000;   // طلبات الداتابيز العادية
  const RAG_TIMEOUT_MS = 100000;      // Flask بيستنى RAG لحد 90 ثانية
  const DASHBOARD_CACHE_MS = 60000;   // نفس بيانات الداشبورد ما تتجبش أكتر من مرة في الدقيقة

  async function apiRequest(endpoint, options) {
    options = options || {};

    const headers = Object.assign(
      {
        "ngrok-skip-browser-warning": "true"
      },
      options.headers || {}
    );

    const controller = new AbortController();
    const timeoutMs = options.timeoutMs || DEFAULT_TIMEOUT_MS;
    const timer = setTimeout(function () {
      controller.abort();
    }, timeoutMs);

    let response;

    try {
      response = await fetch(API_BASE_URL + endpoint, {
        method: options.method || "GET",
        headers: headers,
        body: options.body,
        signal: controller.signal
      });
    } catch (err) {
      if (err && err.name === "AbortError") {
        throw new Error("The request timed out. Please try again.");
      }
      throw err;
    } finally {
      clearTimeout(timer);
    }

    const contentType = response.headers.get("content-type") || "";
    let data;

    if (contentType.indexOf("application/json") !== -1) {
      data = await response.json();
    } else {
      data = await response.text();
    }

    if (!response.ok) {
      const err = new Error(
        typeof data === "object"
          ? (data.error || data.message || "API request failed")
          : data || "API request failed"
      );
      err.status = response.status; // الصفحات بتعتمد عليه (مثلًا error.status === 404)
      throw err;
    }

    return data;
  }

  // /api/dashboard تقيل (8 استعلامات SQL) والصفحات بتناديه أكتر من مرة،
  // فبنخزّن الـ promise دقيقة واحدة.
  let dashboardCache = null;

  function getDashboard() {
    const now = Date.now();

    if (dashboardCache && now - dashboardCache.time < DASHBOARD_CACHE_MS) {
      return dashboardCache.promise;
    }

    const promise = apiRequest("/api/dashboard");
    dashboardCache = { time: now, promise: promise };

    promise.catch(function () {
      if (dashboardCache && dashboardCache.promise === promise) {
        dashboardCache = null;
      }
    });

    return promise;
  }

  function getDrugArray(response) {
    if (Array.isArray(response)) return response;
    if (Array.isArray(response.data)) return response.data;
    if (Array.isArray(response.drugs)) return response.drugs;
    return [];
  }

  function normalizeDrug(drug) {
    return {
      name:
        drug.name ||
        drug.drug_name ||
        drug.ingredient_name ||
        "Unknown",

      category:
        drug.drug_class_name ||
        drug.drug_class ||
        drug.category ||
        "Unknown",

      reports: Number(
        drug.total_reports ||
        drug.reports_count ||
        drug.report_count ||
        drug.reports ||
        0
      )
    };
  }

  function normalizeReaction(item) {
    return {
      name: item.reaction || item.name || "Unknown",
      reports: Number(item.total_reports || item.reports || 0)
    };
  }

  function capitalize(text) {
    text = String(text || "");
    return text.charAt(0).toUpperCase() + text.slice(1);
  }

  window.CurelyticsAPI = {
    baseUrl: API_BASE_URL,
    isDemo: false,

    // ==========================================
    // GENERAL
    // ==========================================

    async health() {
      return await apiRequest("/");
    },

    // ==========================================
    // DASHBOARD
    // ==========================================

    async dashboardSummary() {
      const data = await getDashboard();
      const kpis = data.kpis || {};

      return {
        total_ingredients: Number(kpis.total_drugs || 0),
        total_reports: Number(kpis.total_reports || 0),
        total_signals: Number(kpis.serious_reports || 0),
        total_effects: Number(kpis.total_reactions || 0)
      };
    },

    async trends(months) {
      months = months || 12;

      const data = await getDashboard();
      const trend = data.monthly_trend || [];

      return trend.slice(-months).map(function (item) {
        return {
          month: item.month_label || item.month || "Unknown",
          reports: Number(item.total_reports || 0)
        };
      });
    },

    // أعلى 10 أدوية بعدد التقارير الحقيقي (من top_drugs في الداشبورد).
    // قبل كده كانت بتاخد أول أدوية من /api/drugs اللي مفيهاش عدد تقارير،
    // فكل الأرقام كانت 0.
    async topIngredients() {
      const data = await getDashboard();

      return (data.top_drugs || []).map(normalizeDrug);
    },

    async signals() {
      // لسه مفيش endpoint للـ signals في Flask
      return [];
    },

    // ==========================================
    // INGREDIENTS
    // ==========================================

    async searchIngredients(query) {
      query = query || "";

      let response;

      if (query.trim()) {
        response = await apiRequest(
          "/api/drugs/search?name=" + encodeURIComponent(query.trim())
        );
      } else {
        response = await apiRequest("/api/drugs");
      }

      return getDrugArray(response).map(normalizeDrug);
    },

    async ingredientProfile(name) {
      const query = String(name || "").trim();
      const drugs = await this.searchIngredients(query);

      if (!drugs.length) {
        const notFound = new Error("Ingredient not found");
        notFound.status = 404;
        throw notFound;
      }

      // لو فيه اسم مطابق تمامًا نفضّله، وإلا أول نتيجة
      const lower = query.toLowerCase();
      const drug =
        drugs.find(function (item) {
          return item.name.toLowerCase() === lower;
        }) || drugs[0];

      const profile = await apiRequest(
        "/api/drug/" + encodeURIComponent(drug.name)
      );

      return {
        name: profile.name || drug.name,
        category: profile.category || drug.category,
        description: profile.description || "",
        effects: (profile.effects || []).map(normalizeReaction)
      };
    },

    // ==========================================
    // ANALYTICS
    // ==========================================

    async analytics() {
      const dashboard = await getDashboard();
      const kpis = dashboard.kpis || {};

      return {
        total_reports: Number(kpis.total_reports || 0),
        total_ingredients: Number(kpis.total_drugs || 0),
        total_signals: Number(kpis.serious_reports || 0),
        total_effects: Number(kpis.total_reactions || 0),

        trend: (dashboard.monthly_trend || []).map(function (item) {
          return {
            month: item.month_label || item.month || "Unknown",
            reports: Number(item.total_reports || 0)
          };
        }),

        risk_distribution: [
          {
            risk: "Serious",
            count: Number(kpis.serious_reports || 0)
          },
          {
            risk: "Non Serious",
            count: Number(kpis.non_serious_reports || 0)
          }
        ],

        ingredients: (dashboard.top_drugs || []).map(normalizeDrug),

        effects: (dashboard.top_reactions || []).map(normalizeReaction)
      };
    },

    // ==========================================
    // ML PREDICTION
    // ==========================================

    async latestPrediction(ingredient) {
      const result = await apiRequest("/api/predict", {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          age_years: 55,
          sex: "F",
          drug_name: ingredient,
          reactions: ["Headache"]
        })
      });

      // severe_probability بيرجع من 0 لـ 1 (مثلًا 0.8526)،
      // والواجهة بتعرض score/100 وبتستخدمه كنسبة للـ progress bar
      const probability = Number(result.severe_probability);
      const percent = isFinite(probability)
        ? Math.round(probability * 1000) / 10
        : 0;

      const threshold = Number(result.threshold);
      const hasUnseen =
        result.unseen_values &&
        typeof result.unseen_values === "object" &&
        Object.keys(result.unseen_values).length > 0;

      let explanation =
        "Estimated probability of a serious outcome for a typical report " +
        "(female, 55 years, headache) involving this ingredient.";

      if (isFinite(threshold)) {
        explanation += " Decision threshold: " + Math.round(threshold * 100) + "%.";
      }

      if (hasUnseen) {
        explanation +=
          " Some input values were not seen during training, so this result is less reliable.";
      }

      return {
        score: percent,
        risk_category: capitalize(result.risk_tier || "unknown"),
        predicted_severe: result.predicted_severe,
        explanation: explanation,
        model_name: "Severity Model",
        model_version: "v1"
      };
    },

    // ==========================================
    // RAG
    // ==========================================

    async ragHealth() {
      return await apiRequest("/api/rag/health");
    },

    async ask(question) {
      if (!question || !question.trim()) {
        throw new Error("Please enter a question.");
      }

      return await apiRequest("/api/chat", {
        method: "POST",
        timeoutMs: RAG_TIMEOUT_MS,
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          question: question.trim()
        })
      });
    }
  };

  console.log("Curelytics API initialized successfully.");
})();