package net.keyboardbuilders.keyboardbuilders.domain

/**
 * The query model's vocabulary. Forgejo #4, `contract.md` §1.
 *
 * ONE LIST, READ BY BOTH SIDES. `facets()` is a product contract with a test behind it
 * (the facet set (ticket 03) §6):
 * a facet in the filter rail must be a key the projection emits. Before this, the
 * importer hard-coded its key strings and a parser would have hard-coded its own — which
 * is precisely how the rail and the query drift apart, and this project has had that
 * failure once already, with 11 unprojected facets.
 */
enum class FacetKey(val param: String, val numeric: Boolean = false) {
    Body("body"),

    /**
     * What joins a split's halves — backlog #97, the owner's own request, 2026-09-25:
     * some builders avoid TRRS because unplugging it while powered can damage a
     * controller, and want to leave it out. Directly below `body` because it is the
     * same question asked one level down.
     *
     * EVERY DESIGN ANSWERS. A one-piece board projects `one_piece` rather than falling
     * into "Not recorded" beside the splits nobody read: it has no link, which is a
     * fact, and "no TRRS" is exactly what the reader leaving TRRS out wants. A split
     * projects one row per connector it offers (Stront MX-38 is both `trrs` and
     * `usb_c`), and nothing where its board places none this lexicon reads -- that
     * split is "Not recorded", because the scan's silence is not an absence. It had a
     * `none` value until 2026-09-29; `FacetValueRenames` sends `link=none` there.
     *
     * Measured 2026-09-25 over the 329-design seed: 205 one-piece; of 124 splits, 108
     * TRRS (4 of them also USB-C), 6 Ethernet, 2 USB-C alone, 8 the scan named nothing on.
     */
    Link("link"),

    /**
     * Thumb keys per hand on a split, owner-requested 2026-12-02 so a `3x5+3` search can
     * ask for the `+3`. [DesignExtras.thumbKeys] has how it is read. Not numeric: the
     * counts are few and named exactly, and a one-piece board answers `not_applicable`.
     *
     * Measured 2026-12-02 over the 394-design seed: 89 of 157 splits answer (2 thumbs 40,
     * 3 thumbs 40, the rest 1, 4, 5 or 9).
     */
    ThumbKeys("thumb_keys"),
    Keys("keys", numeric = true),

    /**
     * 40%, 60%, 65%, 75%, TKL, full size: [DesignExtras.layoutSize]. Typing `65%` in
     * the search box lands here. Measured 2026-12-02 over the 394-design seed: 40% 31,
     * 60% 12, 65% 23, 75% 4, TKL 6, full 2. Splits answer nothing.
     */
    Size("size"),

    /**
     * Does a hand's finger columns fan out from one another, thumb cluster excluded —
     * the owner's own request, 2026-09-23. Placed beside `body` and `keys` because it
     * answers the same class of question, "what shape is this keyboard", before the
     * rail moves on to switches.
     *
     * A GENUINE `yes`/`no`, unlike `ext` below on the same rail:
     * [DesignExtras.splay]'s own doc comment has the reason — this is read off where a
     * design's own board actually places every switch, not a footprint-name lexicon
     * that can only prove presence. So `no` is a measured answer, not a gap.
     *
     * Measured 2026-09-23 over the 328-design seed: 26 splayed, 177 measured not
     * splayed, 125 with no verdict (no attributed board, or a board whose key count
     * matches no layout the design publishes).
     */
    Splay("splay"),

    /**
     * Ortholinear, row-staggered or column-staggered — [DesignExtras.stagger]'s own doc
     * comment has the two fitted signals. Placed beside `splay` for the same reason
     * `splay` sits beside `body` and `keys`: it answers the same "what shape is this
     * keyboard" question, before the rail moves on to switches.
     *
     * A GENUINE three-way answer, the same case `splay` makes for itself: read off
     * where a design's own board actually places every switch, not a footprint-name
     * lexicon that can only prove presence.
     *
     * Measured 2026-09-24 over the 328-design seed: 70 ortho, 33 row-staggered, 102
     * column-staggered, 123 with no verdict (no attributed board, a board whose key
     * count matches no layout the design publishes, the design's own board files
     * disagreeing with one another, or an owner override ruling that none of the three
     * kinds fits -- `touhoupad-v2`, a hand-shaped gamepad rather than a keyboard grid).
     */
    Stagger("stagger"),

