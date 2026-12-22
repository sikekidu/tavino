// Tavino verify-agent MVP free layer. Data from data.js (generated from KB CSV).
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(require("./data.js"));
  else root.VerifyLogic = factory(root.VERIFY_DATA);
})(typeof self !== "undefined" ? self : this, function (DATA) {
  // Synonym map (maintain here only): category id -> extra phrases buyers use.
  // data.js keywords come from the KB generator; these are hand-kept aliases.
  var SYNONYMS = {
    coffee_trailer: ["food truck", "coffee truck", "mobile coffee", "coffee trailer truck", "concession trailer", "food concession"],
    soft_serve_ice_cream_machine: ["gelato machine", "gelato", "ice cream maker", "icecream machine", "soft-serve", "frozen yogurt machine", "ice cream dispenser"],
    claw_machine: ["crane game", "claw crane", "prize claw", "toy crane machine", "grabber machine"],
    massage_chair: ["massage recliner", "shiatsu chair", "massage seat"],
    vending_machine: ["snack vending", "drink vending", "beverage vending", "automatic vending", "vending"],
    cotton_candy_vending: ["cotton candy", "candy floss", "fairy floss"],
    laser_rust_removal: ["laser rust remover", "rust laser", "laser derusting", "laser rust remover machine"],
    photo_booth_360: ["360 spinner", "spin booth", "360 video booth", "360 photo"],
    collectible_toys: ["plush toy", "plushie", "blind box", "designer toy", "collectible figure", "stuffed toy"],
    baby_stroller: ["pushchair", "baby buggy", "baby pram", "stroller pram"]
  };
  function normalize(text) {
    return " " + String(text || "").toLowerCase().replace(/[-_/]+/g, " ").replace(/\s+/g, " ") + " ";
  }
  function keywordsFor(c) {
    return c.keywords.concat(SYNONYMS[c.id] || []);
  }
  function matchCategory(text) {
    var t = normalize(text), best = null;
    DATA.categories.forEach(function (c) {
      keywordsFor(c).forEach(function (k) {
        var nk = normalize(k).trim();
        if (t.indexOf(nk) !== -1 && (!best || nk.length > best.kw.length)) best = { cat: c, kw: nk };
      });
    });
    return best ? best.cat : null;
  }
  // Phrases offered as input suggestions: category names + common aliases.
  function suggestions() {
    var out = [];
    DATA.categories.forEach(function (c) {
      out.push(c.name_en);
      (SYNONYMS[c.id] || []).slice(0, 3).forEach(function (s) { out.push(s); });
    });
    return out;
  }
  function dedupeClusters(list) {
    var seen = {}, out = [];
    (list || []).forEach(function (c) {
      var norm = String(c).replace(/市$/, "");
      if (norm && !seen[norm]) { seen[norm] = 1; out.push(norm); }
    });
    return out;
  }
  function yearsBand(y) {
    if (y == null || !(y > 0)) return null;
    var i = y <= 2 ? 0 : y <= 5 ? 1 : y <= 10 ? 2 : 3;
    return DATA.years_risk[i];
  }

  // Parse a one-line search query, Google-style:
  // "soft serve machine \u00a5800" / "ice cream machine factory 2 years" / "massage chair 2500 yuan"
  // Missing pieces stay missing (Hana spec 2026-12-22: never assume shop age;
  // say plainly what was not provided).
  function parseQuery(text) {
    var raw = String(text || "");
    var t = " " + raw.toLowerCase().replace(/,/g, "") + " ";
    var out = { text: raw, targetCny: null, shopYears: null, shopYearsAssumed: false,
      factoryClaimed: /\b(factory|manufacturer|manufacturing|direct from factory)\b/.test(t),
      traderClaimed: /\b(trader|trading company|distributor|wholesaler)\b/.test(t),
      region: null, badge: null };
    var REGIONS = ["guangzhou","foshan","yiwu","dongguan","yongkang","shantou","fuan","anji",
      "luoyang","tengzhou","pingxiang","linyi","shenzhen","ningbo","hangzhou","xiamen","quanzhou"];
    for (var ri = 0; ri < REGIONS.length; ri++)
      if (t.indexOf(" " + REGIONS[ri]) !== -1) { out.region = REGIONS[ri]; break; }
    var bm = t.match(/\b([1-5])\s*-?\s*star(\s*\+)?\s*(supplier)?\b/);
    if (bm) out.badge = bm[1] + "-star" + (bm[2] ? "+" : "") + " supplier (as you entered it)";
    var ym = t.match(/(\d+(?:\.\d+)?)\s*-?\s*(years?|yrs?)\b/);
    if (ym) { out.shopYears = parseFloat(ym[1]); t = t.replace(ym[0], " "); }
    var pm = t.match(/(?:\u00a5|rmb|cny|yuan)\s*(\d+(?:\.\d+)?)\s*(k)?/) ||
             t.match(/(\d+(?:\.\d+)?)\s*(k)?\s*(?:yuan|rmb|cny)\b/);
    if (pm) out.targetCny = parseFloat(pm[1]) * (pm[2] ? 1000 : 1);
    if (out.targetCny == null) {
      var nums = (t.match(/\d+(?:\.\d+)?/g) || []).map(parseFloat)
        .filter(function (n) { return n >= 10 && n !== 360; });
      if (nums.length) out.targetCny = Math.max.apply(null, nums);
    }
    return out;
  }
  // Entry gate (Hana dispatch 2026-12-22, Silva): a matched check requires
  // BOTH the quoted price and the shop age. Missing either = no result,
  // no quota consumed; the first screen must not be full of "not provided".
  function missingRequired(input) {
    input = input || {};
    var missing = [];
    if (!(input.targetCny > 0)) missing.push("price");
    if (!(input.shopYears > 0)) missing.push("shopYears");
    return missing;
  }
  // input: {text, targetCny, shopYears, factoryClaimed}
  function judge(input) {
    input = input || {};
    var cat = matchCategory(input.text);
    if (!cat) {
      // No sampled category: still give cross-category guidance from the KB.
      // No price band is invented, and (frontend/backend) no free check is consumed.
      var generic = [];
      var gband = yearsBand(input.shopYears);
      if (gband) generic.push("Shop age " + gband.band + ": across all our sampled categories, " +
        gband.bait_share_pct + "% of judged listings from shops this age were bait-priced (n=" + gband.n +
        "). Older shops bait far less (11+ years: " + DATA.years_risk[3].bait_share_pct + "% vs 1-2 years: " + DATA.years_risk[0].bait_share_pct + "%).");
      else generic.push("Shop age matters: across all our sampled categories, bait-priced share falls from " +
        DATA.years_risk[0].bait_share_pct + "% for 1-2 year shops to " + DATA.years_risk[3].bait_share_pct +
        "% for 11+ year shops. Ask how long the shop has been on the platform.");
      if (input.factoryClaimed) generic.push(
        "A \"factory\" claim is not proof: factory-claimed shops in our sample bait-priced " +
        DATA.factory_claim.factory_claimed.bait_share_pct + "% of judged listings, vs " +
        DATA.factory_claim.trader_claimed.bait_share_pct + "% for trader-claimed shops. Claimed is not verified.");
      else generic.push("Factory claims are not proof: factory-claimed shops in our sample bait-priced " +
        DATA.factory_claim.factory_claimed.bait_share_pct + "% of judged listings, vs " +
        DATA.factory_claim.trader_claimed.bait_share_pct + "% for trader-claimed shops.");
      generic.push("Certificates: a CE/FCC/UL claim in a listing is a claim, not verification. " +
        "Ask for the certificate number and check it against the issuing body before paying.");
      return { status: "no_match", category_id: null, warnings: generic,
        risk_level: "unknown",
        verdict: "We cannot judge this supplier's price yet — this category is not in our sampled data, and we will not invent a price band for it.",
        message: "We have not sampled this category yet, so there is no price band to show — and this check did not use one of your free checks. " +
          "The cross-category signals in this report still apply. Leave your email and we will tell you when this category is sampled, " +
          "or order the $79 deep check and we collect this supplier fresh, whatever the category." };
    }
    var out = { status: "matched", category: cat.name_en, category_id: cat.id, sampled_at: cat.sampled_at,
      listings: cat.listings, bait_share_pct: cat.bait_share_pct,
      credible_median_cny: cat.credible_median_cny, credible_n: cat.credible_n,
      credible_floor_cny: cat.credible_floor_cny, note: cat.note || null,
      top_clusters: cat.top_clusters ? dedupeClusters(cat.top_clusters) : null, moq1_share_pct: cat.moq1_share_pct || null,
      warnings: [] };
    var target = input.targetCny;
    if (target == null || !(target > 0)) {
      out.zone = "no_target";
      out.message = "No target price given — compare quotes against the credible median, not the cheapest listing.";
    } else if (cat.credible_floor_cny && target < cat.credible_floor_cny) {
      out.zone = "bait_zone";
      out.message = cat.bait_message || ("Your target sits below the credible floor (CNY " +
        cat.credible_floor_cny.toLocaleString() + "). Quotes near it are almost certainly bait: deposit, accessory, or lowest-SKU pricing.");
    } else if (target < cat.credible_median_cny * 0.6) {
      out.zone = "below_band";
      out.message = "Your target is well below the credible median. Possible only with a lower spec — get the exact configuration in writing before any deposit.";
    } else if (target <= cat.credible_median_cny * 1.4) {
      out.zone = "in_band";
      out.message = "Your target is inside the credible band. The remaining risk is supplier quality, not price realism.";
    } else {
      out.zone = "above_band";
      out.message = "Your target is above the credible median. You may be overpaying, or your spec is genuinely higher — a check can tell which.";
    }
    var band = yearsBand(input.shopYears);
    // Warnings dedup (buyer v5): age/factory/cert/n=1 already live in
    // Evidence + Red flags. Keep only the unique MOQ insight here.
    if (out.moq1_share_pct) out.warnings.push("MOQ: " + out.moq1_share_pct +
      "% of sampled listings in this category start at 1 piece — a high MOQ demand is a negotiation point, not a market rule.");
    // --- Hana spec 2026-12-22: verdict first, evidence pack for $9, stats as background ---
    var price = (target != null && target > 0) ? target : null;
    var yrs = (input.shopYears != null && input.shopYears > 0) ? input.shopYears : null;
    var score = 0, flags = [];
    if (out.zone === "bait_zone") { score += 3; flags.push("Quote is below the credible-price floor for this category (CNY " +
      (cat.credible_floor_cny ? cat.credible_floor_cny.toLocaleString() : "?") + ") — the classic deposit / accessory / lowest-SKU pattern."); }
    if (out.zone === "below_band") { score += 1; flags.push("Quote is well below the credible median — only plausible with a lower spec, in writing."); }
    var neutral_notes = [];
    if (out.zone === "above_band") neutral_notes.push("Quote sits above the credible median — half of all normal listings do, so this alone is not a red flag. It only means: confirm the configuration justifies it before deposit.");
    if (yrs != null && yrs <= 2) { score += 1; flags.push("Shop is only " + yrs + " year(s) on the platform — little track record to lose."); }
    if (yrs != null && yrs >= 11) score -= 1;
    if (input.factoryClaimed && out.zone === "bait_zone") { score += 1;
      flags.push("Claims to be a factory while quoting a bait-zone price — in our sample factory-claimed shops bait-priced more often than trader-claimed ones (" +
        DATA.factory_claim.factory_claimed.bait_share_pct + "% vs " + DATA.factory_claim.trader_claimed.bait_share_pct + "%). Claimed is not verified."); }
    else if (input.factoryClaimed) flags.push("Factory claim is unverified — claimed is not verified, whatever the price.");
    if (cat.credible_n === 1) flags.push("Our credible sample for this category is a single listing (n=1) — any price judgement here is provisional.");
    out.risk_level = (price == null && yrs == null && !input.factoryClaimed) ? "unknown"
      : score >= 3 ? "high" : score >= 1 ? "medium" : "low";
    var who = "This " + cat.name_en.replace(/s$/, "").toLowerCase() + " quote" +
      (price ? " of CNY " + price.toLocaleString() : "") +
      (yrs != null ? " from a " + yrs + "-year shop" : " (shop age not provided)") +
      (input.factoryClaimed ? " claiming to be a factory" : input.traderClaimed ? " (trader-claimed)" : "") +
      (input.region ? " in " + input.region : "");
    out.verdict = who + ": " + ({
      bait_zone: "do not pay a deposit at this price — it sits in the bait zone, not at a real unit price.",
      below_band: "possible only if the spec is genuinely lower — get the exact configuration in writing before any deposit.",
      in_band: "the price itself is realistic; the remaining risk is this supplier, not the number.",
      above_band: "before calling it expensive, confirm the configuration — a higher spec can justify this price; if the spec is standard, negotiate or compare before deposit.",
      no_target: "no quoted price given, so price realism cannot be judged yet — add the quote for a verdict on the number."
    }[out.zone] || out.message) +
      " Price judgement assumes like-for-like spec — sampled listings mix configurations, so compare the exact configuration, not just the number." +
      (input.spec ? " Your spec as entered: " + input.spec + "." : " Add your key spec (size/power/configuration) for a tighter read.");
    // price position vs credible distribution (percentiles when generated)
    var pos = null;
    if (price && cat.credible_p25_cny && cat.credible_p75_cny) {
      pos = price < cat.credible_p25_cny ? "below the 25th percentile of credible sampled prices"
        : price <= cat.credible_median_cny ? "between the 25th percentile and the median of credible sampled prices"
        : price <= cat.credible_p75_cny ? "between the median and the 75th percentile of credible sampled prices"
        : "above the 75th percentile of credible sampled prices";
      pos += " (p25 CNY " + cat.credible_p25_cny.toLocaleString() + " · median CNY " +
        cat.credible_median_cny.toLocaleString() + " · p75 CNY " + cat.credible_p75_cny.toLocaleString() +
        ", n=" + cat.credible_n + " credible of " + cat.listings + " sampled " + cat.sampled_at + ")";
    } else if (price && cat.credible_median_cny) {
      pos = Math.round(100 * price / cat.credible_median_cny) + "% of the credible median (CNY " +
        cat.credible_median_cny.toLocaleString() + ", n=" + cat.credible_n + ")" +
        (cat.credible_n === 1 ? " — n=1, provisional anchor only" : "");
    }
    out.price_position = pos;
    out.evidence = [
      { label: "Shop age", value: yrs != null ? yrs + " years (as you entered it)" : "not provided — we do not assume it; the $79 deep check collects it from the shop page",
        basis: band ? "Shops aged " + band.band + " bait-priced " + band.bait_share_pct + "% of judged listings in our sample (n=" + band.n + ")" + (band.band === DATA.years_risk[3].band ? " — the lowest of any age band (1-2 years: " + DATA.years_risk[0].bait_share_pct + "%)." : "; 11+ year shops: " + DATA.years_risk[3].bait_share_pct + "%.") : "Age-band bait shares in our sample: 1-2y " + DATA.years_risk[0].bait_share_pct + "% · 3-5y " + DATA.years_risk[1].bait_share_pct + "% · 6-10y " + DATA.years_risk[2].bait_share_pct + "% · 11+y " + DATA.years_risk[3].bait_share_pct + "%." },
      { label: "Shop badge", value: input.badge || "not provided — star-supplier badges are collected in the $79 deep check, not guessed here",
        basis: "Badge is a platform display claim, not verification." },
      { label: "Factory / trader claim", value: input.factoryClaimed ? "claims factory (unverified)" : input.traderClaimed ? "claims trader/distributor (unverified)" : "not provided",
        basis: "Factory-claimed shops bait-priced " + DATA.factory_claim.factory_claimed.bait_share_pct + "% of judged listings vs " + DATA.factory_claim.trader_claimed.bait_share_pct + "% for trader-claimed (n=" + DATA.factory_claim.factory_claimed.n + "/" + DATA.factory_claim.trader_claimed.n + "). Identity and business scope need cross-checking; claimed is not verified." },
      { label: "Quote position", value: (pos || "no quoted price provided") +
          (cat.credible_n < 20 ? " — Small sample size (n=" + cat.credible_n + "), price band is a rough reference only" : ""),
        basis: "Sampled asking prices, not transaction prices. Bait-priced share in this category: " + cat.bait_share_pct + "% of judged listings." },
      { label: "Region", value: input.region ? input.region + " (as you entered it)" : "not provided",
        basis: cat.top_clusters ? "Main sampled clusters for this category: " + dedupeClusters(cat.top_clusters).join(", ") + ". A shop far from the production cluster is not proof of anything, but worth one question." : "No cluster data for this category." },
      { label: "Trading activity (platform-displayed)", value: cat.free_fields && cat.free_fields.distribution_n ? "ask this shop for its 30-day distribution-buyer and dropship counts — platform-displayed, claimed is not verified" : "not collected for this category yet",
        basis: cat.free_fields && cat.free_fields.distribution_n ? "In our sampled listings for this category (n=" + cat.free_fields.distribution_n + " representative pages), " + cat.free_fields.buyers30_100plus_pct + "% showed 100+ distribution buyers in 30 days and " + cat.free_fields.dropship30_100plus_pct + "% showed 100+ dropship orders in 30 days; most showed \u201c100以内\u201d (under 100). A shop claiming big volume should be able to show these platform counters." : "No distribution counters sampled for this category." },
      { label: "Downstream refund rate (platform-displayed)", value: cat.free_fields && cat.free_fields.distribution_n ? "ask for the 30-day downstream quality-refund rate shown on the product page" : "not collected for this category yet",
        basis: cat.free_fields && cat.free_fields.distribution_n ? cat.free_fields.quality_refund_zero_pct + "% of sampled representative pages in this category showed 0.00% downstream quality-refund rate (median " + cat.free_fields.quality_refund_median_pct + "%). Displayed is not verified — a high rate, or refusal to show it, is a question to press." : "No refund-rate counters sampled for this category." },
      { label: "Chengxintong tenure band", value: "ask which Chengxintong tenure band the shop shows (1-2 / 2-5 / 5-10 / 10+ years)",
        basis: cat.free_fields && cat.free_fields.chengxintong_shops_n ? "Sampled shops in this category with a displayed band (n=" + cat.free_fields.chengxintong_shops_n + "): " + Object.keys(cat.free_fields.chengxintong_band_pct).map(function(k){return k+" "+cat.free_fields.chengxintong_band_pct[k]+"%";}).join(" \u00b7 ") + ". Tenure is a platform display claim, not verification of identity or quality." : "No Chengxintong band data sampled for this category." },
      { label: "Certificates", value: "any CE/FCC/UL claim in the listing is a claim, not verification",
        basis: (cat.cert_number_rows != null ? cat.cert_number_rows + " of " + cat.listings + " sampled listings in this category showed a certificate number. " : "") + "Ask for the number and check it against the issuing body." }
    ];
    out.neutral_notes = neutral_notes;
    out.red_flags = flags.length ? flags : ["No price/age/claim red flag from what you entered — that is not a clean bill of health; identity, certificates and spec still need checking."];
    out.five_questions = [
      "Is this price for the complete unit in the photo, at my quantity — what exactly is excluded?",
      "Send the exact configuration/spec sheet for this price, in writing.",
      "What is your business licence name, and does the payment account match it?",
      "Can you show a live factory/workshop video with today's date and my product name?",
      "What are the deposit terms, production time, and what happens if inspection fails?"
    ];
    var CATEGORY_QUESTIONS = {
      soft_serve_ice_cream_machine: ["Which compressor brand and refrigerant (R404A/R290) is in this price — and is it the export voltage for my country?",
        "Output per hour at what ambient temperature, and is the CE certificate for this exact model?"],
      massage_chair: ["Which mechanism (2D/3D/4D), track type (S/L/SL) and airbag count does this price include?",
        "Is wooden-crate packing included, and what is the packed volume/weight for freight?"],
      baby_stroller: ["What is the EN 1888 / ASTM F833 certificate number for this exact model — can I check it with the issuer?",
        "Frame material, folded size and net weight in writing — and does the price include the bassinet/car-seat adapters shown?"],
      claw_machine: ["Coin acceptor and bill validator for my currency included, or extra? Which claw/gantry brand?",
        "Is the prize-out rate adjustable, and does it comply with my local amusement-machine rules?"],
      vending_machine: ["Payment system included (coin/bill/card/QR) and for which currency/network?",
        "Cooling compressor brand, energy consumption, and telemetry/remote-stock app — included or subscription?"],
      coffee_trailer: ["What is included in this price: trailer only, or espresso machine, grinder, fridge, generator and water system too?",
        "Trailer dimensions, axle/brake spec and road-legal certification for my country?"],
      collectible_toys: ["Is this price per piece at my quantity, and is the design licensed or original — who owns the IP?",
        "Material, safety standard (EN71/ASTM F963) test report number for this exact item?"],
      laser_rust_removal: ["Laser source brand and real average power (not peak) — MOPA or Q-switched, and which cleaning head?",
        "Cooling type, safety class and what eye protection is included in this price?"],
      cotton_candy_vending: ["Payment system and currency included? Output pieces per hour and sugar type required?",
        "Food-contact materials and cleaning procedure — which certifications for my market?"],
      photo_booth_360: ["Platform diameter, load capacity and motor spec in this price — camera/lighting included or extra?",
        "Software/app for slow-motion video: included, subscription, or my own phone?"]
    };
    out.category_questions = CATEGORY_QUESTIONS[cat.id] || [];
    if (input.traderClaimed && !input.factoryClaimed) {
      out.five_questions[3] = "Can you show a live warehouse/showroom video with today's date and my product, and name the partner factory that makes it?";
      out.identity_note = "Trader-claimed: judge warehousing, QC and after-sales, not a workshop they may not have.";
    } else if (input.factoryClaimed) {
      out.identity_note = "Factory-claimed: judge the workshop itself — live video, licence scope and production capacity.";
    }
    out.evidence_to_request = [
      "Certificate numbers (CE/FCC/UL as claimed) — checkable against the issuing body",
      "Business licence photo — name must match the shop and payment account",
      (input.traderClaimed && !input.factoryClaimed
        ? "Warehouse/showroom video with date proof + partner factory name — or accept the supply chain stays unverified"
        : "Factory/workshop video with date proof — or accept that the factory claim stays unverified"),
      "Written spec sheet + packing list for the quoted price",
      "Sample order terms before any bulk deposit"
    ];
    out.background_note = "Background only: " + cat.listings + " listings sampled " + cat.sampled_at +
      ", bait-priced share " + cat.bait_share_pct + "% of judged listings, credible median CNY " +
      cat.credible_median_cny.toLocaleString() + " (n=" + cat.credible_n + ")" +
      (cat.note ? ". " + cat.note : ".") +
      ((cat.credible_n < 20 || (cat.trusted && cat.trusted.eligible_shops < 10))
        ? " Small sample size in this category (credible n=" + cat.credible_n + ") — treat the price band as a rough reference, not a precise market price."
        : "") +
      (cat.source && cat.source.indexOf("aggregate") === 0
        ? " This category was sampled in summary form only (no per-shop structured rows yet), so shop-level fields are collected fresh in the $79 deep check; detail sampling is queued after cooling."
        : "") + " Category statistics describe the market, not this shop.";
    // --- Silva 2026-12-22: customer buys a trustworthy supplier, not statistics.
    // Decision layer: can I pay a deposit, what next, what to negotiate.
    var trusted = cat.trusted || null;
    out.trusted_reference = trusted && trusted.top && trusted.top.length ? {
      eligible_shops: trusted.eligible_shops, top: trusted.top, scoring: trusted.scoring,
      note: "Score /100 = repeat-buyer rate 25 + shop age 20 + downstream refund rate 5 + star badge 15 + Chengxintong tenure 10 + price realism 10 + certificate number shown 15; missing fields score 0, never guessed. Anonymized profiles of the highest-scored sampled shops in this category (region, age, repeat-buyer rate, badge, credible price). No shop names or links are shown. The $79 deep check ($69 with your $10 credit) delivers a named shortlist matched to your spec, with identity and registration cross-checks."
    } : {
      eligible_shops: trusted ? trusted.eligible_shops : 0, top: [],
      note: cat.source && cat.source.indexOf("aggregate") === 0
        ? "This category currently has summary sampling only, no per-shop structured rows, so there is no trusted-reference shortlist yet — we show none rather than invent one. The $79 deep check ($69 with your $10 credit) collects candidates fresh and delivers a named shortlist."
        : "No sampled shop in this category yet meets our trusted-reference bar (credible-priced listing, no bait-priced listing, core fields displayed), so we show none rather than invent one. The $79 deep check ($69 with your $10 credit) collects candidates fresh and delivers a named shortlist."
    };
    var gap = [];
    if (out.trusted_reference.top.length) {
      var tops = out.trusted_reference.top;
      var refYearList = tops.map(function(s){return s.shop_years;}).sort(function(a,b){return a-b;});
      var refYears = refYearList[Math.floor(refYearList.length/2)];
      var refRange = refYearList[0] === refYearList[refYearList.length-1]
        ? refYearList[0] + " years"
        : refYearList[0] + "-" + refYearList[refYearList.length-1] + " years (median " + refYears + ")";
      var refPrices = tops.map(function(s){return s.credible_price_cny;});
      var refLo = Math.min.apply(null, refPrices), refHi = Math.max.apply(null, refPrices);
      if (yrs != null) gap.push(yrs >= refYears
        ? "Shop age " + yrs + " years is at or above the trusted-reference median in this category (reference profiles: " + refRange + ")."
        : "Shop age " + yrs + " years vs trusted-reference profiles at " + refRange + " — below their median, so less track record to lose than the typical reference shop.");
      else gap.push("Shop age not provided; trusted-reference profiles in this category run " + refRange + ". Ask this shop its platform age before comparing.");
      if (price) gap.push(price < refLo
        ? "Your quote CNY " + price.toLocaleString() + " is below every trusted-reference price (CNY " + refLo.toLocaleString() + "-" + refHi.toLocaleString() + ") — ask what is missing from the spec."
        : price <= refHi
        ? "Your quote CNY " + price.toLocaleString() + " sits inside the trusted-reference price range (CNY " + refLo.toLocaleString() + "-" + refHi.toLocaleString() + ")."
        : "Your quote CNY " + price.toLocaleString() + " is above the trusted-reference range (CNY " + refLo.toLocaleString() + "-" + refHi.toLocaleString() + ") — there is room to negotiate or compare.");
      var refBadge = tops.filter(function(s){return s.badge_en;})[0];
      if (refBadge) gap.push(input.badge
        ? "Badge you entered: " + input.badge + "; top trusted profile shows " + refBadge.badge_en + " (platform display claim, not verification)."
        : "Top trusted profile shows " + refBadge.badge_en + "; this shop's badge was not provided — check it on the shop page.");
    }
    out.trusted_gap = gap;
    if (price && cat.credible_p75_cny && price > cat.credible_p75_cny * 2) {
      out.unit_warning = "Confirm the pricing unit before comparing: per piece, or per set/box/carton? A quote this far above the sampled band is often a unit mismatch, not a premium.";
      out.verdict += " " + out.unit_warning;
    }
    var deposit, headline, nextSteps, negotiate;
    if (out.zone === "bait_zone" || out.risk_level === "high") {
      deposit = "do_not_pay";
      headline = "Do not pay a deposit to this supplier at this price.";
      nextSteps = ["Ask for the complete-unit price at your quantity, in writing, with the exact configuration.",
        "Compare against the trusted-reference profiles in this report — a real supplier in this category looks like that.",
        "If they cannot explain the gap, walk away; the $79 deep check ($69 with your $10 credit) can shortlist named alternatives matched to your spec."];
      negotiate = ["What exactly does this price exclude — accessories, freight, the main unit itself?",
        "Will you put the full spec and total price in the contract before any deposit?",
        "Sample first, bulk deposit only after the sample passes your check."];
    } else if (out.zone === "below_band" || out.risk_level === "medium") {
      deposit = "sample_first";
      headline = "Do not pay a bulk deposit yet — sample first, in writing.";
      nextSteps = ["Get the exact configuration for this price in writing before paying anything.",
        "Order one sample unit and check it against the spec sheet.",
        "Demand the evidence listed above (licence name match, certificate numbers, dated factory video)."];
      negotiate = ["Hold the deposit until the sample passes; tie the balance to inspection.",
        "Ask what the price becomes at your repeat quantity — and get it in writing.",
        "Spare parts, warranty and freight: who pays, stated in the contract."];
    } else if (out.zone === "above_band") {
      deposit = "negotiate_then_sample";
      headline = "Price is safe-looking but high — negotiate before any deposit.";
      nextSteps = ["Use the trusted-reference price range in this report as your anchor in negotiation.",
        "Ask what extra spec justifies the premium, item by item.",
        "Sample first even at this price; a high price is not a quality guarantee."];
      negotiate = ["Match the reference range or itemize the difference.",
        "Free extra units/packaging or a freight discount are cheaper for them than a price cut — ask for both.",
        "Deposit percentage down, balance after inspection."];
    } else if (out.zone === "in_band") {
      deposit = "proceed_with_checks";
      headline = "Price is realistic — proceed only with the checks in this report, sample first.";
      nextSteps = ["Verify identity: licence name, payment account and shop name must match.",
        "Check certificate numbers against the issuing body.",
        "Sample order before bulk deposit, however good the price looks."];
      negotiate = ["You are in the credible band; negotiate freight, spares and warranty rather than chasing a lower unit price.",
        "Ask the repeat-order price now, while you have leverage."];
    } else {
      deposit = "need_quote";
      headline = "Add the quoted price for a deposit verdict.";
      nextSteps = ["Enter the price you were quoted (CNY) and re-check.",
        "Meanwhile compare any quote against the trusted-reference profiles in this report."];
      negotiate = ["Never negotiate from the cheapest listing — negotiate from the credible band."];
    }
    out.decision = { deposit: deposit, headline: headline, next_steps: nextSteps, negotiation_points: negotiate };
    // Buyer rules 2026-12-22 (coffee): tiny samples cannot carry a price
    // verdict; big-ticket quotes get inspection/FAT, not "sample first".
    if (cat.credible_n != null && cat.credible_n < 5) {
      if (out.risk_level === "low") out.risk_level = "medium";
      out.price_benchmark = "insufficient_sample";
      out.verdict = "This " + cat.name_en + " quote" + (price ? " of CNY " + price.toLocaleString() : "") +
        (yrs != null ? " from a " + yrs + "-year shop" : "") +
        ": price cannot be reliably benchmarked yet — our credible sample in this category is only n=" + cat.credible_n +
        ", so treat any price band as provisional. Judge the supplier on evidence, not on this number, and use the $79 deep check ($69 with your $10 credit) for a fresh collection before a deposit.";
      if (out.decision && /safe-looking|realistic/i.test(out.decision.headline))
        out.decision.headline = "Price not yet benchmarkable in this category — verify the supplier before any deposit.";
    }
    if (price && price >= 5000 && out.evidence_to_request) {
      out.evidence_to_request = out.evidence_to_request.map(function (item) {
        return /sample order terms/i.test(item)
          ? "Third-party inspection / video FAT terms agreed in writing before the final balance"
          : item;
      });
    }
    if (price && price >= 5000 && out.decision) {
      out.decision.next_steps = out.decision.next_steps.map(function (step) {
        return /sample (first|order)/i.test(step)
          ? "At this ticket size, require a third-party inspection or a live video FAT (factory acceptance test) before paying the final balance — not a sample order."
          : step;
      });
    }
    return out;
  }
  function formatEvidenceText(r) {
    return (r.evidence || []).map(function (e) {
      return "- " + e.label + ": " + e.value + "\n  " + e.basis;
    }).join("\n");
  }
  function formatGapText(r) {
    return (r.trusted_gap || []).map(function (g) { return "- " + g; }).join("\n");
  }
  return { DATA: DATA, SYNONYMS: SYNONYMS, matchCategory: matchCategory, judge: judge, parseQuery: parseQuery,
    yearsBand: yearsBand, suggestions: suggestions, missingRequired: missingRequired,
    formatEvidenceText: formatEvidenceText, formatGapText: formatGapText };
});
