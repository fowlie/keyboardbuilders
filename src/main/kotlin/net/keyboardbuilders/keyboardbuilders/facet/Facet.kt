package net.keyboardbuilders.keyboardbuilders.facet

import net.keyboardbuilders.keyboardbuilders.domain.ControllerFacts
import net.keyboardbuilders.keyboardbuilders.domain.Design
import net.keyboardbuilders.keyboardbuilders.domain.FacetKey
import net.keyboardbuilders.keyboardbuilders.domain.FirmwareRules
import net.keyboardbuilders.keyboardbuilders.domain.Facets
import net.keyboardbuilders.keyboardbuilders.domain.Term

/**
 * One facet, whole: its URL key, the tokens it writes for a design, and how the rail
 * words, orders and opens them.
 *
 * ONE FILE PER FACET. Power switch (c35b0e4) and exposed components (eb049bc) each touched
 * nine files, because a facet's tokens, its rail heading, its labels and its order lived
 * in separate `when`s across `FacetKey`, `FacetRail` and `SeedImporter`, each ending in
 * `else -> value` -- so a token added on one side and forgotten on another rendered raw
 * (`choc_v1`) with nothing failing. Each facet now answers every part in its own object,
 * and [label] returns null for a token it does not know, which `FacetVocabularyTest`
 * checks against everything the seed projects.
 *
 * [FacetKey] stays the URL vocabulary the query layer is generic over (`DesignQueries`,
 * `Facets.parse`); its ORDER is still the rail's order. [facet] maps each key to its
 * object, exhaustively, so a new key does not compile until it has one.
 */
abstract class Facet(val key: FacetKey) {
    /**
     * The rows this design answers with. EMPTY IS "NOT RECORDED": the rail counts that
     * tier from the gap between a facet's rows and the corpus, so a facet never writes an
     * explicit unknown (it would be counted twice) and writes nothing where it does not
     * know. A measured `no` is a row; silence from a scan that only proves presence is not.
     */
    abstract fun project(design: Design, catalogue: Catalogue): List<FacetRow>

    /** The rail group's heading. */
    abstract val heading: String

    /**
     * The values this facet offers as checkboxes, in this order, or empty for "whatever
     * the corpus has, by count".
     *
     * What is stored and what is offered are different questions. A value left out here
     * is still selectable by URL, renders its own checkbox when selected, and is named on
     * the rail's remainder line -- `DesignQueries.rail` and `railFor` keep that promise.
     */
    open val railValues: List<String> = emptyList()

    /** The pre-canned spans a numeric facet offers instead of one checkbox per value. */
    open val bands: List<Term.Span> = emptyList()

    /**
     * `not_applicable` in this facet's own words -- `contract.md` §3 rule 2. The token is
     * shared so the query grammar has one reserved word; "not applicable" tells a reader
     * nothing about a keyboard while "MCU soldered on" tells them what they are choosing.
     */
    open val notApplicable: String = "Does not apply"

    /** The reader's words for each token, for a facet whose tokens are a closed set. */
    protected open val words: Map<String, String> = emptyMap()

    /** A token this facet writes, in the reader's words; null if it is not one of its own. */
    protected open fun word(token: String): String? = words[token]

    fun label(token: String): String? = when (token) {
        Facets.UNKNOWN -> "Not recorded"
        Facets.NOT_APPLICABLE -> notApplicable
        else -> word(token)
    }
}

/** One row a facet writes: a token, and the number a numeric facet ranges over. */
data class FacetRow(val token: String, val num: Int? = null)

/**
 * What a projection may read besides the design. [ConnectivityFacet] reads the boards and
 * rules: for a socketed design, wireless is a property of the (design, controller) pair.
 * [PhotoFacet] reads [withPhoto], the slugs with a seed photo or an approved upload.
 */
class Catalogue(val boards: List<ControllerFacts>, val rules: FirmwareRules, val withPhoto: Set<String>)

/** `ProMicro` -> `pro_micro`, so a facet value reads the way a URL should. */
internal fun String.snake(): String =
    replace(Regex("(?<=[a-z0-9])(?=[A-Z])"), "_").lowercase()

/**
 * Where the rail puts a facet (owner, 2026-12-02: the list of groups had grown long enough
 * to scroll past). [Common] is the questions a newcomer asks first, drawn open on top; the
 * rest sit under one "More filters" control, headed by the design page's own sections so
 * the two pages share one vocabulary (`SpecSection`).
 */
enum class RailSection(val heading: String) {
    Common(""),
    Shape("Shape"),
    Electronics("Electronics"),
    Building("Building it"),
}

/** Exhaustive, so a new facet does not compile until it has a place on the rail. */
val FacetKey.section: RailSection get() = when (this) {
    FacetKey.Body, FacetKey.Keys, FacetKey.SwitchFootprint, FacetKey.Hotswap,
    FacetKey.Connectivity -> RailSection.Common
    FacetKey.Link, FacetKey.ThumbKeys, FacetKey.Size, FacetKey.Splay, FacetKey.Stagger, FacetKey.NumberRow, FacetKey.FunctionRow,
    FacetKey.ArrowKeys, FacetKey.Pitch -> RailSection.Shape
    FacetKey.ControllerFootprint, FacetKey.Firmware, FacetKey.Ext, FacetKey.PowerSwitch,
    FacetKey.ExposedComponents -> RailSection.Electronics
    FacetKey.SmdRequired, FacetKey.BuildMethod, FacetKey.License, FacetKey.PcbFiles, FacetKey.ForSale,
    FacetKey.Photo -> RailSection.Building
}

val FacetKey.facet: Facet get() = when (this) {
    FacetKey.Body -> BodyFacet
    FacetKey.Link -> LinkFacet
    FacetKey.ThumbKeys -> ThumbKeysFacet
    FacetKey.Size -> SizeFacet
    FacetKey.Keys -> KeysFacet
    FacetKey.Splay -> SplayFacet
    FacetKey.Stagger -> StaggerFacet
    FacetKey.NumberRow -> NumberRowFacet
    FacetKey.FunctionRow -> FunctionRowFacet
    FacetKey.ArrowKeys -> ArrowKeysFacet
    FacetKey.SwitchFootprint -> SwitchFootprintFacet
    FacetKey.Hotswap -> HotswapFacet
    FacetKey.ControllerFootprint -> ControllerFootprintFacet
    FacetKey.BuildMethod -> BuildMethodFacet
    FacetKey.Firmware -> FirmwareFacet
    FacetKey.SmdRequired -> SmdRequiredFacet
    FacetKey.Connectivity -> ConnectivityFacet
    FacetKey.License -> LicenseFacet
    FacetKey.PcbFiles -> PcbFilesFacet
    FacetKey.ForSale -> ForSaleFacet
    FacetKey.Photo -> PhotoFacet
    FacetKey.Pitch -> PitchFacet
    FacetKey.Ext -> ExtFacet
    FacetKey.ExposedComponents -> ExposedComponentsFacet
    FacetKey.PowerSwitch -> PowerSwitchFacet
}
