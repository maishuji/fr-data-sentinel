/* Plotly never wraps titles. Python wraps them for phones; this re-wraps them to
   the real chart width. Without it, titles stay readable with the narrow wrap. */
(function () {
    "use strict";

    const LINE = 21; // Keep in step with TITLE_LINE in src/france_dashboard/figures.py.

    function wrap(text, width) {
        const lines = [];
        let line = "";
        (text || "").split(" ").forEach(function (word) {
            if (line && line.length + word.length + 1 > width) {
                lines.push(line);
                line = word;
            } else {
                line = line ? line + " " + word : word;
            }
        });
        return line ? lines.concat(line) : lines;
    }

    function fit(graph) {
        const layout = graph.layout;
        const meta = layout && layout.meta;
        if (!meta || !meta.title || !graph.clientWidth || !window.Plotly) {
            return;
        }
        // Leave room for the mode bar, which only exists on wide screens.
        const available = graph.clientWidth - (graph.clientWidth > 600 ? 180 : 12);
        const title = wrap(meta.title, Math.floor(available / 8.1));
        const subtitle = wrap(meta.subtitle, Math.floor(available / 5.9));
        const text = title.join("<br>") + (subtitle.length
            ? "<br>" + meta.subtitle_tag + subtitle.join("<br>") + "</span>" : "");
        if (text === layout.title.text) {
            return;
        }
        const change = LINE * (text.split("<br>").length - layout.title.text.split("<br>").length);
        window.Plotly.relayout(graph, {
            "title.text": text,
            "margin.t": layout.margin.t + change
        });
    }

    function attach() {
        document.querySelectorAll(".js-plotly-plot").forEach(function (graph) {
            if (!graph.fdvTitle && graph.on) {
                graph.fdvTitle = true;
                graph.on("plotly_afterplot", function () { fit(graph); });
                fit(graph);
            }
        });
    }

    new MutationObserver(attach).observe(document.documentElement, {childList: true, subtree: true});
}());