    /**
     * A dedicated number row, function row and arrow keys, owner-requested 2026-12-02:
     * "having them on a layer doesn't count". [DesignExtras.numberRow] has the rule.
     * Measured yes/no like `splay`, read off the firmware rather than the board.
     *
     * Measured 2026-12-02 over the 394-design seed: number row 130 yes, 160 no; function
     * row 19 yes, 271 no; arrow keys 106 yes, 264 no. The rest are not recorded, most of
     * them macropads with no letters to stand a row above.
     */
    NumberRow("number_row"),
    FunctionRow("function_row"),
    ArrowKeys("arrow_keys"),
    SwitchFootprint("switch_footprint"),

    /**
     * Which hotswap parts fit a design's switch positions — the builder's second switch
     * question, after what shape the switch is. DIRECTLY BELOW `switch_footprint` because
     * `FacetKey.entries` IS the rail's order (`DesignQueries.rail`).
     *
     * THE PARTS, NOT THE PADS (owner, 2026-10-02): `any`, `kailh`, `gateron`, `millmax`,
     * so a builder ticks what they hold. Derived from [DesignExtras.switchMounts] through
     * [HotswapPart]. `no` is a solder-only board, a measured answer read off the pads, so
     * it is a value rather than "Not recorded".
     *
     * Replaced `switch_socket` (`hotswap`/`millmax`); [FacetValueRenames] 301s the old URLs.
     */
    Hotswap("hotswap"),
    ControllerFootprint("controller_footprint"),
    BuildMethod("build_method"),
    Firmware("firmware"),

    /**
     * The Tier-1 "can I build it?" gate `product.md` §1 names alongside `requires_3d_print`
     * — backlog #18's `hardestComponent` finally gives it an honest answer. Boolean rather
     * than the four raw tiers: `smd_passive` is 5 designs, below the sparsity line `Ext`
     * already declined to give rail rows (backlog #41), and the tiers themselves are a
     * builder's SECOND question, answered on the design page's "Soldering" line, not the
     * rail's job of narrowing a list.
     *
     * Measured 2026-09-11 over the 328-design seed: yes 215, no 95, unknown 18 — nowhere
     * near one-click dead on either side.
     */
    SmdRequired("smd_required"),

    /**
     * What link does this keyboard use? **The only DERIVED facet** -- a join between the
     * design and the controller catalogue, computed in `SeedImporter.writeFacets` rather
     * than read off a field, because for a socketed design the answer belongs to the
     * (design, controller) pair and not to the design (`Connectivity.kt`).
     *
     * RENAMED FROM `Wireless("wireless")` ON 2026-09-10, owner-raised: *"I do not like
     * the query param `wireless=wireless`, it smells like bad design"*. He was right, and
     * the tautology had a cause -- the facet was named after a verdict rather than after
     * the thing, which also made `maybe` look like a legitimate value. Named for the
     * thing, `wireless`, `wireless_needs_firmware` and `wired_only` are the answers and
     * an unestablished one projects NO ROW, landing in the ordinary "Not recorded" tier.
     *
     * THREE VALUES SINCE #98 (2026-09-16), and the middle one is the ticket: a socket that
     * takes a wireless controller no firmware we have a record of can run. It is not
     * merged into `wireless` (a searcher would get 135 designs needing firmware work,
     * unflagged) and not left inside `wired_only` (which told them a lie). `bluetooth` was
     * renamed to `wireless` in the same change -- `Connectivity.facetValue` has the two
     * reasons, and `FacetValueRenames` keeps the old URL resolving.
     */
    Connectivity("connectivity"),
    License("license"),

    /** [DesignExtras.pcbFiles], owner 2026-12-03 (#118): editable source or not published. */
    PcbFiles("pcb_files"),

    /** [DesignExtras.shopLinks], owner 2026-12-03: a shop sells its kit or its PCB. */
    ForSale("for_sale"),

    /**
     * Has the design a photo of an assembled build (owner, 2026-12-02): the seed's photo
     * from its repo, or a community upload a moderator approved. Every design answers,
     * so a builder finds the proven ones and a contributor the pages wanting a photo.
     * An approval re-runs the import (`PhotoReview`), so the rail follows it at once.
     */
    Photo("photo"),
    Pitch("pitch"),

