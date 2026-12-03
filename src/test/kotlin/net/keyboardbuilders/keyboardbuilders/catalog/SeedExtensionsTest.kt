package net.keyboardbuilders.keyboardbuilders.catalog

import net.keyboardbuilders.keyboardbuilders.domain.Controller
import net.keyboardbuilders.keyboardbuilders.domain.ControllerFootprint
import net.keyboardbuilders.keyboardbuilders.domain.Extension
import net.keyboardbuilders.keyboardbuilders.domain.PcbFiles
import net.keyboardbuilders.keyboardbuilders.domain.Recorded
import net.keyboardbuilders.keyboardbuilders.domain.Sells
import net.keyboardbuilders.keyboardbuilders.domain.ShopLink
import net.keyboardbuilders.keyboardbuilders.domain.SourceRef
import net.keyboardbuilders.keyboardbuilders.domain.HostPort
import net.keyboardbuilders.keyboardbuilders.domain.UsbPort
import org.junit.jupiter.api.Test
import tools.jackson.module.kotlin.jacksonObjectMapper
import tools.jackson.module.kotlin.readValue
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith

/**
 * `extensions` — what a design makes ROOM FOR, `ux.md` §1.3's "Extensions & ports".
 *
 * THIS FIELD ONLY EVER CARRIES EVIDENCE, which cost a day to learn. `measure_extras.py`
 * is a regex over KiCad footprint NAMES: a match proves the part has a place, and no
 * match proves nothing at all — a Cirque trackpad on a generic `PinHeader_1x04` matches
 * none of the patterns. The field shipped for one afternoon with `[]` meaning "the boards
 * were read and place none", and 11 of the 223 designs that produced were contradicted by
 * their own QMK record. So absence is `Unknown`, and `[]` on the wire means exactly what
 * a missing key means.
 */
class SeedExtensionsTest {

    private val mapper = jacksonObjectMapper()

    private fun parse(extensions: String?) =
        parseDesign(extensions?.let { ""","extensions": $it""" } ?: "")

    /** The minimal seed design with [tail] appended inside the object, e.g. `, "k": 1`. */
    private fun parseDesign(tail: String) = mapper.readValue<SeedDesign>(
        """
        {
          "name": "Test", "slug": "test",
          "sources": ["https://github.com/x/y"],
          "firmware": [{"family": "qmk", "path": "test", "shield": null}],
          "layouts": [{"keys": 36}],
          "switches": [{"kind": "mx"}],
          "buildMethod": {"kind": "pcb"},
          "controller": {"kind": "socket", "footprints": ["pro_micro"]},
          "body": {"kind": "unibody"},
          "licensing": {"hardware": ["Mit"], "firmware": [], "documentation": []}
          $tail
        }
        """.trimIndent()
    ).toDomain()

    @Test
    fun `no extensions key is Unknown`() {
        assertEquals(Recorded.Unknown, parse(null).extras.extensions)
    }

    /**
     * NO EVIDENCE IS NOT EVIDENCE OF NONE. `bastardkb/dilemma` scans to `[]` here and
     * declares `POINTING_DEVICE_DRIVER = cirque_pinnacle_spi` in its own QMK record,
     * while the page briefly said it had room for nothing.
     */
    @Test
    fun `an empty extensions list means exactly what a missing key means`() {
        assertEquals(Recorded.Unknown, parse("[]").extras.extensions)
        assertEquals(parse(null).extras.extensions, parse("[]").extras.extensions)
    }

    @Test
    fun `the extensions a design has evidence for come through as a set`() {
        assertEquals(
            Recorded.Known(setOf(Extension.Encoder, Extension.Display)),
            parse("""["display", "encoder"]""").extras.extensions,
        )
    }

    /**
     * Strict in BOTH directions or not strict at all. A name this build does not know is
     * a seed written by a newer extractor; guessing would turn a version mismatch into a
     * fact about a keyboard, which is `SeedPitch.toPitch`'s stated rule.
     */
    @Test
    fun `an extension name this build does not know fails the parse loudly`() {
        assertFailsWith<IllegalArgumentException> { parse("""["rgb_underglow"]""") }
    }

    /** Owner, 2026-11-25: Lime's joystick, read from its QMK record's JOYSTICK_ENABLE. */
    @Test
    fun `a joystick comes through`() {
        assertEquals(Recorded.Known(setOf(Extension.Joystick)), parse("""["joystick"]""").extras.extensions)
    }

    @Test
    fun `a summary source comes through as a source ref`() {
        assertEquals(SourceRef("https://kbd.news/x.html"),
            parseDesign(""", "summary": "A board.", "summarySource": "https://kbd.news/x.html"""").extras.summarySource)
    }

    @Test
    fun `a kit's own dev board port comes through`() {
        assertEquals(Recorded.Known(HostPort.KitDevBoard(UsbPort.UsbC)),
            parseDesign(""", "hostPort": "kit_dev_board_usb_c"""").extras.hostPort)
    }

    @Test
    fun `PCB files come through, and absent stays unknown`() {
        assertEquals(Recorded.Known(PcbFiles.EditableSource),
            parseDesign(""", "pcbFiles": "source"""").extras.pcbFiles)
        assertEquals(Recorded.Known(PcbFiles.NotPublished),
            parseDesign(""", "pcbFiles": "not_published"""").extras.pcbFiles)
        assertEquals(Recorded.Unknown, parseDesign("").extras.pcbFiles)
    }

    /** splitkb's Halcyon series (#118, 2026-12-03): its keyboards take splitkb's own
     *  controller module, wired RP2040 or wireless nRF52840, in a socket of their own. */
    @Test
    fun `a Halcyon socket comes through as its own footprint`() {
        val tail = """, "controller": {"kind": "socket", "footprints": ["halcyon"]}"""
        assertEquals(Controller.Socket(ControllerFootprint.Halcyon),
            parseDesign(tail).core.controller)
    }

    /** #118 step 3: where its PCB or a kit is sold, from seed/shops.toml. */
    @Test
    fun `shop links come through, and none is an empty list`() {
        assertEquals(listOf(ShopLink("42. Keebs", Sells.Kit, SourceRef("https://42keebs.eu/k"))),
            parseDesign(""", "shops": [{"shop": "42. Keebs", "sells": "kit", "url": "https://42keebs.eu/k"}]""")
                .extras.shopLinks)
        assertEquals(emptyList(), parseDesign("").extras.shopLinks)
    }

    /** Owner, 2026-12-02, on Tenax ("No rgb, No oled, No buzzer"): a PERSON may rule room
     *  for nothing. It is its own flag, so `[]` keeps meaning Unknown. */
    @Test
    fun `a ruled room for nothing is known and empty`() {
        assertEquals(Recorded.Known(emptySet()), parseDesign(""", "extensionsNone": true""").extras.extensions)
    }

    @Test
    fun `room for nothing beside a found extension is a contradiction`() {
        assertFailsWith<IllegalArgumentException> {
            parseDesign(""", "extensionsNone": true, "extensions": ["encoder"]""")
        }
    }

    /** Owner, 2026-12-02: Killer Whale's D-pad side unit (issue #44), stated in seed/kits.toml. */
    @Test
    fun `a d-pad comes through`() {
        assertEquals(Recorded.Known(setOf(Extension.DPad)), parse("""["dpad"]""").extras.extensions)
    }
}
