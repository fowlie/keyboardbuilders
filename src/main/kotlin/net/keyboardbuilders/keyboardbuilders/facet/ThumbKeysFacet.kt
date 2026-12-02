package net.keyboardbuilders.keyboardbuilders.facet

import net.keyboardbuilders.keyboardbuilders.domain.Body
import net.keyboardbuilders.keyboardbuilders.domain.Design
import net.keyboardbuilders.keyboardbuilders.domain.FacetKey
import net.keyboardbuilders.keyboardbuilders.domain.Facets
import net.keyboardbuilders.keyboardbuilders.domain.knownOrNull

/** Thumb keys per hand -- `FacetKey.ThumbKeys`. A split nobody could count is "Not recorded". */
object ThumbKeysFacet : Facet(FacetKey.ThumbKeys) {
    override fun project(design: Design, catalogue: Catalogue) = when (design.core.body) {
        is Body.Split -> listOfNotNull(design.extras.thumbKeys.knownOrNull()?.let { FacetRow(it.toString()) })
        else -> listOf(FacetRow(Facets.NOT_APPLICABLE))
    }

    override val heading = "Thumb keys"

    // The common counts in order; a rarer one (9) is still selectable and named below them.
    override val railValues = (1..6).map(Int::toString)

    override val notApplicable = "Not a split"

    override fun word(token: String) = token.toIntOrNull()?.let { "$it per hand" }
}