    /**
     * What a design makes room for — `ux.md` §1.3's "Extensions & ports", backlog #66.
     * A PRESENCE facet: a row means we found evidence, and no row means we found none,
     * which is ordinary ignorance and lands in the "Not recorded" tier like any other.
     *
     * `ext` IS THE DOCUMENTED PARAM, not a new coinage — `ux.md` §1.3 spells
     * `?ext=encoder&ext=trackball` and §2.4 groups it as "Extensions & ports". It shipped
     * briefly as `fittings` on 2026-09-07 and was renamed the same day, before deploy,
     * because §0's "the product is the URLs" makes a rename cheap now and dear later.
     */
    Ext("ext"),

    /**
     * Parts laid out on top where the finished keyboard shows them, owner-requested
     * 2026-10-04 -- [DesignExtras.exposedComponents]. A measured yes/no like `splay`.
     *
     * Measured 2026-10-04 over the 338-design seed: 27 yes, 232 no, 79 not recorded (after four owner rulings).
     */
    ExposedComponents("exposed_components"),

    /**
     * An on/off switch on the board, owner-requested 2026-10-04 --
     * [DesignExtras.powerSwitch]. A measured yes/no like `splay`.
     *
     * Measured 2026-10-04 over the 338-design seed: 35 yes, 300 no, 3 not recorded.
     */
    PowerSwitch("power_switch"),
    ;

    companion object {
        fun of(param: String): FacetKey? = entries.firstOrNull { it.param == param }
    }
}

/** A query asked for something this build cannot answer. The caller turns it into a 400. */
class UnreadableQuery(message: String) : IllegalArgumentException(message)

/**
 * One value in a facet's list. `unknown` is one of these and NOT a mode — `contract.md`
 * §1 is explicit: *"There is no `include_unknown` parameter. 'Include the not-recorded
 * ones' is `unknown` appended to that group's value list, which is plain OR-within-group."*
 * So it needs no special case here, and that is the point.
 */
@JvmInline
value class FacetValue(val token: String) {
    init {
        require(TOKEN.matches(token)) { "not a facet value: \"$token\"" }
    }

    override fun toString() = token

    companion object {
        /**
         * Lower-case, because the values the projection writes are slugs and a URL that
         * differs only by case would be a second address for one page. `-` is allowed
         * because a bespoke licence slugs to one.
         */
        private val TOKEN = Regex("[a-z0-9][a-z0-9_-]*")
    }
}

/**
 * One term in a facet's list.
 *
 * A GROUP HOLDS VALUES AND SPANS TOGETHER — the query model (ticket 09)
 * §6, and it is explicit that this is not `Value | Range` *per selection* but a per-facet
 * set that may contain both. `?keys=34,50-69` is one group, plain OR within it.
 */
sealed interface Term {
    /** How this term is spelled in a URL. The URL is the truth of what is being shown. */
    val token: String

    data class Exact(val value: FacetValue) : Term {
        override val token: String get() = value.token
    }

    /**
     * `lo..hi` over a numeric facet's `num` column, either end open.
     *
     * A SPAN AND NOT AN EXPANDED `IN` LIST, which was the leading candidate until the URL
     * was examined: `?keys=38,40,42,44,46,48` freezes the corpus at click time, so adding
     * a 39-key design next month makes an old bookmark silently exclude it while still
     * displaying "37–48". `?keys=37-48` means 37–48 permanently.
     */
    data class Span(val lo: Int?, val hi: Int?) : Term {
        init {
            require(lo != null || hi != null) { "a span open at both ends is not a filter" }
            require(lo == null || hi == null || lo <= hi) { "a span that cannot match: $lo-$hi" }
        }

        override val token: String get() = "${lo ?: ""}-${hi ?: ""}"
    }
}

/** One group: a facet and the terms OR-ed within it. */
data class Selection(val key: FacetKey, val terms: Set<Term>) {
    init {
        require(terms.isNotEmpty()) { "a selection with no terms is not a filter" }
    }

    /** The exact values, for the `IN` half of the query. */
    val values: Set<FacetValue> get() =
        terms.filterIsInstance<Term.Exact>().map { it.value }.toSet()

    /** The spans, for the `BETWEEN` half. Empty for every non-numeric facet. */
    val spans: List<Term.Span> get() = terms.filterIsInstance<Term.Span>()
}

