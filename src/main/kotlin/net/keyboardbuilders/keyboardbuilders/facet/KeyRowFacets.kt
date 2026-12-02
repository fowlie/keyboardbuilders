package net.keyboardbuilders.keyboardbuilders.facet

import net.keyboardbuilders.keyboardbuilders.domain.Design
import net.keyboardbuilders.keyboardbuilders.domain.FacetKey
import net.keyboardbuilders.keyboardbuilders.domain.Recorded
import net.keyboardbuilders.keyboardbuilders.domain.knownOrNull

/**
 * The three dedicated-key facets, each a measured yes/no like splay: `DesignExtras.numberRow`
 * has why `no` is measured and not a gap. One file, because they are one measurement.
 */
sealed class KeyRowFacet(
    key: FacetKey,
    override val heading: String,
    private val read: (Design) -> Recorded<Boolean>,
) : Facet(key) {
    override fun project(design: Design, catalogue: Catalogue) =
        listOfNotNull(read(design).knownOrNull()?.let { FacetRow(if (it) "yes" else "no") })

    // Yes first: it is the answer a reader came for, whichever is more common.
    override val railValues = listOf("yes", "no")

    // The thing itself, not "Yes" / "No": a rail scanned quickly reads checkboxes before
    // headings.
    override val words = mapOf("yes" to heading, "no" to "No ${heading.lowercase()}")
}

object NumberRowFacet : KeyRowFacet(FacetKey.NumberRow, "Number row", { it.extras.numberRow })
object FunctionRowFacet : KeyRowFacet(FacetKey.FunctionRow, "Function row", { it.extras.functionRow })
object ArrowKeysFacet : KeyRowFacet(FacetKey.ArrowKeys, "Arrow keys", { it.extras.arrowKeys })
