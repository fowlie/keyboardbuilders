// /designs/graph: a force-directed drawing of /designs/graph.json on one canvas.
(function () {
    "use strict";
    var root = document.getElementById("graph");
    if (!root) return;
    var canvas = root.querySelector("canvas");
    var card = root.querySelector(".graph-card");
    var find = document.getElementById("graph-find");
    var orphansBox = document.getElementById("graph-orphans");
    var panel = root.querySelector(".graph-panel"), frameEl = panel.querySelector("iframe"), fullLink = panel.querySelector(".gp-full");
    var panelNode = null;
    var ctx = canvas.getContext("2d");

    var colors = {};
    function readColors() {
        var cs = getComputedStyle(document.documentElement);
        ["--sunk", "--fg", "--muted", "--rule", "--accent", "--card", "--edge"].forEach(function (n) {
            colors[n.slice(2)] = cs.getPropertyValue(n).trim();
        });
        dirty = true;
    }

    var nodes = [], links = [], byId = {};
    var cam = { x: 0, y: 0, k: 1 };
    var width = 0, height = 0, dpr = 1;
    var dirty = true;

    // --- The simulation: d3-force's model, small enough to keep here. ---
    var alpha = 1, alphaTarget = 0, alphaMin = 0.002;
    var alphaDecay = 1 - Math.pow(alphaMin, 1 / 300);
    var velocityKeep = 0.6;

    function active(n) { return n.degree > 0 || orphansBox.checked; }

    function tick() {
        alpha += (alphaTarget - alpha) * alphaDecay;
        var live = nodes.filter(active), i, j, a, b, dx, dy, l, w;
        for (i = 0; i < links.length; i++) {
            var lk = links[i];
            a = lk.s; b = lk.t;
            dx = b.x + b.vx - a.x - a.vx || 1e-6;
            dy = b.y + b.vy - a.y - a.vy || 1e-6;
            l = Math.sqrt(dx * dx + dy * dy);
            l = (l - lk.distance) / l * alpha * lk.strength;
            dx *= l; dy *= l;
            b.vx -= dx * lk.bias; b.vy -= dy * lk.bias;
            a.vx += dx * (1 - lk.bias); a.vy += dy * (1 - lk.bias);
        }
        for (i = 0; i < live.length; i++) {
            a = live[i];
            for (j = i + 1; j < live.length; j++) {
                b = live[j];
                dx = b.x - a.x; dy = b.y - a.y;
                l = dx * dx + dy * dy;
                if (l > 90000) continue;
                if (l < 1) l = 1;
                w = -70 * alpha / l;
                a.vx += dx * w * b.mass; a.vy += dy * w * b.mass;
                b.vx -= dx * w * a.mass; b.vy -= dy * w * a.mass;
            }
            a.vx -= a.x * 0.035 * alpha;
            a.vy -= a.y * 0.035 * alpha;
        }
        for (i = 0; i < live.length; i++) {
            a = live[i];
            if (a.fx != null) { a.x = a.fx; a.y = a.fy; a.vx = a.vy = 0; continue; }
            a.vx *= velocityKeep; a.vy *= velocityKeep;
            a.x += a.vx; a.y += a.vy;
        }
    }

    function reheat(to) { alpha = Math.max(alpha, to); dirty = true; }

    // --- Drawing. ---
    var hover = null, hood = null, fade = 0, fadeTo = 0, matches = null, pinned = null, follow = false;

    function inFocus(n) {
        if (hood) return hood.has(n);
        if (matches) return matches.has(n);
        return true;
    }

    function resize() {
        var r = root.getBoundingClientRect();
        dpr = window.devicePixelRatio || 1;
        width = r.width; height = r.height;
        canvas.width = Math.round(width * dpr);
        canvas.height = Math.round(height * dpr);
        dirty = true;
    }

    function draw() {
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.fillStyle = colors.sunk;
        ctx.fillRect(0, 0, width, height);
        ctx.setTransform(dpr * cam.k, 0, 0, dpr * cam.k, dpr * (width / 2 + cam.x), dpr * (height / 2 + cam.y));

        var dim = 1 - 0.88 * fade, i, lk, n;
        var thin = 1 / Math.max(cam.k, 0.6);
        for (i = 0; i < links.length; i++) {
            lk = links[i];
            if (!active(lk.s) || !active(lk.t)) continue;
            var focus = inFocus(lk.s) && inFocus(lk.t) && (!hood || lk.s === hover || lk.t === hover);
            // Orange belongs to families, so only membership lines wear it.
            ctx.globalAlpha = (focus ? 1 : dim) * (lk.kind === "based_on" ? 0.5 : 0.8);
            ctx.strokeStyle = lk.kind === "based_on" ? colors.fg : colors.accent;
            ctx.lineWidth = lk.kind === "based_on" ? thin : thin * 1.8;
            if (focus && hood) ctx.globalAlpha = 1;
            ctx.beginPath();
            ctx.moveTo(lk.s.x, lk.s.y);
            ctx.lineTo(lk.t.x, lk.t.y);
            ctx.stroke();
            if (lk.kind === "based_on") arrow(lk);
        }

        for (i = 0; i < nodes.length; i++) {
            n = nodes[i];
            if (!active(n)) continue;
            ctx.globalAlpha = inFocus(n) ? 1 : dim;
            ctx.beginPath();
            ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
            if (n.kind === "external") {
                ctx.fillStyle = colors.sunk;
                ctx.fill();
                ctx.setLineDash([2, 2]);
                ctx.strokeStyle = colors.muted;
                ctx.lineWidth = 1.2;
                ctx.stroke();
                ctx.setLineDash([]);
            } else {
                ctx.fillStyle = n === hover || n.kind === "family" || (matches && matches.has(n)) ? colors.accent : colors.muted;
                ctx.fill();
            }
        }

        // Labels at a fixed screen size, fading in with zoom.
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        var zoomIn = Math.min(1, Math.max(0, (cam.k - 1.1) / 0.8));
        for (i = 0; i < nodes.length; i++) {
            n = nodes[i];
            if (!active(n)) continue;
            var lit = (hood && hood.has(n)) || (matches && matches.has(n));
            var a = lit ? 1 : n.kind === "family" ? Math.max(zoomIn, Math.min(1, cam.k / 0.7) * 0.9) : zoomIn;
            if (!lit && (hood || matches)) a *= dim;
            if (a < 0.05) continue;
            var sx = width / 2 + cam.x + n.x * cam.k, sy = height / 2 + cam.y + (n.y + n.r) * cam.k + 3;
            if (sx < -100 || sx > width + 100 || sy < -20 || sy > height + 20) continue;
            ctx.globalAlpha = a;
            ctx.font = (n.kind === "family" ? "600 12px " : "11px ") + "system-ui, sans-serif";
            ctx.lineWidth = 3;
            ctx.lineJoin = "round";
            ctx.strokeStyle = colors.sunk;
            ctx.strokeText(n.name, sx, sy);
            ctx.fillStyle = n === hover ? colors.accent : colors.fg;
            ctx.fillText(n.name, sx, sy);
        }
        ctx.globalAlpha = 1;
    }

    function arrow(lk) {
        var dx = lk.t.x - lk.s.x, dy = lk.t.y - lk.s.y, l = Math.sqrt(dx * dx + dy * dy) || 1;
        // Midway between the two dots: at the target, many arrows into one dot read as a ring.
        var ux = dx / l, uy = dy / l, s = 4, m = (lk.s.r - lk.t.r + l + s * 1.6) / 2;
        var tipX = lk.s.x + ux * m, tipY = lk.s.y + uy * m;
        ctx.beginPath();
        ctx.moveTo(tipX, tipY);
        ctx.lineTo(tipX - ux * s * 1.6 - uy * s, tipY - uy * s * 1.6 + ux * s);
        ctx.lineTo(tipX - ux * s * 1.6 + uy * s, tipY - uy * s * 1.6 - ux * s);
        ctx.closePath();
        ctx.fillStyle = colors.fg;
        ctx.fill();
    }

    var camTo = null;
    function frame() {
        if (alpha > alphaMin || alphaTarget > 0) {
            tick(); dirty = true;
            // The layout is still settling: keep the opened-on design and its lines in view.
            if (follow && pinned) frameFocus();
        }
        if (fade !== fadeTo) {
            fade += (fadeTo - fade) * 0.25;
            if (Math.abs(fade - fadeTo) < 0.01) { fade = fadeTo; if (!fadeTo) hood = null; }
            dirty = true;
        }
        if (camTo) {
            cam.x += (camTo.x - cam.x) * 0.15; cam.y += (camTo.y - cam.y) * 0.15; cam.k += (camTo.k - cam.k) * 0.15;
            if (Math.abs(camTo.x - cam.x) + Math.abs(camTo.y - cam.y) < 0.5 && Math.abs(camTo.k - cam.k) < 0.005) camTo = null;
            dirty = true;
            if (hover) placeCard(hover);
        }
        if (dirty) { draw(); dirty = false; }
        requestAnimationFrame(frame);
    }

    // --- Pointer: pan, zoom, drag, hover, click. ---
    function toWorld(px, py) {
        return { x: (px - width / 2 - cam.x) / cam.k, y: (py - height / 2 - cam.y) / cam.k };
    }
    function local(e) {
        var r = canvas.getBoundingClientRect();
        return { x: e.clientX - r.left, y: e.clientY - r.top };
    }
    function hit(p) {
        var w = toWorld(p.x, p.y), best = null, bestD = Infinity, slack = 6 / cam.k;
        for (var i = 0; i < nodes.length; i++) {
            var n = nodes[i];
            if (!active(n)) continue;
            var dx = n.x - w.x, dy = n.y - w.y, d = Math.sqrt(dx * dx + dy * dy);
            if (d < n.r + slack && d < bestD) { best = n; bestD = d; }
        }
        return best;
    }

    var pointers = new Map(), drag = null, pan = null, pinch = null;

    canvas.addEventListener("pointerdown", function (e) {
        canvas.setPointerCapture(e.pointerId);
        var p = local(e);
        pointers.set(e.pointerId, p);
        camTo = null; follow = false;
        if (pointers.size === 2) {
            var ps = Array.from(pointers.values());
            drag = null; pan = null;
            pinch = { d: dist(ps[0], ps[1]), k: cam.k };
            return;
        }
        var n = hit(p);
        if (n) {
            drag = { node: n, start: p, moved: false, touch: e.pointerType !== "mouse" };
        } else {
            pan = { start: p, x: cam.x, y: cam.y, moved: false };
            if (e.pointerType !== "mouse") setHover(null);
        }
    });

    canvas.addEventListener("pointermove", function (e) {
        var p = local(e);
        if (pointers.has(e.pointerId)) pointers.set(e.pointerId, p);
        if (pinch && pointers.size === 2) {
            var ps = Array.from(pointers.values()), mid = { x: (ps[0].x + ps[1].x) / 2, y: (ps[0].y + ps[1].y) / 2 };
            zoomAt(mid, pinch.k * dist(ps[0], ps[1]) / pinch.d / cam.k);
            return;
        }
        if (drag) {
            if (!drag.moved && dist(p, drag.start) > 4) {
                drag.moved = true;
                canvas.classList.add("dragging");
                alphaTarget = 0.25; reheat(0.25);
            }
            if (drag.moved) {
                var w = toWorld(p.x, p.y);
                drag.node.fx = w.x; drag.node.fy = w.y;
                placeCard(drag.node);
            }
            return;
        }
        if (pan) {
            if (dist(p, pan.start) > 3) { pan.moved = true; canvas.classList.add("dragging"); }
            cam.x = pan.x + p.x - pan.start.x;
            cam.y = pan.y + p.y - pan.start.y;
            dirty = true;
            if (hover) placeCard(hover);
            return;
        }
        if (e.pointerType === "mouse") {
            var n = hit(p);
            canvas.classList.toggle("over", !!n);
            // Off every dot, the design the page was opened on stays lit.
            if (n) { stayHover(); if (n !== hover) setHover(n); }
            else leaveHover();
        }
    });

    function release(e) {
        pointers.delete(e.pointerId);
        canvas.classList.remove("dragging");
        if (pinch) { if (pointers.size < 2) pinch = null; return; }
        if (drag) {
            var n = drag.node;
            n.fx = n.fy = null;
            alphaTarget = 0;
            if (!drag.moved && e.type === "pointerup") {
                // A touch has no hover: the first tap previews, the second opens.
                if (drag.touch && hover !== n) setHover(n);
                else open(n, e);
            }
            drag = null;
        }
        if (pan && !pan.moved && e.type === "pointerup" && pinned && !panelNode) { pinned = null; setHover(null); }
        pan = null;
    }
    canvas.addEventListener("pointerup", release);
    canvas.addEventListener("pointercancel", release);
    canvas.addEventListener("pointerleave", function (e) {
        if (e.pointerType === "mouse" && !drag && !pan) leaveHover();
    });

    // Off a dot, the card waits a moment, so the mouse can cross the gap and use it.
    var leaveTimer = null;
    function stayHover() { clearTimeout(leaveTimer); leaveTimer = null; }
    function leaveHover() {
        if (hover === pinned || leaveTimer) return;
        leaveTimer = setTimeout(function () { leaveTimer = null; setHover(pinned); }, 250);
    }
    card.addEventListener("pointerenter", stayHover);
    card.addEventListener("pointerleave", function (e) { if (e.pointerType === "mouse") leaveHover(); });
    card.addEventListener("click", function (e) {
        if (hover && !e.target.closest(".card-compare")) open(hover, e);
    });

    canvas.addEventListener("wheel", function (e) {
        e.preventDefault();
        camTo = null; follow = false;
        zoomAt(local(e), Math.exp(-e.deltaY * (e.deltaMode === 1 ? 0.05 : 0.0018)));
    }, { passive: false });

    function zoomAt(p, factor) {
        var k = Math.min(8, Math.max(0.08, cam.k * factor));
        var w = toWorld(p.x, p.y);
        cam.k = k;
        cam.x = p.x - width / 2 - w.x * k;
        cam.y = p.y - height / 2 - w.y * k;
        dirty = true;
        if (hover) placeCard(hover);
    }

    function dist(a, b) { return Math.hypot(a.x - b.x, a.y - b.y); }

    function open(n, e) {
        if (!n.href) return;
        if (n.kind === "external") window.open(n.href, "_blank", "noopener");
        else if (e.ctrlKey || e.metaKey) window.open(n.href, "_blank");
        else showPanel(n, true);
    }

    // --- The side panel: the design's own page, bare (?embed=1), beside the graph. ---
    function graphUrl(n) {
        if (!n) return location.pathname;
        var q = new URLSearchParams();
        q.set(n.kind === "family" ? "family" : "design", n.id.slice(2));
        q.set("open", "1");
        return location.pathname + "?" + q;
    }

    // Opening pushes one history entry and switching replaces it, so Back closes the panel.
    function showPanel(n, push) {
        if (push) history[panelNode ? "replaceState" : "pushState"]({ panel: true }, "", graphUrl(n));
        var src = n.href + "?embed=1";
        // location.replace, not src: a frame's own navigation would add to the tab's history.
        if (!frameEl.getAttribute("src")) frameEl.src = src;
        else if (panelNode !== n) frameEl.contentWindow.location.replace(src);
        panelNode = n; pinned = n; follow = false;
        fullLink.href = n.href;
        frameEl.title = n.name;
        panel.hidden = false;
        setHover(n);
        keepVisible(n);
    }

    function closePanel(fromHistory) {
        if (!panelNode) return;
        if (!fromHistory) {
            if (history.state && history.state.panel) { history.back(); return; }
            history.replaceState(null, "", graphUrl(null));
        }
        panel.hidden = true;
        panelNode = null; pinned = null;
        setHover(null);
    }

    // The panel covers the right of the graph: bring the design out from under it.
    function keepVisible(n) {
        var free = width - panel.offsetWidth;
        if (free < 120) return;
        var sx = width / 2 + cam.x + n.x * cam.k, sy = height / 2 + cam.y + n.y * cam.k;
        if (sx > 80 && sx < free - 80 && sy > 60 && sy < height - 60) return;
        camTo = { x: free / 2 - width / 2 - n.x * cam.k, y: -n.y * cam.k, k: cam.k };
    }

    panel.querySelector(".gp-close").addEventListener("click", function () { closePanel(false); });

    // Width: dragged by the panel's left edge, or all of the graph with the maximize button.
    var WIDTH_KEY = "kb-graph-panel", maxButton = panel.querySelector(".gp-max"), grip = panel.querySelector(".gp-resize");
    function setPanelWidth(px) {
        panel.style.width = Math.max(320, Math.min(root.clientWidth - 60, px)) + "px";
    }
    function setMax(on) {
        panel.classList.toggle("max", on);
        maxButton.setAttribute("aria-pressed", on ? "true" : "false");
        maxButton.setAttribute("aria-label", on ? "Restore the graph" : "Maximize");
        maxButton.title = on ? "Restore the graph" : "Maximize";
        if (!on && panelNode) keepVisible(panelNode);
    }
    try { var savedWidth = +localStorage.getItem(WIDTH_KEY); if (savedWidth) setPanelWidth(savedWidth); } catch (err) { /* storage off */ }
    maxButton.addEventListener("click", function () { setMax(!panel.classList.contains("max")); });
    grip.addEventListener("dblclick", function () { setMax(!panel.classList.contains("max")); });
    var resizing = null;
    grip.addEventListener("pointerdown", function (e) {
        e.preventDefault();
        grip.setPointerCapture(e.pointerId);
        resizing = { x: e.clientX, w: panel.offsetWidth };
        setMax(false);
        // The frame would take the pointer from the grip as it passes over.
        frameEl.style.pointerEvents = "none";
        panel.classList.add("resizing");
    });
    grip.addEventListener("pointermove", function (e) {
        if (resizing) setPanelWidth(resizing.w + resizing.x - e.clientX);
    });
    function endResize() {
        if (!resizing) return;
        resizing = null;
        frameEl.style.pointerEvents = "";
        panel.classList.remove("resizing");
        try { localStorage.setItem(WIDTH_KEY, String(panel.offsetWidth)); } catch (err) { /* storage off */ }
        if (panelNode) keepVisible(panelNode);
    }
    grip.addEventListener("pointerup", endResize);
    grip.addEventListener("pointercancel", endResize);
    document.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && panelNode && e.target !== find) closePanel(false);
    });
    window.addEventListener("popstate", function () {
        var at = fromUrl();
        if (at && at.open) showPanel(at.node, false);
        else closePanel(true);
    });

    // A link inside the panel to another design or family opens there; any other leaves the graph.
    frameEl.addEventListener("load", function () {
        var doc;
        try { doc = frameEl.contentDocument; } catch (err) { return; }
        if (!doc) return;
        doc.addEventListener("keydown", function (e) {
            // Capture, so an open photo viewer still counts as open and keeps its Escape.
            if (e.key === "Escape" && !doc.querySelector(".pswp--open")) closePanel(false);
        }, true);
        doc.addEventListener("click", function (e) {
            if (e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
            var a = e.target.closest && e.target.closest("a[href]");
            if (!a || a.getAttribute("target")) return;
            var u = new URL(a.href);
            if (u.origin !== location.origin || u.search || u.hash) return;
            var m = /^\/designs\/(families\/)?([a-z0-9-]+)$/.exec(u.pathname);
            var n = m && byId[(m[1] ? "f:" : "d:") + m[2]];
            if (!n) return;
            e.preventDefault();
            showPanel(n, true);
        });
    });

    // --- The preview card. ---
    function setHover(n) {
        hover = n;
        if (n) {
            hood = new Set([n]);
            n.neighbors.forEach(function (m) { hood.add(m); });
            fadeTo = 1;
        } else fadeTo = 0;
        // The design open in the panel needs no preview of itself.
        if (n && n !== panelNode) {
            fillCard(n);
            placeCard(n);
            card.hidden = false;
            requestAnimationFrame(function () { card.classList.add("shown"); });
        } else card.classList.remove("shown");
        dirty = true;
    }

    function el(tag, cls, text) {
        var e = document.createElement(tag);
        if (cls) e.className = cls;
        if (text != null) e.textContent = text;
        return e;
    }

    function names(list, max) {
        var shown = list.slice(0, max).map(function (n) { return n.name; });
        if (list.length > max) shown.push(list.length - max + " more");
        return shown.join(", ");
    }

    function fillCard(n) {
        card.textContent = "";
        if (n.photo || n.drawing) {
            var pic = el("span", "gc-picture");
            if (n.photo) {
                var img = el("img");
                img.src = n.photo; img.alt = "";
                pic.appendChild(img);
            } else {
                pic.innerHTML = n.drawing; // Built server-side, as the cards' own drawings are.
            }
            card.appendChild(pic);
        }
        var text = el("span", "gc-text");
        if (n.kind !== "design") text.appendChild(el("span", "gc-kind", n.kind === "family" ? "Family" : "Not in the catalog"));
        var title = el("span");
        title.appendChild(el("span", "gc-name", n.name));
        if (n.by) title.appendChild(el("span", "gc-by", "by " + n.by));
        text.appendChild(title);
        if (n.chips && n.chips.length) {
            var chips = el("span", "gc-chips");
            n.chips.forEach(function (c) { chips.appendChild(el("span", null, c)); });
            text.appendChild(chips);
        }
        if (n.summary) text.appendChild(el("p", "gc-summary", n.summary));

        if (n.kind === "family") {
            if (n.members.length) text.appendChild(el("p", "gc-rel", names(n.members, 6)));
        } else if (n.kind === "external") {
            try { text.appendChild(el("p", "gc-rel", new URL(n.href).host)); } catch (_) { /* not a URL */ }
        } else if (n.basedOn.length) {
            text.appendChild(el("p", "gc-rel", "Based on " + names(n.basedOn, 3)));
        }
        if (n.credits.length) {
            text.appendChild(el("p", "gc-rel", "Credited by " + names(n.credits, 3)));
        }
        if (n.kind === "design") {
            // static/compare.js owns the press, as it does on the cards.
            var compare = el("button", "card-compare gc-compare", "Compare");
            compare.type = "button";
            compare.setAttribute("data-slug", n.id.slice(2));
            compare.setAttribute("data-name", n.name);
            text.appendChild(compare);
        }
        card.appendChild(text);
        if (window.kbComparePaint) window.kbComparePaint();
    }

    function placeCard(n) {
        var sx = width / 2 + cam.x + n.x * cam.k, sy = height / 2 + cam.y + n.y * cam.k;
        var cw = card.offsetWidth || 272, ch = card.offsetHeight || 260, gap = n.r * cam.k + 14;
        // The opened-on design: beside its whole group, so the card hides none of it.
        if (n === pinned) n.neighbors.forEach(function (m) {
            sx = Math.max(sx, width / 2 + cam.x + m.x * cam.k + m.r * cam.k - n.r * cam.k);
        });
        var x = sx + gap;
        if (x + cw > width - 8) x = sx - gap - cw;
        if (x < 8) x = Math.min(width - cw - 8, Math.max(8, sx - cw / 2));
        var y = Math.min(height - ch - 8, Math.max(8, sy - ch / 2));
        card.style.left = x + "px";
        card.style.top = y + "px";
    }

    // --- Find and the orphan switch. ---
    find.addEventListener("input", function () {
        var q = find.value.trim().toLowerCase();
        matches = q ? new Set(nodes.filter(function (n) { return active(n) && n.name.toLowerCase().indexOf(q) >= 0; })) : null;
        dirty = true;
    });
    find.addEventListener("keydown", function (e) {
        if (e.key === "Enter" && matches && matches.size) {
            e.preventDefault();
            var first = Array.from(matches).sort(function (a, b) { return a.name.length - b.name.length; })[0];
            var k = Math.max(cam.k, 2);
            camTo = { x: -first.x * k, y: -first.y * k, k: k };
            setHover(first);
        } else if (e.key === "Escape") {
            find.value = ""; matches = null; pinned = null; setHover(null); dirty = true;
        }
    });
    orphansBox.addEventListener("change", function () { reheat(0.5); setTimeout(fit, 700); });

    // room: screen width kept free on the right, for the preview card.
    function fit(only, room, maxK) {
        room = room || 0;
        var xs = [], ys = [];
        (only ? Array.from(only) : nodes).forEach(function (n) { if (active(n)) { xs.push(n.x); ys.push(n.y); } });
        if (!xs.length) return;
        var minX = Math.min.apply(null, xs), maxX = Math.max.apply(null, xs);
        var minY = Math.min.apply(null, ys), maxY = Math.max.apply(null, ys);
        var k = Math.min(maxK || 3, 0.9 * Math.min((width - room) / (maxX - minX + 40), height / (maxY - minY + 40)));
        camTo = { x: -(minX + maxX) / 2 * k - room / 2, y: -(minY + maxY) / 2 * k, k: k };
    }

    // --- Load. ---
    function load(data) {
        data.nodes.forEach(function (d, i) {
            // Phyllotaxis start, as d3 does, so the first frames unfold rather than explode.
            var r = 10 * Math.sqrt(0.5 + i), a = i * Math.PI * (3 - Math.sqrt(5));
            var n = Object.assign({}, d, {
                x: r * Math.cos(a), y: r * Math.sin(a), vx: 0, vy: 0, fx: null, fy: null,
                degree: 0, neighbors: new Set(), members: [], basedOn: [], credits: [],
            });
            nodes.push(n);
            byId[n.id] = n;
        });
        data.links.forEach(function (d) {
            var s = byId[d.source], t = byId[d.target];
            if (!s || !t) return;
            links.push({ s: s, t: t, kind: d.kind });
            s.degree++; t.degree++;
            s.neighbors.add(t); t.neighbors.add(s);
            if (d.kind === "family") t.members.push(s);
            else { s.basedOn.push(t); t.credits.push(s); }
        });
        links.forEach(function (lk) {
            lk.bias = lk.s.degree / (lk.s.degree + lk.t.degree);
            lk.strength = 1 / Math.min(lk.s.degree, lk.t.degree);
            lk.distance = lk.kind === "family" ? 28 : 46;
        });
        nodes.forEach(function (n) {
            n.mass = 1 + Math.sqrt(n.degree) * 0.4;
            n.r = n.kind === "family" ? 5 + Math.sqrt(n.members.length) * 1.8
                : n.kind === "external" ? 3.5
                : 3 + Math.sqrt(n.degree) * 1.3;
            var by = function (a, b) { return a.name.localeCompare(b.name); };
            n.members.sort(by); n.basedOn.sort(by); n.credits.sort(by);
        });
        for (var i = 0; i < 220; i++) tick();
        fit();
        cam.x = camTo.x; cam.y = camTo.y; cam.k = camTo.k * 0.85;
        dirty = true;
        focusFromUrl();
    }

    // ?design=<slug> or ?family=<slug>, from those pages' "See it in the family tree" links.
    function fromUrl() {
        var q = new URLSearchParams(location.search);
        var n = q.get("design") ? byId["d:" + q.get("design")] : q.get("family") ? byId["f:" + q.get("family")] : null;
        return n && { node: n, open: q.has("open") };
    }

    function focusFromUrl() {
        var at = fromUrl();
        if (!at) return;
        if (at.open) { showPanel(at.node, false); return; }
        pinned = at.node; follow = true;
        setHover(at.node);
        frameFocus();
    }

    function frameFocus() {
        var lit = new Set([pinned]);
        pinned.neighbors.forEach(function (m) { lit.add(m); });
        fit(lit, (card.offsetWidth || 272) + 24, 2.5);
    }

    readColors();
    resize();
    new ResizeObserver(resize).observe(root);
    if (window.matchMedia) matchMedia("(prefers-color-scheme: dark)").addEventListener("change", readColors);
    fetch(root.dataset.src)
        .then(function (r) { return r.json(); })
        .then(function (data) { load(data); requestAnimationFrame(frame); })
        .catch(function () { root.insertAdjacentHTML("beforeend", "<p class=\"summary\" style=\"padding:1rem\">The graph could not be loaded.</p>"); });
})();