/**
 * A parsed query. Groups AND together; values within a group OR.
 *
 * Empty is the ordinary state — `/designs` with no query is every design — so this is not
 * a nullable or an `Optional`, it is a `Facets` with no groups.
 */
data class Facets(val groups: List<Selection>) {
    val isEmpty: Boolean get() = groups.isEmpty()

    fun of(key: FacetKey): Set<Term> =
        groups.firstOrNull { it.key == key }?.terms ?: emptySet()

    companion object {
        val none = Facets(emptyList())

        /**
         * Bind query parameters to a typed selection, or refuse.
         *
         * REFUSING IS THE FEATURE. `contract.md` §1: *"A token that cannot be parsed is an
         * error on screen, never a silent narrowing."* That rule was violated once and it
         * failed SILENTLY — `?keys=65-,unknown` fell through to the value list, matched
         * nothing for `65-`, and returned the exact complement of what the chip bar
         * claimed, on a bookmarkable URL.
         *
         * An unknown KEY is refused for the same reason at one remove: ignoring
         * `?frobnicate=1` lets a rail offer a filter the query does not apply, and the
         * user cannot see that the page is answering a different question than the one
         * they asked.
         *
         * `sort` and `page` are not facets and are handled by their own binders — [Sort]
         * and `DesignsController`'s own `@RequestParam page`, backlog #37 — so they are
         * skipped rather than refused here. A query string is shared between concerns.
         */
        fun parse(params: Map<String, List<String>>): Facets {
            val groups = mutableListOf<Selection>()
            for ((param, raw) in params) {
                if (param in NOT_FACETS) continue
                val key = FacetKey.of(param)
                    ?: throw UnreadableQuery(
                        "no facet called `$param`; this build knows " +
                            FacetKey.entries.joinToString(", ") { it.param }
                    )
                val tokens = raw.flatMap { it.split(",") }.map(String::trim)
                if (tokens.any(String::isEmpty)) {
                    throw UnreadableQuery("`$param` has an empty value")
                }
                groups += Selection(key, tokens.map { key.term(param, it) }.toSet())
            }
            return Facets(groups.sortedBy { it.key.ordinal })
        }

        /**
         * One token, read as the kind of term its facet allows — or refused.
         *
         * REFUSING IS STILL THE FEATURE. What changed is only *what* is readable: a span
         * over a numeric facet is now grammar, so `?keys=65-` is a filter rather than a
         * 400. Everything a numeric facet cannot mean is still an error on screen, and
         * that now includes a BACKWARDS span — `48-37` matches nothing by construction,
         * which is precisely the silent narrowing this rule exists to prevent.
         *
         * A span is only ever read for a numeric facet, because `-` is an ordinary
         * character elsewhere: `cc-by-sa4` is a licence, not a range.
         */
        private fun FacetKey.term(param: String, token: String): Term {
            if (numeric && token != UNKNOWN) {
                SPAN.matchEntire(token)?.let { match ->
                    val (lo, hi) = match.destructured
                    return runCatching {
                        Term.Span(lo.toIntOrNull(), hi.toIntOrNull())
                    }.getOrElse { refused -> throw UnreadableQuery("`$param=$token`: ${refused.message}") }
                }
                if (token.toIntOrNull() == null) {
                    throw UnreadableQuery(
                        "`$param=$token` is neither a number nor a range like `37-48`"
                    )
                }
            }
            return runCatching { Term.Exact(FacetValue(token)) }.getOrElse {
                throw UnreadableQuery("`$param=$token` is not a value this build reads")
            }
        }

        /** `37-48`, `65-`, `-36`. Both ends empty is caught by `Span` itself. */
        private val SPAN = Regex("""(\d*)-(\d*)""")

        /** Not a filter, and not an error either: other binders own these. */
        private val NOT_FACETS = setOf("sort", "page", "q")

        /** Spelled once. It is an ordinary value everywhere, which is why it needs a name. */
        const val UNKNOWN = "unknown"

        /**
         * The question does not apply to this design — a different fact from not knowing.
         *
         * An ordinary value, above the divider, and a HARD non-match against every other
         * value in its group. Its LABEL is the facet's own words and never these ones:
         * `controller_footprint` renders it "MCU soldered on".
         */
        const val NOT_APPLICABLE = "not_applicable"
    }
}
