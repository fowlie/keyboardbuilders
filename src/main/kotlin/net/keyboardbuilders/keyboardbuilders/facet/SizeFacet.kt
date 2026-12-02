package net.keyboardbuilders.keyboardbuilders.facet

import net.keyboardbuilders.keyboardbuilders.domain.Body
import net.keyboardbuilders.keyboardbuilders.domain.Design
import net.keyboardbuilders.keyboardbuilders.domain.FacetKey
import net.keyboardbuilders.keyboardbuilders.domain.Facets
import net.keyboardbuilders.keyboardbuilders.domain.LayoutSize
import net.keyboardbuilders.keyboardbuilders.domain.knownOrNull

/** The size a one-piece board is sold as -- `FacetKey.Size`. */
object SizeFacet : Facet(FacetKey.Size) {
    override fun project(design: Design, catalogue: Catalogue) = when (design.core.body) {
        is Body.Split -> listOf(FacetRow(Facets.NOT_APPLICABLE))
        else -> listOfNotNull(design.extras.layoutSize.knownOrNull()?.let { FacetRow(it.token) })
    }

    override val heading = "Size"

    // Smallest to largest, the order the sizes are always listed in.
    override val railValues = LayoutSize.entries.map { it.token }

    override val notApplicable = "Split"

    override fun word(token: String) = LayoutSize.of(token)?.label
}
