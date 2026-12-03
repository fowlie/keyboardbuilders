package net.keyboardbuilders.keyboardbuilders.facet

import net.keyboardbuilders.keyboardbuilders.domain.Design
import net.keyboardbuilders.keyboardbuilders.domain.FacetKey
import net.keyboardbuilders.keyboardbuilders.domain.PcbFiles
import net.keyboardbuilders.keyboardbuilders.domain.knownOrNull

/** `DesignExtras.pcbFiles` (#118): can a builder get the board made, and change it. */
object PcbFilesFacet : Facet(FacetKey.PcbFiles) {
    override fun project(design: Design, catalogue: Catalogue) =
        listOfNotNull(design.extras.pcbFiles.knownOrNull()?.let {
            FacetRow(when (it) {
                PcbFiles.EditableSource -> "source"
                PcbFiles.NotPublished -> "not_published"
            })
        })

    override val heading = "PCB files"

    override val railValues = listOf("source", "not_published")
    override val words = mapOf("source" to "Editable source", "not_published" to "Not published")
}
