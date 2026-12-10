// Interface language is local to this browser, including the tablet layout.
const UI_LANGUAGE_KEY = "outrider.uiLanguage";
function uiLanguage(storage) {
  try {
    return (storage ?? window.localStorage).getItem(UI_LANGUAGE_KEY) === "zh-CN" ? "zh-CN" : "en";
  } catch {
    return "en";
  }
}
const UI_LANGUAGE = uiLanguage();
function uiText(key, english, values = {}) {
  const words = UI_LANGUAGE === "zh-CN" ? window.OUTRIDER_ZH_CN : null;
  const template = words && Object.hasOwn(words, key) ? words[key] : english;
  return template.replace(/\{(\w+)\}/g, (token, name) =>
    Object.hasOwn(values, name) ? String(values[name] ?? "") : token);
}
function localiseUi(root = document) {
  for (const attr of ["text", "title", "placeholder", "aria-label", "alt"]) {
    for (const el of root.querySelectorAll(`[data-i18n-${attr}]`)) {
      const english = attr === "text" ? el.textContent : el.getAttribute(attr);
      const text = uiText(el.getAttribute(`data-i18n-${attr}`), english);
      if (attr === "text") el.textContent = text;
      else el.setAttribute(attr, text);
    }
  }
  // Only static prose with inline code uses HTML translations. Game data and input values use text or attributes.
  const words = UI_LANGUAGE === "zh-CN" ? window.OUTRIDER_ZH_CN : null;
  if (words) for (const el of root.querySelectorAll("[data-i18n-html]")) {
    const key = el.dataset.i18nHtml;
    if (Object.hasOwn(words, key)) el.innerHTML = words[key];
  }
}
function saveUiLanguage(language, storage) {
  try {
    (storage ?? window.localStorage).setItem(UI_LANGUAGE_KEY, language === "zh-CN" ? "zh-CN" : "en");
    return true;
  } catch {
    return false;
  }
}
document.documentElement.lang = UI_LANGUAGE;
