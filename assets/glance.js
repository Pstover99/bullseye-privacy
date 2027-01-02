// Features page, "What it does": pick a topic to box its features and fade the rest.
// Each button has data-topic and data-line; each feature's <li> lists its topics in data-topics.
(function () {
  var box = document.querySelector(".gl-topics");
  var list = document.querySelector(".gl-topics-list");
  if (!box || !list) return;
  var buttons = box.querySelectorAll("button");
  var line = box.querySelector(".gl-topic-line");
  var picked = "";

  function pick(topic) {
    picked = topic;
    list.classList.toggle("gl-picked", topic !== "");
    list.querySelectorAll("li").forEach(function (li) {
      li.classList.toggle("gl-on", topic !== "" && li.dataset.topics.split(" ").includes(topic));
    });
    buttons.forEach(function (b) {
      var on = b.dataset.topic === topic;
      b.setAttribute("aria-pressed", String(on));
      if (!on) return;
      line.textContent = b.dataset.line;
      if (topic) {
        var name = document.createElement("b");
        name.textContent = b.textContent + ": ";
        line.prepend(name);
      }
    });
  }

  buttons.forEach(function (b) {
    b.addEventListener("click", function () { pick(b.dataset.topic === picked ? "" : b.dataset.topic); });
  });
  pick("");
  box.hidden = false;
})();
