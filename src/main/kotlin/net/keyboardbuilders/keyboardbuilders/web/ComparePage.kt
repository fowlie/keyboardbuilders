package net.keyboardbuilders.keyboardbuilders.web

import net.keyboardbuilders.keyboardbuilders.domain.Design

/*
 * Backlog #47: `/designs/compare?a=…&b=…`, the page `ux.md`:576 specs -- two designs'
 * facts in one table with a "differences only" link -- with the two layouts drawn over
 * each other above it, which is what the owner filed the ticket for.
 *
 * Two boards, never more: `ux.md`:83 rules N-way comparison out of v1, and the owner
 * confirmed it on the ticket (2026-09-25). Past two, stacked outlines stop being readable.
 *
 * Built from each design's own `DesignPage`, so a fact reads here exactly as it does on
 * the design's page. A second way of describing a design would be a second place for the
 * two to drift apart.
 */

/** [keys] null is the main picture. [choices] lists drawn layouts only: an undrawn one cannot be overlaid. */
data class CompareSide(
    val name: String,
    val slug: String,
    val keys: Int? = null,
    val layout: String? = null,
    val choices: List<LayoutChoice> = emptyList(),
)

data class LayoutChoice(val label: String, val keys: Int?) {
    val attr: String get() = keys?.toString().orEmpty()
}

/** One fact, side by side. `recorded = false` renders as `not recorded`, as on the design page. */
data class CompareRow(
    val label: String,
    val a: String,
    val aRecorded: Boolean,
    val b: String,
    val bRecorded: Boolean,
) {
    /**
     * ONLY TWO KNOWN VALUES CAN BE THE SAME. Two `not recorded`s are two gaps, not an
     * agreement, and hiding the row under "differences only" would claim the designs match
     * on a fact nobody holds for either. `ux.md` §5.3: Unknown is a value, not a blank.
     */
    val same: Boolean get() = aRecorded && bRecorded && a == b
}

/** [al] and [bl] belong to the page's `a` and `b`, whichever one is filled. */
data class CompareView(
    val al: Int?,
    val bl: Int?,
    val swapped: Boolean,
    val filled: CompareSide,
    val outlined: CompareSide,
    val overlay: String?,
    val notes: List<String>,
) {
    val main: Boolean get() = al == null && bl == null && !swapped
    val alAttr: String get() = al?.toString().orEmpty()
    val blAttr: String get() = bl?.toString().orEmpty()
    val swapAttr: String get() = if (swapped) "1" else ""
}

data class ComparePage(
    val a: CompareSide,
    val b: CompareSide,
    val views: List<CompareView>,
    val rows: List<CompareRow>,
    val shared: Int,
) {
    val changeB: String get() = compareHref(a.slug)
    val changeA: String get() = compareHref(b.slug)
}

/** The chooser: `/designs/compare?a=…` with no second board yet. */
data class CompareChooser(
    val a: CompareSide,
    val q: String,
    /** Search results for [q], or "boards like this" when nothing was typed. */
    val candidates: List<CompareCandidate>,
    /** True when the reader asked to compare a board with itself. */
    val sameTwice: Boolean,
)

/** One board on offer: the card it has everywhere else, where it leads, and why it is here. */
data class CompareCandidate(val card: DesignCard, val href: String, val reason: String?)

/** Alphabetical, so a pair has one URL; `#swap` keeps [first] the filled board. */
internal fun compareHref(first: String, second: String? = null): String = when {
    second == null -> "/designs/compare?a=$first"
    first <= second -> "/designs/compare?a=$first&b=$second"
    else -> "/designs/compare?a=$second&b=$first#swap"
}

