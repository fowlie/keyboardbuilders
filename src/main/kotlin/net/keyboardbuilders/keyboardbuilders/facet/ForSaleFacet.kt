package net.keyboardbuilders.keyboardbuilders.facet

import net.keyboardbuilders.keyboardbuilders.domain.Design
import net.keyboardbuilders.keyboardbuilders.domain.FacetKey
import net.keyboardbuilders.keyboardbuilders.domain.Sells

/**
 * `DesignExtras.shopLinks` (owner, 2026-12-03): a shop in seed/shops.toml sells this
 * design's kit, or its PCB. No shop row is Unknown, never "not for sale", so a design
 * without one projects nothing and there is no "no" to tick.
 */
object ForSaleFacet : Facet(FacetKey.ForSale) {
    override fun project(design: Design, catalogue: Catalogue) =
        design.extras.shopLinks.map { it.sells }.distinct().map {
            FacetRow(when (it) {
                Sells.Kit -> "kit"
                Sells.Pcb -> "pcb"
            })
        }

    override val heading = "For sale"

    override val railValues = listOf("kit", "pcb")
    override val words = mapOf("kit" to "Kit", "pcb" to "PCB")
}
