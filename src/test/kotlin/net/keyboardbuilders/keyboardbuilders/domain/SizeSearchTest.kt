package net.keyboardbuilders.keyboardbuilders.domain

import org.junit.jupiter.api.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull

/** Owner, 2026-12-02: "searching for 65%, 75% etc would be really awesome". */
class SizeSearchTest {

    @Test
    fun `a percentage names its size`() {
        assertEquals(LayoutSize.SixtyFive, parseSizeQuery("65%"))
        assertEquals(LayoutSize.Forty, parseSizeQuery(" 40 % "))
    }

    @Test
    fun `tenkeyless goes by its names and its percentages`() {
        for (typed in listOf("TKL", "tenkeyless", "80%", "87%")) assertEquals(LayoutSize.Tkl, parseSizeQuery(typed), typed)
    }

    @Test
    fun `full size goes by its names`() {
        for (typed in listOf("100%", "full size", "fullsize", "full-size")) assertEquals(LayoutSize.Full, parseSizeQuery(typed), typed)
        assertEquals(LayoutSize.NinetySix, parseSizeQuery("1800"))
    }

    @Test
    fun `a bare number or a name is a text search`() {
        assertNull(parseSizeQuery("65"))
        assertNull(parseSizeQuery("kuro65"))
        assertNull(parseSizeQuery("55%"))
    }
}