internal fun compareSide(design: Design, keys: Int?, drawn: List<Int>, default: Int?): CompareSide {
    val layouts = design.core.layouts.sortedByDescending { it.keys.value }
    val shown = keys ?: default
    val choices = layouts.filter { it.keys.value in drawn }
        .map { LayoutChoice(it.describe(), it.keys.value.takeIf { c -> c != default }) }
    return CompareSide(
        name = design.core.name.value,
        slug = design.core.slug.value,
        keys = keys,
        layout = layouts.takeIf { it.size > 1 }?.firstOrNull { it.keys.value == shown }?.describe(),
        choices = choices.takeIf { it.size > 1 }.orEmpty(),
    )
}

internal fun compareView(
    al: Int?,
    bl: Int?,
    swapped: Boolean,
    filled: CompareSide,
    outlined: CompareSide,
    overlay: Silhouettes.Overlay?,
    filledDrawn: Boolean,
    outlinedDrawn: Boolean,
    filledScaled: Boolean,
    outlinedScaled: Boolean,
    eitherSplit: Boolean,
) = CompareView(
    al = al,
    bl = bl,
    swapped = swapped,
    filled = filled,
    outlined = outlined,
    overlay = overlay?.svg,
    notes = if (overlay == null) {
        listOf(filled to filledDrawn, outlined to outlinedDrawn).filterNot { it.second }.map { (side, _) ->
            if (side.keys == null) "No overlay: ${side.name}’s layout has not been drawn."
            else "No overlay: ${side.name}’s ${side.layout ?: "${side.keys}-key"} layout has not been drawn."
        }
    } else listOf(
        if (overlay.toScale) "To scale, from each board’s own key spacing."
        else "Not to scale: no key spacing is measured for " +
            listOf(filled to filledScaled, outlined to outlinedScaled).filterNot { it.second }
                .joinToString(" or ") { it.first.name } +
            ", so both are drawn with keys the same size.",
        when {
            overlay.hands -> "Left halves only, lined up at their top inner corner."
            eitherSplit -> "Whole boards, lined up at their centers. " +
                "The gap between a split’s halves is the drawing’s, not the board’s."
            else -> "Whole boards, lined up at their centers."
        },
    ),
)

internal fun comparePage(a: DesignPage, b: DesignPage, aSide: CompareSide, bSide: CompareSide, views: List<CompareView>): ComparePage {
    val rows = rows(a, b)
    return ComparePage(a = aSide, b = bSide, views = views, rows = rows, shared = rows.count { it.same })
}

/**
 * Every fact either page prints, in [a]'s order, with anything only [b] has appended.
 * A label one side lacks is `not recorded` on that side rather than a missing cell.
 */
private fun rows(a: DesignPage, b: DesignPage): List<CompareRow> {
    val left = lines(a).byLabel()
    val right = lines(b).byLabel()
    val labels = (left.keys + right.keys).distinct()
    return labels.map { label ->
        val x = left[label]
        val y = right[label]
        CompareRow(
            label = label,
            a = x?.value ?: NOT_RECORDED,
            aRecorded = x?.recorded ?: false,
            b = y?.value ?: NOT_RECORDED,
            bRecorded = y?.recorded ?: false,
        )
    }
}

/**
 * A page's facts by label. Layouts first: it is what the picture above is of.
 *
 * The licence rows get " license" added. On the design page they sit under their own
 * heading, but this table has none, and "Firmware: MIT" replaced "Firmware: QMK" here
 * (owner, 2026-11-25). A label that still repeats fails loudly rather than losing a row.
 */
private fun lines(page: DesignPage): List<SpecLine> =
    (listOf(SpecLine("Layouts", page.layouts.joinToString("; ") { it.label })) + page.spec +
        page.stars + page.licenses.map { it.copy(label = "${it.label} license") })
        .also { all ->
            val repeated = all.groupBy { it.label }.filterValues { it.size > 1 }.keys
            check(repeated.isEmpty()) { "compare rows repeat a label, and one would be lost: $repeated" }
        }

private fun List<SpecLine>.byLabel(): Map<String, SpecLine> = associateBy { it.label }
