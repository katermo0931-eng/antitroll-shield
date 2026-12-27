"use strict";
function classify(value) {
  const text = value.normalize("NFKC").toLowerCase().trim();
  if (!text) return "Введите сообщение для проверки.";
  const has = (phrase) => new RegExp("(^|[^\\p{L}\\p{N}_])" + phrase + "($|[^\\p{L}\\p{N}_])", "u").test(text);
  if (["я тебя убью", "i will kill you"].some(has)) return "Возможная угроза. Требуется срочная проверка человеком.";
  if (["ты идиот", "ты дурак", "you are an idiot", "you are stupid"].some(has)) return "Возможное прямое оскорбление. Проверьте контекст.";
  if (/^(идиот|дурак|idiot|moron)[.!?…]*$/u.test(text)) return "Неоднозначное оскорбление. Нужен контекст.";
  return "Известные демонстрационные правила не сработали. Это не гарантия безопасности.";
}
if (typeof document !== "undefined") {
  const message = document.getElementById("message");
  const result = document.getElementById("result");
  document.querySelectorAll("[data-example]").forEach(button => button.addEventListener("click", () => {
    message.value = button.dataset.example;
    result.textContent = classify(message.value);
  }));
  document.getElementById("check").addEventListener("click", () => { result.textContent = classify(message.value); });
}
if (typeof module !== "undefined") module.exports = classify;
