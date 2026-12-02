package net.keyboardbuilders.keyboardbuilders.facet

import net.keyboardbuilders.keyboardbuilders.domain.Design
import net.keyboardbuilders.keyboardbuilders.domain.FacetKey

/** A photo of the built keyboard, or none yet -- `FacetKey.Photo`. */
object PhotoFacet : Facet(FacetKey.Photo) {
    override fun project(design: Design, catalogue: Catalogue) =
        listOf(FacetRow(if (design.core.slug.value in catalogue.withPhoto) "yes" else "no"))

    override val heading = "Photo"

    override val railValues = listOf("yes", "no")

    // "Yet": a missing photo is one someone can add, and the page asks for it.
    override val words = mapOf("yes" to "Has a photo", "no" to "No photo yet")
}
