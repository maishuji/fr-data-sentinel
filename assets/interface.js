/* Navigation state, control labels and chart summaries that Dash cannot express. */
(function () {
    "use strict";

    function markCurrent(route) {
        const current = [route.page, route.page + "/" + route.section];
        document.querySelectorAll("[data-route]").forEach(function (item) {
            const link = item.querySelector("a");
            if (current.includes(item.dataset.route)) {
                link.setAttribute("aria-current", "page");
            } else {
                link.removeAttribute("aria-current");
            }
        });
    }

    /* Show which side of the tab bar still has hidden tabs. */
    function updateOverflow() {
        const nav = document.getElementById("main-nav");
        if (!nav) {
            return;
        }
        const list = nav.firstElementChild;
        nav.classList.toggle("fdv-more-left", list.scrollLeft > 4);
        nav.classList.toggle("fdv-more-right", list.scrollLeft + list.clientWidth < list.scrollWidth - 4);
        if (!list.fdvOverflow) {
            list.fdvOverflow = true;
            list.addEventListener("scroll", updateOverflow, {passive: true});
        }
    }

    function centreCurrentTab() {
        const link = document.querySelector("#main-nav a[aria-current]");
        if (link) {
            const list = link.closest("ul");
            list.scrollLeft = link.parentElement.offsetLeft - (list.clientWidth - link.offsetWidth) / 2;
        }
        updateOverflow();
    }

    let firstRoute = true;
    window.dash_clientside = window.dash_clientside || {};
    window.dash_clientside.fdv = {
        showRoute: function (route) {
            if (route) {
                document.title = route.title;
                markCurrent(route);
                centreCurrentTab();
                // A clicked card disappears with its page: keep keyboard users in the content.
                requestAnimationFrame(function () {
                    const focused = document.activeElement;
                    if (!firstRoute && (focused === document.body || !focused.getClientRects().length)) {
                        document.getElementById("contenu").focus({preventScroll: true});
                    }
                    firstRoute = false;
                    // Charts and sliders measured while hidden need their real width.
                    window.dispatchEvent(new Event("resize"));
                });
            }
            return window.dash_clientside.no_update;
        },
        chartSummary: function (figure) {
            const meta = figure && figure.layout && figure.layout.meta;
            return (meta && meta.summary) || "";
        }
    };

    /* dcc.Dropdown renders its own unlabelled input, and dcc.RangeSlider its own handles. */
    function labelControls() {
        document.querySelectorAll(".fdv-control").forEach(function (group) {
            const label = group.querySelector(".fdv-label");
            const input = group.querySelector('.dash-dropdown input:not([type="hidden"])');
            if (input && input.getAttribute("aria-labelledby") !== label.id) {
                input.id = input.id || label.id.replace(/-label$/, "-input");
                label.htmlFor = input.id;
                input.setAttribute("aria-labelledby", label.id);
            }
            group.querySelectorAll('[role="slider"]').forEach(function (handle, index) {
                const name = label.textContent + (index ? " : fin" : " : début");
                if (handle.getAttribute("aria-label") !== name) {
                    handle.setAttribute("aria-label", name);
                }
            });
        });
    }

    let scheduled = false;
    new MutationObserver(function () {
        if (!scheduled) {
            scheduled = true;
            requestAnimationFrame(function () {
                scheduled = false;
                labelControls();
            });
        }
    }).observe(document.documentElement, {childList: true, subtree: true});
    window.addEventListener("resize", updateOverflow);
}());
