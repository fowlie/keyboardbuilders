package net.keyboardbuilders.keyboardbuilders.facet

import net.keyboardbuilders.keyboardbuilders.domain.Design
import net.keyboardbuilders.keyboardbuilders.domain.FacetKey
import net.keyboardbuilders.keyboardbuilders.domain.LayoutSize
import net.keyboardbuilders.keyboardbuilders.domain.knownOrNull

/**
 * The size a one-piece board is sold as -- `FacetKey.Size`. A split writes nothing, like a
 * board no size fits: a "Split" checkbox under Size read as a size (owner, 2026-12-02).
 */
object SizeFacet : Facet(FacetKey.Size) {
    override fun project(design: Design, catalogue: Catalogue) =
        listOfNotNull(design.extras.layoutSize.knownOrNull()?.let { FacetRow(it.token) })

    override val heading = "Size"

    // Smallest to largest, the order the sizes are always listed in.
    override val railValues = LayoutSize.entries.map { it.token }

    override fun word(token: String) = LayoutSize.of(token)?.label
}
