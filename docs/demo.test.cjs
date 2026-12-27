const assert = require("node:assert/strict");
const classify = require("./demo.js");
for (const [input, expected] of [
 ["", "Введите"], ["Спасибо!", "Известные"], ["ТЫ ИДИОТ!", "Возможное прямое"],
 ["Я тебя убью", "Возможная угроза"], ["идиот", "Неоднозначное"],
 ["ты идиотизм", "Известные"], ["YOU ARE STUPID", "Возможное прямое"],
 ["<script>alert(1)</script>", "Известные"]
]) assert.ok(classify(input).startsWith(expected), input);
console.log("8 demo checks passed");
